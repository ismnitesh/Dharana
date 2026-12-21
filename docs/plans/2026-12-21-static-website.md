# Dharana local website

Base 12340f3 on main. Milestone 2.1 is complete. Keep 2.2 retrieval and
3.2 client onboarding visibly separate from implemented features.

1. Test the sample history and local navigation before building website/.
2. Create a self-contained static page with a memory visualization, interactive
   timeline, architecture, roadmap and short guide. Keep all data fictional.
3. Check keyboard interaction, reduced motion, narrow and wide layouts,
   links and repository gates. Leave deployment and DNS to the owner.

Preview from the repo root with
`uv run python -m http.server 8080 --bind 127.0.0.1 --directory website`.
Run the demo tests with `node --test tests/website/*.test.mjs`.
