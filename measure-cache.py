import argparse
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit

ROUTES = ("/", "/babybox/", "/autoservis/", "/fotovoltaika/")
CONTENT_TYPES = {
    "css": ("text/css",),
    "image": ("image/",),
    "js": ("application/javascript", "text/javascript"),
}
COMPRESSED_ENCODINGS = {"gzip", "br", "zstd", "deflate"}


class Assets(HTMLParser):
    def __init__(self, url, html):
        super().__init__()
        self.url = url
        self.paths = {}
        self.feed(html.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        candidates = {
            "img": ("image", attrs.get("src")),
            "link": ("css", attrs.get("href") if attrs.get("rel") == "stylesheet" else None),
            "script": ("js", attrs.get("src")),
        }
        if tag not in candidates:
            return
        kind, ref = candidates[tag]
        if ref:
            asset = urljoin(self.url, ref)
            parts = urlsplit(asset)
            if parts.netloc == urlsplit(self.url).netloc and parts.path.startswith("/_astro/"):
                self.paths.setdefault(kind, asset)


def probe(url, directory):
    headers_path = directory / "headers"
    body_path = directory / "body"
    status, ttfb, wire_size = subprocess.check_output([
        shutil.which("curl.exe") or "curl", "--silent", "--show-error", "--compressed",
        "--max-time", "30", "--dump-header", str(headers_path),
        "--output", str(body_path), "--write-out", "%{http_code} %{time_starttransfer} %{size_download}", url,
    ], text=True).split()
    # A proxy tunnel can send its own HTTP status before the origin response.
    blocks = re.split(r"\r?\n\r?\n", headers_path.read_text(encoding="latin-1").strip())
    final = next(block for block in reversed(blocks) if block.startswith("HTTP/"))
    headers = {}
    for line in final.splitlines()[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.lower()] = value.strip()
    return {
        "status": int(status),
        "edge": headers.get("cf-cache-status", ""),
        "age": headers.get("age"),
        "colo": headers.get("cf-ray", "").rsplit("-", 1)[-1],
        "cacheControl": headers.get("cache-control", ""),
        "encoding": headers.get("content-encoding", "identity"),
        "type": headers.get("content-type", ""),
        "ttfbMs": round(float(ttfb) * 1000, 1),
        "wireBytes": int(wire_size),
    }, body_path.read_bytes()


def cache_directives(raw):
    directives = {}
    for part in raw.lower().split(","):
        name, _, value = part.partition("=")
        if name.strip():
            directives[name.strip()] = value.strip()
    return directives


def cache_seconds(control, directive):
    value = control.get(directive, "").strip('"')
    return int(value) if value.isdecimal() else -1


parser = argparse.ArgumentParser()
parser.add_argument("base", help="Cloudflare-proxied site or direct origin URL")
parser.add_argument("--check", action="store_true")
parser.add_argument("--origin", action="store_true", help="Check the Apache policy without Cloudflare")
args = parser.parse_args()
failures = []
with TemporaryDirectory() as temp:
    directory = Path(temp)
    assets = {}
    for route in ROUTES:
        url = urljoin(args.base, route)
        warmups = []
        for _ in range(3):
            headers, html = probe(url, directory)
            warmups.append(headers)
        print(json.dumps({"url": url, "gets": warmups}))
        if not all(item["status"] == 200 and item["type"].split(";")[0] == "text/html"
                   for item in warmups):
            failures.append(f"{url}: expected a direct 200 HTML response")
        if not args.origin and warmups[-1]["edge"] != "HIT":
            failures.append(f"{url}: third GET was not an edge HIT")
        if not args.origin and len({item["colo"] for item in warmups}) > 1:
            failures.append(f"{url}: requests used different Cloudflare locations")
        for item in warmups:
            control = cache_directives(item["cacheControl"])
            browser_age = cache_seconds(control, "max-age")
            if "immutable" in control or ("no-cache" not in control and not 0 <= browser_age <= 300):
                failures.append(f"{url}: expected an explicit short HTML browser TTL")
                break
            if args.origin and (browser_age != 60 or cache_seconds(control, "s-maxage") != 300):
                failures.append(f"{url}: expected 60 seconds browser and 300 seconds shared freshness")
                break
            if item["encoding"] not in COMPRESSED_ENCODINGS:
                failures.append(f"{url}: expected compressed HTML")
                break
        for kind, asset in Assets(url, html).paths.items():
            assets.setdefault(kind, asset)
    missing = CONTENT_TYPES.keys() - assets.keys()
    if missing:
        failures.append(f"Could not discover generated assets of type {', '.join(sorted(missing))}")
    for kind, url in assets.items():
        headers, _ = probe(url, directory)
        print(json.dumps({"url": url, "kind": kind, **headers}))
        control = cache_directives(headers["cacheControl"])
        if cache_seconds(control, "max-age") < 31_536_000 or "immutable" not in control:
            failures.append(f"{url}: expected a one-year max-age and immutable")
        content_type = headers["type"].split(";")[0]
        if kind == "image":
            matches_type = content_type.startswith(CONTENT_TYPES[kind])
        else:
            matches_type = content_type in CONTENT_TYPES[kind]
        if headers["status"] != 200 or not matches_type:
            failures.append(f"{url}: expected a direct 200 {kind} response")
        if kind in {"css", "js"} and headers["encoding"] not in COMPRESSED_ENCODINGS:
            failures.append(f"{url}: expected compressed {kind}")
if args.check and failures:
    raise SystemExit("\n".join(failures))
