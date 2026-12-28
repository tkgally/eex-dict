#!/usr/bin/env python3
"""Write sitemap.xml for the built site, listing every page in it.

    python3 tools/make_sitemap.py <built site> <address of the site>
    python3 tools/make_sitemap.py docs https://www.gally.net/eex-dict/

Run by .github/workflows/pages.yml after each build, so the sitemap is as new as the site. The gally.net
sitemap (https://www.gally.net/sitemap.xml, rebuilt daily by tkgally/gally-net) points to this one.

Addresses are written as Cloudflare serves them: x.html as x, and index.html as its folder. Left out are 404.html,
random.html, pages marked noindex, and pages that only redirect. Above MAX_URLS pages (the sitemap format allows
50,000 in a file) the list goes in sitemap-1.xml, sitemap-2.xml, … and sitemap.xml becomes the index of those.
Python standard library only.
"""

import re
import sys
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

MAX_URLS = 45000
NOT_LISTED = {"404.html", "random.html"}
SKIP_RE = re.compile(r"""<meta\s[^>]*(?:content=["'][^"']*noindex|http-equiv=["']refresh)""", re.I)
HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n'
NS = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'


def page_urls(site, base):
    """The addresses of the pages under `site`, sorted."""
    urls = []
    for path in site.rglob("*.html"):
        rel = path.relative_to(site).as_posix()
        if rel in NOT_LISTED:
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            head = f.read(20000).split("</head>")[0]
        if SKIP_RE.search(head):
            continue
        address = re.sub(r"(^|/)index$", r"\1", rel[:-len(".html")])
        urls.append(base.rstrip("/") + "/" + quote(address))
    return sorted(urls)


def write_sitemap(site, base, limit=MAX_URLS):
    """Write sitemap.xml (and its parts, if there are too many pages for one file). Returns the number of pages."""
    urls = page_urls(site, base)
    if not urls:
        raise SystemExit("make_sitemap: no pages in %s" % site)

    def urlset(part):
        return HEAD + "<urlset %s>\n" % NS + "".join("  <url><loc>%s</loc></url>\n" % escape(u) for u in part) + "</urlset>\n"

    if len(urls) <= limit:
        (site / "sitemap.xml").write_text(urlset(urls), encoding="utf-8")
        return len(urls)
    names = []
    for n, start in enumerate(range(0, len(urls), limit), 1):
        names.append("sitemap-%d.xml" % n)
        (site / names[-1]).write_text(urlset(urls[start:start + limit]), encoding="utf-8")
    rows = "".join("  <sitemap><loc>%s/%s</loc></sitemap>\n" % (escape(base.rstrip("/")), name) for name in names)
    (site / "sitemap.xml").write_text(HEAD + "<sitemapindex %s>\n" % NS + rows + "</sitemapindex>\n", encoding="utf-8")
    return len(urls)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print("make_sitemap: %d pages" % write_sitemap(Path(sys.argv[1]), sys.argv[2]))
