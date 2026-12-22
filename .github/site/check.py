"""Fail publication if a generated page or local link is missing."""
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

root = Path(sys.argv[1]).resolve()
urls = ElementTree.parse(root / "sitemap.xml").findall(".//{*}loc")
index = (root / "llms.txt").read_text()
full = (root / "llms-full.txt").read_text()


class Checker(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.canonical = None
        self.headings = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'h1':
            self.headings += 1
        if attributes.get("rel") == "canonical":
            self.canonical = attributes["href"]
        link = attributes.get("href") or attributes.get("src")
        if link and not urlparse(link).scheme:
            target = (self.path.parent / urlparse(link).path).resolve()
            if target.is_dir():
                target /= "index.html"
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError(f"{self.path}: broken link {link}")


pages = [root / "index.html", *root.glob("*/index.html"), *root.glob("reference/*/**/index.html")]
canonical = set()
for page in pages:
    checker = Checker(page)
    checker.feed(page.read_text())
    assert checker.headings == 1 and checker.canonical, page
    assert checker.canonical not in canonical, page
    canonical.add(checker.canonical)
    if "reference" in page.relative_to(root).parts:
        assert checker.canonical in index and checker.canonical in full, page
assert canonical == {url.text for url in urls}
assert (root / "llm.txt").read_text() == index
print(f"Verified links and canonical URLs on {len(pages)} pages")
