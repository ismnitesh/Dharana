# Local site

Use Node 26 and npm in this directory. No gateway, cloud credentials or model keys are needed.

```sh
npm ci
npm test
```

This checks the TypeScript modules, builds Astro, generates the Pagefind index
and runs the Node tests. Rebuild after edits with `npm run build`.
From the repository root preview with

```sh
uv run python -m http.server 8080 --bind 127.0.0.1 --directory website/dist
```

Visit http://127.0.0.1:8080/ and search with Ctrl or Command + K.
The searchable Markdown lives in src/guides. Tool references and playground
fixtures share src/model.ts. Only public guides belong in this build.

The deployment artifact is the contents of dist/ at the origin root.
Keep the _astro and pagefind directories intact and serve WebAssembly as
application/wasm. Paths use explicit .html object keys. Set index.html as
the default root object and use 404.html for missing pages. The sitemap
assumes the proposed public website hostname. Resolve routing for the existing
MCP resource and discovery paths before pointing that hostname at a CDN.
