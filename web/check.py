"""python web/check.py: every file and section the page points to exists, and every picture has a description."""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
problems, ids, anchors = [], [], []


def local(path, where):
    if path and not re.match(r"[a-z]+:|//", path) and not (ROOT / path.lstrip("/")).is_file():
        problems.append(f"{where}: {path} does not exist")


class Page(HTMLParser):
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            ids.append(a["id"])
        if (a.get("href") or "").startswith("#"):
            anchors.append(a["href"][1:])
        else:
            local(a.get("href"), tag)
        local(a.get("src"), tag)
        if "data-picture" in a:
            local(f"img/{a['data-picture']}.gif", tag)
        if tag == "img" and "alt" not in a:
            problems.append(f"img {a.get('src')} has no alt text")


Page().feed((ROOT / "index.html").read_text(encoding="utf-8"))
for path in re.findall(r"url\(([^)]+)\)", (ROOT / "style.css").read_text(encoding="utf-8")):
    local(path.strip("'\""), "style.css")
problems += [f"nothing has the id {x}" for x in anchors if x not in ids]
problems += [f"the id {x} is used more than once" for x in sorted(set(ids)) if ids.count(x) > 1]
print("\n".join(problems) or f"The page is fine: {len(ids)} ids, {len(anchors)} links inside it.")
sys.exit(bool(problems))
