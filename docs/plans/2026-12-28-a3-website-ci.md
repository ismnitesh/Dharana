# A3 — Patch website dependencies and run website CI

Base `origin/main` at `fcc64c8`. All six open alerts (#4–#9) affect
domutils 3.2.2 via Astro, SVGO and css-select.

1. Add a failing lockfile check in tests/website/dependencies.test.mjs.
   Retain the SVGO stylesheet test for compatibility.
2. Scope a patched domutils version in website/package.json and regenerate
   website/package-lock.json. Run npm ci, npm audit, npm ls and npm test.
3. Add the website job to .github/workflows/ci.yml. Document the workaround
   in docs/adr/0016-website-domutils.md, docs/README.md, docs/READINESS.md
   and docs/PUBLIC_RELEASE.md. Confirm alert closure after merge.
4. Run Ruff, mypy, pytest and Gitleaks. Submit for independent review.
