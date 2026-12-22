"""Fail publication if a generated page or local link is missing."""
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

root, work = (Path(arg).resolve() for arg in sys.argv[1:])
urls = ElementTree.parse(root / "sitemap.xml").findall(".//{*}loc")
index = (root / "llms.txt").read_text()
full = (root / "llms-full.txt").read_text()


class Checker(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.canonical = None
        self.headings = 0
        self.ids = {}
        self.links = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'h1':
            self.headings += 1
        if attributes.get("rel") == "canonical":
            self.canonical = attributes["href"]
        link = attributes.get("href") or attributes.get("src")
        if "id" in attributes:
            key = attributes["id"]
            assert key not in self.ids, f"Duplicate ID {key} on {self.path}"
            self.ids[key] = link if tag == "a" else None
        if link:
            self.links.add(link)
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
    if page == root / "index.html":
        home = checker.ids
    if "reference" in page.relative_to(root).parts:
        module = page.parent.relative_to(root / "reference")
        assert (work / module).is_file(), f"Missing module {module}"
        assert f"https://github.com/open-geocomputing/OpenEarthEngineLibrary/blob/master/{module}" in checker.links
    assert checker.headings == 1 and checker.canonical, page
    assert checker.canonical not in canonical, page
    canonical.add(checker.canonical)
    if "reference" in page.relative_to(root).parts:
        assert checker.canonical in index and checker.canonical in full, page
assert canonical == {url.text for url in urls}
assert (root / "llm.txt").read_text() == index
print(f"Verified links and canonical URLs on {len(pages)} pages")


def function_paths(tree):
    for entry in tree.values():
        if isinstance(entry, dict):
            if "fullPath" in entry:
                yield entry["fullPath"]
            else:
                yield from function_paths(entry)


published = set(function_paths(json.loads((work / "published.json").read_text())))
current = set(function_paths(json.loads((root / "doc.json").read_text())))
bookmarks = {
    "How-to-contribute": "./contribute/",
    "About": "./about/",
    ".colab.AuthAndInitilize": "./python/",
}
for path in published | current:
    bookmarks[path] = "./reference/" + path.lstrip(".").replace(".", "/") + "/"
for key, destination in bookmarks.items():
    assert home.get(key) == destination, f"Broken bookmark #{key} expected {destination}"
for key in ["startPage", "SFLoad", "refOeel"]:
    assert key in home, f"Missing homepage anchor #{key}"
print(f"Verified {len(bookmarks)} legacy routes and 3 homepage anchors")
