"""验证工程交付模式（Delivery Profile）、客观事实存证与全生命周期交付门禁。"""
import json
from pathlib import Path
import subprocess
from uuid import UUID

import pytest
from typer.testing import CliRunner

from repofoundry.cli import app
from repofoundry.framework import resolve_work
from repofoundry.models import VerificationStatus
from repofoundry.work import WorkService

ROOT = Path(__file__).resolve().parents[1]
runner = CliRunner()


def run(*args):
    return runner.invoke(app, list(args))


def test_engineering_delivery_example_resolves_all_delivery_plugins():
    example_root = ROOT / "examples" / "engineering-delivery"
    doctor_res = run("doctor", str(example_root))
    assert doctor_res.exit_code == 0, doctor_res.output

    resolution = resolve_work(example_root)
    plugin_names = [p.name for p in resolution.plugins]
    assert "work-checkpoint" in plugin_names
    assert "profile-delivery" in plugin_names
    assert "delivery-spec-criteria" in plugin_names
    assert "delivery-test-integrity" in plugin_names
    assert "delivery-blast-radius" in plugin_names
    assert "delivery-review-brief" in plugin_names


def test_delivery_lifecycle_and_run_check_and_close_gate(tmp_path):
    project_root = tmp_path / "delivery_proj"
    project_root.mkdir()
    (project_root / ".foundation").mkdir()
    (project_root / ".foundation" / "project.yaml").write_text("""protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
profiles: [delivery]
verification:
  kind: automated
  description: 运行自动化测试
  command: python3 -c "import sys; sys.exit(0)"
recording_policy: advisory
""", encoding="utf-8")

    # 1. 初始化 Git 并提交初始代码
    subprocess.run(["git", "init", "-q", str(project_root)], check=True)
    (project_root / "README.md").write_text("# Delivery Proj", encoding="utf-8")
    subprocess.run(["git", "-C", str(project_root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(project_root), "commit", "-q", "-m", "init"], check=True)

    # 2. 立项开工 (work open)
    res_open = run("work", "open", "实现核心算法与防御逻辑", "--project", str(project_root))
    assert res_open.exit_code == 0, res_open.output
    work_id = res_open.stdout.strip().split()[-1]

    # 3. 设定验收门禁 (work criteria)
    res_criteria = run(
        "work", "criteria", work_id,
        "--text", "所有测试用例通过，无异常崩溃，必须具备客观机器存证",
        "--reason", "设立交付标准",
        "--project", str(project_root),
    )
    assert res_criteria.exit_code == 0, res_criteria.output

    # 4. 执行失败的测试存证 (run-check: failed)
    res_fail_check = run(
        "work", "run-check", work_id,
        "--command", 'python3 -c "import sys; sys.exit(1)"',
        "--progress", "红灯用例复现问题",
        "--project", str(project_root),
    )
    assert res_fail_check.exit_code == 0
    assert "FAILED" in res_fail_check.stdout

    # 校验事件：断言类型为 fact，且被 delivery-test-integrity 自动注入失败提示
    service = WorkService(project_root)
    events = service.store.events()
    last_event = events[-1]
    assert last_event.assertion_kind == "fact"
    assert last_event.source == "verifier"
    assert last_event.payload["verification_status"] == "failed"
    annotations = last_event.payload.get("checkpoint_annotations", [])
    assert any("严禁通过删改现有测试用例" in a["text"] for a in annotations)

    # 门禁校验：此时尝试关闭应被拦截（因为当前为 failed）
    res_bad_close = run("work", "close", work_id, "--reason", "提前结束", "--project", str(project_root))
    assert res_bad_close.exit_code != 0
    assert "must be recorded as passed" in res_bad_close.stderr

    # 5. 执行成功的测试存证 (run-check: passed)
    res_pass_check = run(
        "work", "run-check", work_id,
        "--progress", "业务代码实现完成并通过测试",
        "--project", str(project_root),
    )
    assert res_pass_check.exit_code == 0
    assert "PASSED" in res_pass_check.stdout

    # 校验最新投影
    status = service.status()[work_id]
    assert status.verification_status == VerificationStatus.passed
    assert any("[Machine Fact]" in ev for ev in status.evidence)

    # 6. 生成 PR 描述 (report pr-body)
    res_pr = run("report", "pr-body", "--work", work_id, "--project", str(project_root))
    assert res_pr.exit_code == 0, res_pr.output
    pr_body = res_pr.stdout
    assert "Pull Request / 变更审阅简报" in pr_body
    assert "实现核心算法与防御逻辑" in pr_body
    assert "[Machine Fact]" in pr_body
    assert "repofoundry work resume" in pr_body

    # 7. 测试文件删除防篡改门禁校验：
    # 模拟在 Git 工作树中删除测试文件并打卡
    test_file = project_root / "tests" / "test_dummy.py"
    test_file.parent.mkdir()
    test_file.write_text("# test", encoding="utf-8")
    subprocess.run(["git", "-C", str(project_root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(project_root), "commit", "-q", "-m", "add test"], check=True)

    # 删掉测试文件
    test_file.unlink()
    res_cheat_check = run(
        "work", "checkpoint", work_id,
        "--progress", "尝试删改测试规避失败",
        "--verification", "passed",
        "--scope", "test-removal",
        "--capture-git",
        "--project", str(project_root),
    )
    assert res_cheat_check.exit_code == 0

    # 尝试在删改测试后以普通理由关闭，应被 delivery gate 拦截！
    res_blocked_close = run(
        "work", "close", work_id,
        "--reason", "业务逻辑已通过（未说明测试删除）",
        "--project", str(project_root),
    )
    assert res_blocked_close.exit_code != 0
    assert "Test file(s) were deleted" in res_blocked_close.stderr

    # 若理由中明确声明并解释了测试修改原因，则允许关闭
    res_valid_close = run(
        "work", "close", work_id,
        "--reason", "重构旧版 test 废弃断言，全量验收标准已达成",
        "--project", str(project_root),
    )
    assert res_valid_close.exit_code == 0
    assert "Work closed and persisted" in res_valid_close.stdout


def test_agent_compact_context_and_ci_verify_closed(tmp_path):
    project_root = tmp_path / "ci_agent_proj"
    project_root.mkdir()
    (project_root / ".foundation").mkdir()
    (project_root / ".foundation" / "project.yaml").write_text("""protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
profiles: [delivery]
verification:
  kind: automated
  description: 自动化回归测试
  command: python3 -c "import sys; sys.exit(0)"
recording_policy: advisory
""", encoding="utf-8")

    # 初始化 Git 仓库
    subprocess.run(["git", "init", "-q", str(project_root)], check=True)
    (project_root / "README.md").write_text("# Test", encoding="utf-8")
    subprocess.run(["git", "-C", str(project_root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(project_root), "commit", "-q", "-m", "init"], check=True)

    # 1. 初始空项目校验
    res_empty_ctx = run("context", "--for-agent", "--project", str(project_root))
    assert "No unfinished work items found" in res_empty_ctx.stdout

    res_empty_ci = run("work", "verify-closed", "--project", str(project_root))
    assert res_empty_ci.exit_code == 0
    assert "No tracked work items found" in res_empty_ci.stdout

    # 2. 开工并设置 Criteria
    res_open = run("work", "open", "设计分布式重试器", "--project", str(project_root))
    work_id = res_open.stdout.strip().split()[-1]
    run("work", "criteria", work_id, "--text", "指数退避算法且单测全过", "--reason", "初始规格", "--project", str(project_root))

    # 3. 验证未关闭时 CI 门禁失败
    res_ci_fail = run("work", "verify-closed", work_id, "--project", str(project_root))
    assert res_ci_fail.exit_code != 0
    assert "CI Gate FAILED" in res_ci_fail.stderr

    # 全仓检查同样失败
    res_ci_all_fail = run("work", "verify-closed", "--project", str(project_root))
    assert res_ci_all_fail.exit_code != 0
    assert "1 work item(s) are not closed" in res_ci_all_fail.stderr

    # 4. 执行 run-check 记录客观事实与未决事项
    res_run = run("work", "run-check", work_id, "--project", str(project_root), "--progress", "单测通过")
    assert res_run.exit_code == 0

    # 5. 校验 context --for-agent 和 resume --for-agent 输出高信噪比紧凑卡片
    res_agent_ctx = run("context", "--for-agent", "--project", str(project_root))
    assert "=== REPOFOUNDRY AGENT CONTEXT ===" in res_agent_ctx.stdout
    assert "Work ID: " + work_id in res_agent_ctx.stdout
    assert "L1 Acceptance Criteria: 指数退避算法且单测全过" in res_agent_ctx.stdout
    assert "Latest Fact: [Machine Fact]" in res_agent_ctx.stdout
    assert "Directives for Agent:" in res_agent_ctx.stdout

    res_agent_resume = run("work", "resume", work_id, "--for-agent", "--project", str(project_root))
    assert "=== REPOFOUNDRY AGENT CONTEXT ===" in res_agent_resume.stdout
    assert "Work ID: " + work_id in res_agent_resume.stdout

    # 6. 关闭工作项
    res_close = run("work", "close", work_id, "--reason", "全部测试通过且算法经验证", "--project", str(project_root))
    assert res_close.exit_code == 0

    # 7. 再次执行 CI 门禁检查（单个和全仓均通过）
    res_ci_pass = run("work", "verify-closed", work_id, "--require-fact", "--project", str(project_root))
    assert res_ci_pass.exit_code == 0
    assert "CI Gate PASSED" in res_ci_pass.stdout

    res_ci_all_pass = run("work", "verify-closed", "--project", str(project_root))
    assert res_ci_all_pass.exit_code == 0
    assert "1 work item(s) properly verified and closed" in res_ci_all_pass.stdout

