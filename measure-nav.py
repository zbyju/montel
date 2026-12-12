import argparse
import gzip
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROUTES = ("/", "/autoservis/", "/cerpadla/", "/zabezpeceni/")
IMPORTS = re.compile(
    rb"""(?:\bfrom|\bimport)\s*["'](\.[^"']+\.m?js)["']"""
)
OBSOLETE = re.compile(r"^(?:HamburgerNav|Pill|flowbite)[.-]", re.I)


class Page(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.roots = set()
        self.islands = []
        self.inline = []
        self.inline_script = False
        self.feed(content.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.inline_script = (
                "src" not in attrs
                and attrs.get("type", "") in ("", "module", "text/javascript")
            )
            if attrs.get("src"):
                self.roots.add(attrs["src"])
        elif tag == "link" and attrs.get("rel") == "modulepreload":
            if attrs.get("href"):
                self.roots.add(attrs["href"])
        elif tag == "astro-island":
            self.islands.append(attrs.get("component-url", ""))
            if attrs.get("client") in ("load", "only"):
                self.roots.update(
                    attrs[key] for key in ("component-url", "renderer-url") if attrs.get(key)
                )

    def handle_data(self, data):
        if self.inline_script:
            self.inline.append(data.encode("utf-8"))

    def handle_endtag(self, tag):
        if tag == "script":
            self.inline_script = False


def files_for_route(dist, route, urls):
    origin = "https://montel.test"
    pending = [urljoin(origin + route, url) for url in urls]
    files = {}
    while pending:
        url = pending.pop()
        parts = urlsplit(url)
        if parts.netloc != "montel.test" or not parts.path.endswith((".js", ".mjs")):
            continue
        if parts.path in files:
            continue
        content = (dist / parts.path.lstrip("/")).read_bytes()
        files[parts.path] = content
        pending.extend(urljoin(url, ref.decode()) for ref in IMPORTS.findall(content))
    return files


parser = argparse.ArgumentParser()
parser.add_argument("dist", type=Path)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
# The Node adapter places prerendered pages and assets under dist/client.
dist = args.dist / "client" if (args.dist / "client" / "index.html").is_file() else args.dist
failures = []
for route in ROUTES:
    page = Page((dist / route.strip("/") / "index.html").read_bytes())
    files = files_for_route(dist, route, page.roots)
    gzip_external = sum(len(gzip.compress(body, mtime=0)) for body in files.values())
    gzip_inline = len(gzip.compress(b"\n".join(page.inline), mtime=0)) if page.inline else 0
    print(json.dumps({
        "route": route,
        "externalJsFiles": len(files),
        "externalJsBytes": sum(map(len, files.values())),
        "externalJsGzipBytes": gzip_external,
        "inlineJsBytes": sum(map(len, page.inline)),
        "inlineJsStandaloneGzipBytes": gzip_inline,
        "islands": len(page.islands),
        "files": sorted(files),
    }))
    if page.islands or any(OBSOLETE.match(Path(path).name) for path in files):
        failures.append(f"{route}: client islands or legacy chunks remain")
    if gzip_external + gzip_inline > 20 * 1024:
        failures.append(f"{route}: first-party JavaScript exceeds the 20 KiB gzip budget")
if args.check and failures:
    raise SystemExit("\n".join(failures))
