import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("targets", "failure", "blocked", "scans"),
    [
        (["main"], False, True, 0),
        (["feature", "main"], False, True, 1),
        (["feature", "maintenance"], False, False, 2),
        (["feature"], True, True, 1),
    ],
)
def test_pre_push(
    tmp_path: Path, targets: list[str], failure: bool, blocked: bool, scans: int
) -> None:
    scanner = tmp_path / "gitleaks"
    scanner.write_text('#!/bin/sh\necho "$*" >> scans\nexit "$FAIL"\n')
    scanner.chmod(0o755)
    refs = "".join(
        f"HEAD {str(i) * 40} refs/heads/{target} {'0' * 40}\n"
        for i, target in enumerate(targets, 1)
    )
    result = subprocess.run(
        [Path("scripts/pre-push").resolve()],
        input=refs,
        cwd=tmp_path,
        env={"PATH": f"{tmp_path}:/usr/bin:/bin", "FAIL": str(int(failure))},
        text=True,
        check=False,
    )
    assert bool(result.returncode) == blocked
    log = tmp_path / "scans"
    assert (log.read_text().splitlines() if log.exists() else []) == [
        f"git . --redact --log-opts=-m {str(i) * 40}" for i in range(1, scans + 1)
    ]


def test_ci_security_checks() -> None:
    workflow = Path(".github/workflows/ci.yml").read_text()
    assert "ruff check --select S --ignore S101 src" in workflow
    assert "fetch-depth: 0" in workflow
    assert "dir /repo --redact" in workflow
    assert "git /repo --redact" in workflow
