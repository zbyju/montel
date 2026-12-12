import argparse
import gzip
import json
import re
from html.parser import HTMLParser
from pathlib import Path


class Islands(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.all_props = []
        self.charts = []
        self.feed(content.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        if tag != "astro-island":
            return
        attrs = dict(attrs)
        name = attrs.get("component-url", "").rsplit("/", 1)[-1].split(".", 1)[0]
        props = attrs.get("props", "{}")
        self.all_props.append(json.loads(props))
        if re.match(r"^(?:Children(?:By\w+|Total)|BabyboxCharts?)$", name):
            self.charts.append({"name": name, "client": attrs.get("client"), "propsBytes": len(props.encode("utf-8"))})


parser = argparse.ArgumentParser()
parser.add_argument("dist", type=Path)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
# Astro's Node adapter puts prerendered pages under dist/client.
root = args.dist / "client" if (args.dist / "client").is_dir() else args.dist
html = (root / "babybox" / "index.html").read_bytes()
islands = Islands(html)
chart_props_bytes = sum(chart["propsBytes"] for chart in islands.charts)
has_records_prop = any(isinstance(props, dict) and "records" in props for props in islands.all_props)
eager = [chart["name"] for chart in islands.charts if chart["client"] in ("load", "only")]
print(json.dumps({"htmlBytes": len(html), "htmlGzipBytes": len(gzip.compress(html, mtime=0)), "chartPropsBytes": chart_props_bytes, "hasRecordsProp": has_records_prop, "eagerCharts": eager, "charts": islands.charts}, indent=2))
if args.check:
    checks = {"Decoded HTML exceeds 70 KiB": len(html) > 70 * 1024, "Chart island props exceed 12 KiB": chart_props_bytes > 12 * 1024, "The page still serializes the full records prop": has_records_prop, "A chart still hydrates at startup": bool(eager)}
    failures = [message for message, failed in checks.items() if failed]
    if failures:
        raise SystemExit("\n".join(failures))
