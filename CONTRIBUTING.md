# Contributing to Dharana

Please follow the [code of conduct](CODE_OF_CONDUCT.md). For a possible
vulnerability or data exposure, use [private reporting](SECURITY.md).
Keep the details out of issues, pull requests and CI logs.

## Choose a change

Check the [roadmap](docs/ROADMAP.md) and existing issues. For a bug, share
a minimal example using invented data. For a new feature, describe the
workflow and agree on scope before making a large change.

Fork the repository if you need write access. Create a topic branch from
current upstream main. Read the [engineering rules](AGENTS.md) and the
[tool contracts](docs/SPEC.md). For changes spanning modules, put a short
plan in `docs/plans/`. Discuss dependencies and security boundaries first
and record architectural decisions in [docs/adr](docs/adr/).

## Run the checks

From the repository root with Python 3.12+ and uv, start with the unit
tests. They need no Docker services or provider keys.

```sh
uv sync --locked
uv run pytest tests/unit -q
```

For behavior changes, write a failing test first. Include a regression
test for each fix. Before opening a pull request, run the following with
Gitleaks installed.

```sh
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run pytest -rs
gitleaks detect --source . --redact --no-git
```

Report skipped checks. CI supplies disposable PostgreSQL, Redis and
FalkorDB services. Keep provider tests opt-in. For website changes,
use Node.js 26 and run `npm ci`, `npm audit` and `npm test` in `website/`.

## Submit a pull request

Review the diff for credentials, local paths and real memory content.
Keep fixtures synthetic and never commit .env files. Target main with one
focused change. Link the issue or plan, explain the impact and list checks
and gaps. Maintainers coordinate independent review and merge approval.
See the [changelog](CHANGELOG.md) for user-visible changes and the
[Apache-2.0 license](LICENSE) for project terms.
