"""Exercise the drill's failure path without starting services."""

import os
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "mapping", ["", "127.0.0.1:0", "127.0.0.1:99999", "127.0.0.1:bad", "0.0.0.0:6379"]
)
def test_missing_container_port_stops_before_migration(
    tmp_path: Path, mapping: str
) -> None:
    docker = tmp_path / "docker"
    docker.write_text("""#!/bin/sh
case "$1" in
    port) test -n "$MAPPING" || exit 1; echo "$MAPPING" ;;
    exec) echo PONG ;;
    *) echo fixture ;;
esac
""")
    uv = tmp_path / "uv"
    uv.write_text('#!/bin/sh\ntouch "$MARKER"\nexit 1\n')
    for script in (docker, uv):
        script.chmod(0o700)
    marker = tmp_path / "migration"
    run = subprocess.run(
        ["bash", "scripts/recover-local.sh"],
        env=dict(
            os.environ,
            PATH=f"{tmp_path}:{os.environ['PATH']}",
            MARKER=str(marker),
            MAPPING=mapping,
        ),
        timeout=5,
        capture_output=True,
    )
    assert run.returncode != 0
    assert not marker.exists()
