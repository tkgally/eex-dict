"""Tests for tools/make_sitemap.py, on a small invented site."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_sitemap  # noqa: E402

BASE = "https://example.org/site/"


class MakeSitemap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name)
        for name, head in {"index.html": "", "about.html": "", "books/a/index.html": "", "books/a/01.html": "",
                           "w/café.html": "", "404.html": "", "random.html": "",
                           "hidden.html": '<meta name="robots" content="noindex">',
                           "moved.html": '<meta http-equiv="refresh" content="0; url=x">'}.items():
            path = self.site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("<html><head>%s</head><body>noindex</body></html>" % head, encoding="utf-8")

    def locs(self, name="sitemap.xml"):
        return re.findall("<loc>(.*?)</loc>", (self.site / name).read_text(encoding="utf-8"))

    def test_pages_have_the_addresses_cloudflare_serves(self):
        self.assertEqual(make_sitemap.write_sitemap(self.site, BASE), 5)
        self.assertEqual(self.locs(), [BASE, BASE + "about", BASE + "books/a/", BASE + "books/a/01", BASE + "w/caf%C3%A9"])

    def test_many_pages_are_split_under_an_index(self):
        make_sitemap.write_sitemap(self.site, BASE, limit=2)
        self.assertEqual(self.locs(), [BASE + "sitemap-%d.xml" % n for n in (1, 2, 3)])
        self.assertEqual(sum(len(self.locs("sitemap-%d.xml" % n)) for n in (1, 2, 3)), 5)


if __name__ == "__main__":
    unittest.main()
