import json
from pathlib import Path
import sys

import pytest

from conftest import REPO
sys.path.insert(0, str(REPO / "tools"))
from modding_harness import approval, contracts
from skyguard import portable, save_store
from skyguard.adapters import opencode


@pytest.fixture
def install(tmp_path):
    root = tmp_path / "toolkit"
    root.mkdir()
    saves = tmp_path / "config/Saves"
    saves.mkdir(parents=True)
    (root / "skyrim-paths.env").write_text("SKYRIM_CONFIG_DIR='" + saves.parent.as_posix() + "'\n")
    files = []
    for index in range(3):
        pair = tuple(saves / (str(index) + extension) for extension in (".ess", ".skse"))
        for member in pair:
            member.write_bytes(member.name.encode())
        files.append(pair)
    return root, files


def action(root, files, host="future-agent"):
    return contracts.Action(host, "edit", "files", cwd=str(root), session_id="s", tool_call_id="c",
                            paths=tuple(str(path) for path in files), operations=("write",) * len(files))


@pytest.mark.parametrize("in_place", [False, True])
def test_neutral_restore_carries_one_deadline_through_every_copy(install, tmp_path, monkeypatch, in_place):
    from modding_harness import durable
    root, files = install
    transaction = save_store.store(root).backup([files[0]])["id"]
    for member in files[0]:
        member.write_bytes(b"current")
    real, seen = durable.copy_verified, []
    def observe(source, target, deadline=None):
        seen.append(deadline)
        return real(source, target, deadline)
    monkeypatch.setattr(durable, "copy_verified", observe)
    result = save_store.restore_result(root, transaction, to=None if in_place else tmp_path / "out", in_place=in_place)
    assert len(result["published"]) == 2
    assert seen and all(deadline is not None for deadline in seen)
    assert len(set(seen)) == 1, "pre-preservation and restore must share one total budget"


def test_unknown_records_each_gap_and_file_plugin_rule_still_denies(install):
    root, files = install
    request = contracts.Action("future-agent", "future-MCP-code-mode", "unknown", session_id="s")
    outcome, count = portable.check(request, root)
    assert (outcome.result.decision, outcome.result.evaluation, count) == ("allow", "unguarded", 1)
    assert "WARN AND ALLOW" in outcome.result.warnings[0]
    _, count = portable.check(request, root)
    assert count == 2
    outcome, _ = portable.check(action(root, [root / "plugin.esp"]), root)
    assert outcome.result.decision == "deny" and not outcome.transactions


def test_opencode_uses_its_native_grammar_and_refuses_bad_known_payload(install):
    root, files = install
    data = {"v": 1, "tool": "edit", "args": {"filePath": str(files[0][0])}, "directory": str(root)}
    result = opencode.handle(json.dumps(data), root)
    assert result["decision"] == "allow" and not result.get("context")     # 4.1: a save edit takes no hook backup
    data["args"] = {}
    result = opencode.handle(json.dumps(data), root)
    assert result["decision"] == "deny" and result["inert"]
    data.update(tool="apply_patch", args={"patchText": "*** Begin Patch\n*** Add File: harmless.txt\n+x\n  *** Delete File: plugin.esp\n*** End Patch"})
    result = opencode.handle(json.dumps(data), root)
    assert result["decision"] != "deny", result  # OpenCode skips that indented header.


def test_recovery_selecting_cosave_restores_pair_and_rejects_unexpected_counterpart(install, tmp_path):
    root, files = install
    target = save_store.store(root)
    record = target.backup(files)
    out = tmp_path / "recovered"
    result = save_store.restore_result(root, record["id"], wanted=[str(files[0][1])], to=out)
    assert {Path(path).suffix for path in result["published"]} == {".ess", ".skse"}
    assert len(result["published"]) == 2
    files[0][1].unlink()
    record = target.backup([files[0]])
    files[0][1].write_bytes(b"unexpected counterpart")
    with pytest.raises(OSError, match="counterpart|unexpected"):
        save_store.restore_result(root, record["id"], in_place=True)
    assert files[0][1].read_bytes() == b"unexpected counterpart"



@pytest.mark.parametrize(("prefix", "verb"), [
    ("upgrade", "preview"), ("upgrade", "stage"), ("upgrade", "apply"), ("upgrade", "rollback"),
    ("update", "check"), ("update", "fetch"), ("update", "stage"), ("update", "apply"), ("update", "clear-failed"),
])
def test_agent_harness_rejects_retired_toolkit_install_commands(prefix, verb):
    import subprocess
    command = f"{prefix}-{verb}"
    result = subprocess.run([sys.executable, "-B", str(REPO / "tools/agent-harness.py"), command],
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 2
    assert "invalid choice" in result.stderr and command in result.stderr
