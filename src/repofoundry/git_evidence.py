"""可选的只读 Git 工作树证据采集，失败不产生 Checkpoint。"""
from pathlib import Path
import subprocess

from repofoundry.store import StoreError


def is_test_file(path_str: str) -> bool:
    """启发式识别是否为测试文件或测试目录。"""
    p = path_str.lower()
    parts = Path(p).parts
    return (
        any(part in ("tests", "test", "__tests__") for part in parts)
        or p.startswith("test_")
        or p.endswith("_test.py")
        or p.endswith("_test.go")
        or ".test." in p
        or ".spec." in p
        or "test_" in Path(p).name
    )


def analyze_git_status(raw_status: str) -> str:
    """分析 Git short status 中的改动分布，区分源码与测试文件变动。"""
    code_modified = 0
    test_modified = 0
    test_deleted = []

    for line in raw_status.splitlines():
        if line.startswith("##") or not line.strip():
            continue
        if len(line) >= 3:
            st = line[:2]
            file_part = line[3:].strip()
            if " -> " in file_part:
                file_part = file_part.split(" -> ")[-1]
            if is_test_file(file_part):
                test_modified += 1
                if "D" in st:
                    test_deleted.append(file_part)
            else:
                code_modified += 1

    summary_parts = [f"code files: {code_modified}", f"test files: {test_modified}"]
    if test_deleted:
        summary_parts.append(f"ALERT test files deleted: {', '.join(test_deleted)}")

    return f"Git inspection ({', '.join(summary_parts)})"


def capture_git(root: Path) -> str:
    try:
        result = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "status", "--short", "--branch"],
                                capture_output=True, text=True, check=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise StoreError(f"Unable to capture Git status: {exc}") from exc
    raw_status = result.stdout.rstrip()
    analysis = analyze_git_status(raw_status)
    return f"Git status (captured before checkpoint; may change):\n{raw_status}\n[{analysis}]"
