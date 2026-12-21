# Website release status

Base main 45e71d4. Update the static site before production readiness.

1. Add failing release, scope, limit and example checks in tests/website/site.test.mjs.
2. Update website/src/model.ts, playground.ts, Questions.astro, pages/{index,
   architecture,playground,roadmap,docs/[slug]}.astro and guides/{auth,config,
   first,integrations,limits,operations,start,time}.md. Distinguish local
   verification from public rollout. Keep simulated responses offline.
3. Verify npm test in website, Ruff, mypy, pytest and Gitleaks. Push and review.
