"""Build the OEEL reference using only the Python standard library."""
import json
import re
import shutil
import sys
from collections import defaultdict
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

source, out = map(Path, sys.argv[1:])
assets = Path(__file__).parent
base = "https://www.open-geocomputing.org/OpenEarthEngineLibrary/"
repo = "https://github.com/open-geocomputing/OpenEarthEngineLibrary"
examples_repo = "https://github.com/open-geocomputing/OpenEEL_Examples"
data = json.loads((source / "doc.json").read_text())
examples = json.loads((source / "examples.json").read_text())
template = Template((assets / "page.html").read_text())
groups = defaultdict(list)


def collect(tree):
    for key in sorted(tree, key=str.casefold):
        item = tree[key]
        if not isinstance(item, dict):
            continue
        if "fullPath" in item:
            path = item["fullPath"][1:]
            if not re.fullmatch(r'[\w$-]+(?:\.[\w$-]+)+', path):
                raise ValueError(path)
            groups[path.split('.')[0]].append((path, item))
        else:
            collect(item)


collect(data)
count = sum(map(len, groups.values()))
if not count or not isinstance(examples, dict):
    raise ValueError("Invalid documentation or example index")

# A scheduled check with unchanged metadata should produce no commit.
previous = out / "doc.json"
if previous.exists():
    old = json.loads(previous.read_text())
    if dict(old, timeSinceEpoch=0) == dict(data, timeSinceEpoch=0):
        data["timeSinceEpoch"] = old["timeSinceEpoch"]
previous.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2))
(out / "examples.json").write_text(json.dumps(examples, sort_keys=True, indent=2))
for asset in ["site.css", "site.js"]:
    shutil.copy(assets / asset, out / asset)
(out / ".nojekyll").touch()


def plain(value):
    return re.sub(r'</?code>', '', str(value)).strip()


def call_template(name, inputs):
    lines = []
    for arg in inputs:
        if arg["name"] == "Return":
            continue
        default = arg.get("defaultValue")
        comment = "// " if arg.get("optional") or default is not None else ""
        value = arg["name"]
        if default is not None:
            value = json.dumps(default, ensure_ascii=False)
            if isinstance(default, str) and default.startswith("ee."):
                value = default
        lines.append(f'  {comment}{arg["name"]}: {value},')
    return name + "({\n" + "\n".join(lines) + "\n});" if lines else name + "();"


def code(value, language="JavaScript", template=None):
    copy = f' data-copy="{escape(template)}"' if template else ""
    label = "Copy template" if template else "Copy"
    tokens = re.split(r"""('[^']*'|"[^"]*"|\b(?:var|function|from|import)\b|\w+(?=\())""", value)
    for i, token in enumerate(tokens):
        tokens[i] = escape(token)
        if i % 2:
            kind = "string" if token.startswith(("'", '"')) else "keyword" if token in {"var", "function", "from", "import"} else "fn"
            tokens[i] = f'<span class="{kind}">{tokens[i]}</span>'
    return (f'<div class="snippet"><button hidden class="copy"{copy}>{label}</button>'
            f'<pre tabindex="0" aria-label="{language}"><code>{"".join(tokens)}</code></pre></div>')


def url(path):
    return "reference/" + path.replace(".", "/") + "/"


def navigation(root, current):
    parts = []
    for group, items in groups.items():
        opened = " open" if current.startswith(group + ".") else ""
        parts.append(f'<details{opened}><summary>{group}<small>{len(items)}</small></summary>')
        for path, item in items:
            active = ' aria-current="page"' if path == current else ""
            ref = item["reference"]
            terms = " ".join([path, ref["name"], plain(ref["description"])])
            parts.append(f'<a{active} id=".{path}" data-search="{escape(terms)}" href="{root}{url(path)}">'
                         f'{path.split(".", 1)[1]}</a>')
        parts.append('</details>')
    return ''.join(parts)


links = []
index = [f"# Open Earth Engine Library (OEEL)\n\n> Google Earth Engine helpers for JavaScript and Python.\n",
         f"## Guides\n\n- [Getting started]({base})\n- [Python]({base}python/)\n"
         f"- [Contributing]({base}contribute/)\n- [Full reference]({base}llms-full.txt)\n"
         f"- [JSON metadata]({base}doc.json)"]
js = "var oeel = require('users/OEEL/lib:loadAll');"
py = "from oeel import oeel"
colab = py + "\noeel.colab.AuthAndInitilize()"
map_code = """import geemap
Map = geemap.Map(center=(0, 0), zoom=4)
oeel.setMap(Map)
Map"""
external = """external = oeel.requireJS('./example.js')
external.simplePrint('Hello Earth!')"""
full = [index[0], f"## Installation\n\nJavaScript: `{js}`\n\nPython: `pip install oeel`, then `{py}`.\n"
        "Use oeel.refs() to inspect licenses and citations for functions used."]


def page(route, title, description, body, current=""):
    root = "../" * route.count("/") or "./"
    canonical = base + route
    links.append(canonical)
    folder = out / route
    folder.mkdir(exist_ok=True, parents=True)
    metadata = dict(name=title, description=description, url=canonical)
    metadata.update({"@context": "https://schema.org", "@type": "TechArticle"})
    html = template.substitute(
        root=root, title=escape(title), description=escape(description[:180]),
        canonical=canonical, repo=repo, body=body, nav=navigation(root, current),
        banner="compact" if route else "home", schema=json.dumps(metadata).replace("<", r"\u003c"),
        home='aria-current="page"' if not route else '',
        python='aria-current="page"' if route == 'python/' else '')
    (folder / "index.html").write_text(html)


for group, items in groups.items():
    index.append("## " + group + "\n")
    for path, item in items:
        ref = item["reference"]
        desc = plain(ref["description"])
        name = "oeel." + path
        href = url(path)
        source_url = repo + "/blob/master/" + path.replace(".", "/")
        index.append(f'- [{name}]({base}{href}): {" ".join(desc.split())}')
        args = [i["name"] for i in item["inputs"] if i["name"] != "Return"]
        signature = f'{name}({", ".join(args)})'
        full.extend([f'\n## {name}\n\n{base}{href}\n\n{desc}\n\n`{signature}`\n', f'Source: {source_url}'])
        license_name = escape(ref.get("license", ""))
        body = (f'<div class="tools"><span>{license_name}</span>'
                f'<a href="{source_url}">View source &lt;/&gt;</a></div>'
                f'<h1>{name}(...)</h1>' + code(signature, template=call_template(name, item["inputs"])))
        body += f'<p class="lead"><strong>{escape(ref["name"])}.</strong> {escape(desc)}</p>'
        if ref.get("experimental"):
            body += '<mark>Experimental function</mark>'
            full.append("Experimental function")
        params, returns = [], []
        for i in item["inputs"]:
            result = i["name"] == "Return"
            label = i["name"]
            detail = plain(i.get("description", ""))
            flags = "" if result else ("Optional" if i.get("optional") else "Required")
            if i.get("defaultValue") is not None:
                flags = "Default " + json.dumps(i["defaultValue"], ensure_ascii=False)
            kind = i.get("type", "")
            full.append(f'- {label} ({kind}) {flags} — {detail}')
            row = (f'<dt><code>{escape(label)}</code> <span>{escape(kind)}</span>'
                   f' <small>{escape(flags)}</small></dt><dd>{escape(detail)}</dd>')
            (returns if result else params).append(row)
        body += '<h2>Arguments</h2>' + ('<dl>' + ''.join(params) + '</dl>' if params else '<p>None</p>')
        if returns:
            body += '<h2>Result</h2><dl>' + ''.join(returns) + '</dl>'
        demos = examples.get("OpenEEL." + path, [])
        if demos:
            body += '<h2>Examples in Earth Engine</h2>'
            for demo in demos:
                target = 'https://code.earthengine.google.com/?scriptPath=users/OEEL/examples:' + quote(demo)
                body += f'<p><a href="{target}">{escape(demo)} ↗</a></p>'
                full.append(f'- [{demo}]({target})')

        for key in ["license", "contributors", "DOI"]:
            value = ref.get(key)
            if value:
                if isinstance(value, list):
                    value = ", ".join(map(str, value))
                full.append(f'{key}: {value}')
                text = escape(str(value))
                if key == "DOI":
                    text = f'<a id="doi" href="https://doi.org/{quote(value)}">{text}</a>'
                if key != "license":
                    body += f'<p class="{key}">{key.capitalize() if key != "DOI" else "How to cite"} · {text}</p>'
        page(href, name + " – Google Earth Engine", desc, body, path)

page("", "Open Earth Engine Library (OEEL)", f"Browse {count} open-source Google Earth Engine functions for satellite imagery, time series, geometry and visualization. Get started with JavaScript or Python.", f"""
<h1 id="startPage">How to use the library?</h1>
<p>Import OEEL in the <a href="https://code.earthengine.google.com/">Google Earth Engine Code Editor</a>, then call any of the {count} functions listed under Documentation.</p>
{code(js)}
<h2 id="SFLoad">Single file load</h2>
<p>For faster loading in Earth Engine Apps, use the minified single-file version. Keep the standard import for debugging.</p>
{code(js.replace('loadAll', 'loadAllSF'))}
<h2 id="refOeel">Which functions did I use?</h2>
<p>Add this line at the end of your script to list the functions you used, their licenses and any citation details.</p>
{code("print('List of functions used', oeel.refs());")}
<h2>How to use OEEL from Python?</h2>
<p>Install the package, then import the library in your Python script or notebook.</p>
{code('pip install oeel', 'Shell')}
{code(py, 'Python')}
<p><a href="python/">Python and Colab setup, maps and JavaScript examples →</a></p>
<h2>Licenses</h2><p>The library architecture is licensed under LGPLv3 or later. Each function has its own license listed on its documentation page.</p>""")

page("python/", "Python and Colab", "Install OEEL for Python, authenticate in Colab and display Earth Engine maps with geemap.", f"""
<h1>Python and Colab</h1><p>Install OEEL in your Python environment.</p>{code("pip install oeel", "Shell")}
<h2>Authenticate in Colab</h2><p>With the browser extension installed, use the Colab helper to authenticate and initialize Earth Engine.</p>
{code(colab, "Python")}
<a href="https://gist.github.com/mgravey/4842fe18b38bd6be6635902f36844908">View the notebook ↗</a>
<h2>Display a map</h2><p>Install geemap first. Some Code Editor Map and Export features are unavailable in Python.</p>
{code(map_code, "Python")}
<h2>Load local JavaScript</h2><p>Save this function in <code>example.js</code>.</p>
{code('exports.simplePrint = function(value) { print(value); };')}
{code(external, "Python")}""")
page("contribute/", "Contribute to OEEL", "Report bugs, improve examples and document new Google Earth Engine functions.", f"""
<h1>Contribute to OEEL</h1><p><a href="{repo}/issues">Report an issue</a> with a small reproducible script, or submit a pull request.
Use the source link on any function page to correct its documentation. Add examples in the <a href="{examples_repo}">examples repository</a>.</p>
<h2>Add a function</h2><p>Copy the <a href="{repo}/blob/master/DarftNewFunction">module template</a> into the appropriate module directory, or <a href="https://code.earthengine.google.com/?scriptPath=users%2FOEEL%2Flib%3ADarftNewFunction">open the template in Earth Engine</a>.
Define each input's name, description, type, optional flag and default value. Separate supported types with <code>|</code>. Include a <code>Return</code> entry only for functions that return a value.</p>
<p>Set the reference name, description, license and contributors. Add a DOI or experimental flag when applicable.
Expose the metadata via <code>createDocumentation()</code>. Put runtime behavior in <code>createFunction()</code>, using <code>internal.readInputs</code> for positional and named arguments and <code>internal.addRef</code> for citations.</p>""")
page("about/", "About OEEL", "The origins of the Open Earth Engine Library and its open-source licenses.", """
<h1>About OEEL</h1><p class="lead">The Open Earth Engine Library is part of the <a href="https://www.open-geocomputing.org/">Open Geocomputing initiative</a>. It makes algorithms reusable across the Google Earth Engine community.</p>
<h2>Origins</h2><p>Mathieu Gravey started the library during his PhD at the <a href="https://www.unil.ch/">University of Lausanne</a>. Dr. Raphaël Nussbaumer designed the original website.</p>
<h2>Licensing</h2><p>The library architecture is licensed under LGPLv3 or later. Check each function’s reference page for its license and credits.</p>""")

for filename in ["llms.txt", "llm.txt"]:
    (out / filename).write_text('\n'.join(index) + '\n')
(out / "llms-full.txt").write_text('\n'.join(full) + '\n')
(out / "sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'<url><loc>{link}</loc></url>\n' for link in links) + '</urlset>\n')
for file in (out / "reference").rglob("index.html"):
    if base + file.parent.relative_to(out).as_posix() + "/" not in links:
        file.unlink()
print(f"Built {len(links)} pages for {count} functions")
