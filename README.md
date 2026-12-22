# Open Earth Engine Library

Open Earth Engine Library is a collection of Google Earth Engine helper modules organized by domain, including algorithms, image and collection helpers, export utilities, map widgets, and plotting helpers.

## Module Pattern

Each module exposes `createDocumentation()` for static metadata and `createFunction()` for runtime behavior. Documentation generation may run outside the Earth Engine Code Editor, so module-level code should avoid direct `ee`, `Map`, `ui`, or other Earth Engine globals. Put Earth Engine-dependent constants, helper functions, and runtime logic inside `createFunction()`.

## Landsat

`Algorithms/Landsat/cropToOverlapFree` crops each image in a homogeneous Landsat collection to the matching cleaned WRS path/row geometry. Its Earth Engine-specific WRS asset setup and image helpers are initialized inside `createFunction()` so documentation generation can read the module without requiring `ee`.

## Documentation website

[Browse the OEEL reference](https://www.open-geocomputing.org/OpenEarthEngineLibrary/). Edit the module metadata for API changes and `.github/site/` for the layout, guides and renderer. The documentation workflow runs on master pushes, daily for examples and mirrored changes, and on manual dispatch. It publishes only changed output to the gh-pages branch and requests a GitHub Pages build. The Earth Engine mirror runs independently.

For a local preview, use Python 3.12+, Node.js, Git, curl and tar. Run these commands at the repository root with origin/gh-pages available locally.

```sh
bash .github/site/build.sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory .pages
```

Open [the local site](http://127.0.0.1:8765/). The build reads modules from HEAD, the documentation extractor and logo from origin/gh-pages, and the current templates from disk. For offline builds set `OEEL_EXAMPLES` to a local copy of `OpenEEL_Examples/doc/functionPerExample.json`. On download failure the build reuses the previous examples index if available.

Every function gets standalone HTML at `reference/<module>/<function>/` with nested directories for submodules. Old hash links redirect in the browser. The build also writes `sitemap.xml`, `doc.json`, `llms.txt`, its alias `llm.txt`, and `llms-full.txt` at the project URL. Domain-wide crawler settings belong to the parent site.

### Bookmark compatibility

Keep the original fragment URLs working, including `#.Image.kriging`, `#.colab.AuthAndInitilize`, `#How-to-contribute` and `#About`. Navigation links carry the original fragment IDs. JavaScript follows those links on initial load and hash changes. The build compares these targets with the published gh-pages metadata, checks the homepage anchors and validates function source links before deployment. Preserve old URLs when moving a function.
