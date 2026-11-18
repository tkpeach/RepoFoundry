"""可选的只读 Git 工作树证据采集，失败不产生 Checkpoint。"""
import subprocess
from pathlib import Path

from repofoundry.store import StoreError


def capture_git(root: Path) -> str:
    try:
        result = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "status", "--short", "--branch"],
                                capture_output=True, text=True, check=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise StoreError(f"Unable to capture Git status: {exc}") from exc
    return "Git status (captured before checkpoint; may change):\n" + result.stdout.rstrip()
