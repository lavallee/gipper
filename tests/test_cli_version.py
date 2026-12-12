import subprocess
import sys

from gipper import __version__


def test_cli_version():
    proc = subprocess.run(
        [sys.executable, "-m", "gipper.cli", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.stdout.strip() == f"gipper {__version__}"
