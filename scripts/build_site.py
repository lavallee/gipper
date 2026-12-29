"""Render the Pages site from owned HTML/CSS and public Markdown guides.

The shared Lyra Forge header, footer and head tags sit between `<!-- lf:... -->`
markers and docs/lf/ holds their assets; kit's estate_sync.py owns both. A build
keeps what each page in docs/ already has there and stamps the current version.
"""
import html
import re
import shutil
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
BASE = "https://github.com/lavallee/gipper/blob/main/"
GUIDES = {
    "quickstart": ROOT / "docs/quickstart.md",
    "serverless": ROOT / "docs/serverless.md",
    "clients": ROOT / "docs/clients.md",
    "placement": ROOT / "docs/placement.md",
    "custody": ROOT / "docs/custody.md",
    "lessons": ROOT / "docs/lessons.md",
    "security": ROOT / "SECURITY.md",
}
DEST = ROOT / "docs"
REGION = re.compile(r"<!-- lf:(\w+) -->.*?<!-- /lf:\1 -->", re.S)
md = MarkdownIt("commonmark").enable("table")


def render_guide(slug, source):
    tokens = md.parse(source.read_text())
    for token in tokens:
        for child in token.children or []:
            if child.type != "link_open":
                continue
            href = child.attrGet("href") or ""
            parts = urlsplit(href)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            target = (source.parent / parts.path).resolve()
            mapped = next((name for name, path in GUIDES.items() if path == target), None)
            url = f"{mapped}.html" if mapped else BASE + str(target.relative_to(ROOT))
            if parts.fragment:
                url += "#" + parts.fragment
            child.attrSet("href", url)
    title = next(t.content for t in tokens if t.type == "inline")
    # The page's own h1 goes in the hero band; the rest is the guide.
    assert tokens[0].type == "heading_open" and tokens[0].tag == "h1", source
    heading = md.renderer.render(tokens[:3], md.options, {}).strip()
    guides = "".join(f'<li><a href="{name}.html">{html.escape(guide_title(path))}</a></li>'
                     for name, path in GUIDES.items() if name != slug)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark light"><title>{html.escape(title)} — gipper</title>
<meta name="description" content="{html.escape(title)}: documentation for the gipper GPU job runner.">
<link rel="canonical" href="https://lavallee.github.io/gipper/guides/{slug}.html">
<link rel="stylesheet" href="../admiralty-oss.css">
<link rel="stylesheet" href="../style.css">
<!-- lf:head --><!-- /lf:head -->
</head>
<body>
<!-- lf:header --><!-- /lf:header -->
<a class="skip" href="#main">Skip to content</a>
<div class="adm-hero-band"><div class="adm-wrap"><section class="adm-hero slim">{heading}</section></div></div>
<main class="adm-main" id="main"><div class="adm-wrap guide">
{md.renderer.render(tokens[3:], md.options, {})}<nav class="guide-list" aria-label="Guides"><ul>{guides}</ul>
<p><a href="https://github.com/lavallee/gipper/issues">Report a documentation issue</a></p></nav>
</div></main>
<!-- lf:footer --><!-- /lf:footer -->
</body>
</html>
'''


def guide_title(path):
    return next(t.content for t in md.parse(path.read_text()) if t.type == "inline")


def write_page(path, text):
    """Write a page, keeping the shared regions already in docs/ (a new guide borrows a sibling's)."""
    known = next((p for p in (path, DEST / "guides/security.html") if p.exists() and p.parent == path.parent), None)
    if known:
        old = {m[1]: m[0] for m in REGION.finditer(known.read_text())}
        text = REGION.sub(lambda m: old.get(m[1], m[0]), text)
    path.write_text(re.sub(r'(<span class="lf-ver">v)[^<]*', lambda m: m[1] + VERSION, text))


def main():
    DEST.mkdir(exist_ok=True)
    (DEST / "guides").mkdir(exist_ok=True)
    (DEST / ".nojekyll").touch()
    write_page(DEST / "index.html", (ROOT / "site/index.html").read_text())
    for name in ("style.css", "admiralty-oss.css"):
        shutil.copyfile(ROOT / "site" / name, DEST / name)
    for slug, source in GUIDES.items():
        write_page(DEST / "guides" / f"{slug}.html", render_guide(slug, source))
    print(f"Rendered gipper {VERSION}: landing page and {len(GUIDES)} guides")


if __name__ == "__main__":
    main()
