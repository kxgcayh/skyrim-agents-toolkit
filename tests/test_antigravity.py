"""Google Antigravity support: what its docs say it reads, kept true by tests (docs/antigravity.md)."""
import json
import shlex
import subprocess

from conftest import REPO, run_setup

CUT = 24000      # antigravity.google/docs/rules: each instruction file is truncated at 24,000 bytes
CUT_HEADING = b"## Confidence Levels (Mandatory)"
# setup.sh fills {{GAME_ROOT}}, {{CONFIG_DIR}}, {{LOADORDER_DIR}} and {{MOD_MANAGER_PATHS}} near the top, so a real
# install's file is longer than this template: keep the named cut this far inside the limit.
MARGIN = 1024
MUST_ARRIVE = [b"## Safety Rules", b"### DENIED", b"### ASKS THE USER",
               b"### Saves, the file lock",   # fork: one section for saves, the lock and the guards' state
               b"### General rules", b"### Iteration snapshots", b"Use DevBench for live game work"]


def test_everything_that_protects_the_install_is_inside_antigravitys_cut():
    agents = (REPO / "AGENTS.md").read_bytes()
    cut_at = agents.find(CUT_HEADING)
    assert 0 < cut_at < CUT - MARGIN, "the section .agents/rules/antigravity.md names as the cut is too close to 24,000 bytes"
    for heading in MUST_ARRIVE:
        at = agents.find(heading)
        assert 0 < at < cut_at, heading
    rules = (REPO / ".agents/rules/antigravity.md").read_text(encoding="utf-8")
    assert rules.startswith("---\ntrigger: always_on\n---\n")        # without a valid trigger it is discarded
    assert CUT_HEADING.decode()[len("## "):] in rules.replace("\n  ", " ")


def test_setup_preserves_custom_hooks_and_uses_the_fork_registration(game_dir):
    hooks = game_dir / ".agents/hooks.json"
    hooks.write_text(json.dumps({"mine": {"Stop": []}, "skyrim-toolkit-guard": {"PreToolUse": []}}), encoding="utf-8")
    result = run_setup(game_dir, args=("--agent", "generic", "--no-workspace"))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Rendered .agents/hooks.json" in result.stdout
    rendered = json.loads(hooks.read_text(encoding="utf-8"))
    assert rendered["mine"] == {"Stop": []}
    assert "skyrim-toolkit-guard" not in rendered
    assert "manage_task" in rendered["skyguard-shell"]["PreToolUse"][0]["matcher"].split("|")
    file_group = rendered["skyguard-files"]["PreToolUse"][0]
    assert {"write_to_file", "replace_file_content", "multi_replace_file_content"} <= set(file_group["matcher"].split("|"))
    command = file_group["hooks"][0]["command"]
    assert command.startswith('"') and "/.agents/hooks/agy-guard.py" in command
    assert file_group["hooks"][0]["timeout"] > 55
    probe = {"toolCall": {"name": "write_to_file", "args": {"TargetFile": "notes.txt", "Overwrite": False}},
             "cwd": str(game_dir)}
    receipt = subprocess.run(shlex.split(command), input=json.dumps(probe), capture_output=True,
                             cwd=game_dir, text=True, check=True, timeout=15)
    assert json.loads(receipt.stdout)["decision"] == "allow"
    before = hooks.read_bytes()
    again = run_setup(game_dir, args=("--agent", "generic", "--no-workspace"))
    assert again.returncode == 0 and hooks.read_bytes() == before


def test_setup_preserves_an_unreadable_antigravity_configuration(game_dir):
    hooks = game_dir / ".agents/hooks.json"
    hooks.write_bytes(b"{not json")
    result = run_setup(game_dir, args=("--agent", "generic", "--no-workspace"))
    assert result.returncode == 0, result.stdout + result.stderr
    assert ".agents/hooks.json NOT rendered" in result.stdout
    assert "Antigravity hooks could not be rendered" in result.stderr
    assert hooks.read_bytes() == b"{not json"
