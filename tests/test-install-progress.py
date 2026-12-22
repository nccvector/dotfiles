"""Exercise the installer without downloading or installing Nix."""
from pathlib import Path
import os
import subprocess
import tempfile

installer = Path(__file__).resolve().parents[1] / "install.sh"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)

    def stub(name, body):
        path = root / name
        path.write_text("#!/bin/sh\nset -eu\n" + body)
        path.chmod(0o700)

    stub("sleep", "exec /bin/sleep 0.1")
    stub("nix-build", """
        /bin/sleep 0.5
        echo /bootstrap
        exit "${BUILD_STATUS:-0}"
    """)
    stub("nix-shell", """
        test "$NIX_BUILD_SHELL" = /bootstrap/bin/bash
        while [ "$1" != --run ]; do shift; done
        export DOTFILES_RUNNER="$HOME/runner"
        exec sh -c "$2"
    """)
    stub("runner", """
        test -z "${DOTFILES_PROGRESS:-}"
        /bin/sleep 0.4
        exec sh -c "$DOTFILES_COMMAND"
    """)
    for status in (0, 17):
        env = dict(HOME=tmp, TMPDIR=tmp, PATH=tmp + ":/usr/bin:/bin",
                   BUILD_STATUS=str(status))
        result = subprocess.run(
            [os.environ.get("TEST_SHELL", "sh"), str(installer), "--command", "echo hello"],
            env=env, capture_output=True, text=True, timeout=5,
        )
        assert result.returncode == status, result
        assert "Preparing the pinned Bash" in result.stderr and "elapsed" in result.stderr, result
        assert result.stdout == ("" if status else "hello\n"), result
        assert ("Tools ready" in result.stderr) == (status == 0), result
        assert "elapsed" not in result.stderr.partition("Tools ready")[2], result
        assert not list(root.glob("dotfiles-bootstrap.*"))
