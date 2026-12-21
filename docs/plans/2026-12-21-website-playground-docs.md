# Website W2

Stack on 9ff1a74 (PR 5). Keep all deployment and backend changes out of scope.

1. Replace tests/website/site.test.mjs with checks for generated HTML links, docs fields,
   search files, simulation timelines and tool validation. Run with node --test.
2. Record ADR 0008 and link in docs/README.md. Add website/package.json, lockfile,
   astro.config.mjs and tsconfig.json. Move static assets to public/.
3. Build website/src/Layout.astro, style.css, pages/index.astro, playground.astro,
   architecture.astro, roadmap.astro, faq.astro and docs/[slug].astro.
   Share model.ts, playground.ts, guides/*.md and reference data across views.
4. Run npm test in website, check the built preview in Chrome, then run
   uv run ruff format --check ., uv run ruff check ., uv run mypy src tests,
   uv run pytest and gitleaks detect --source . --redact --no-git.
