import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from modding_harness.housekeep_budget import worker_slot  # noqa: E402


def test_a_command_you_asked_for_waits_for_the_background_run_and_the_sweep_skips(tmp_path):
    """User, 2026-11-29: only background, non-owner-directed work follows the limits. A command the user asked for is
    never refused because the background sweep holds the worker lock: it waits, says so, then runs. The session sweep
    still skips quietly while another worker runs."""
    import time
    config = tmp_path / "housekeep.json"
    config.write_text(json.dumps({"root": str(tmp_path)}), encoding="utf-8")
    plan = tmp_path / "plan.json"
    plan.write_text("previous plan", encoding="utf-8")
    note = tmp_path / "note.txt"
    cmd = [sys.executable, "-B", str(ROOT / "tools/housekeep.py"), "--config", str(config)]
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    with worker_slot(tmp_path) as acquired:
        assert acquired
        session = subprocess.run(cmd + ["session", str(note)], **flags, capture_output=True, timeout=15)
        assert session.returncode == 0
        waiting = subprocess.Popen(cmd + ["plan", "-o", str(plan)], **flags,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(3)
        assert waiting.poll() is None                     # still waiting for the background run, not refused
    out, err = waiting.communicate(timeout=120)
    assert waiting.returncode == 0, err
    assert b"waiting for it to finish" in err
    assert plan.read_text(encoding="utf-8") != "previous plan"
    assert not note.exists()


def test_a_command_you_asked_for_runs_outside_the_background_caps(tmp_path, monkeypatch):
    import housekeep
    from modding_harness import housekeep_budget

    def capped(*_a, **_k):
        raise AssertionError("a command the user asked for ran under the background budget")
    monkeypatch.setattr(housekeep_budget, "windows_budget", capped)
    monkeypatch.setattr(housekeep_budget, "posix_budget", capped)
    config = tmp_path / "housekeep.json"
    config.write_text(json.dumps({"root": str(tmp_path)}), encoding="utf-8")
    assert housekeep.main(["--config", str(config), "plan", "-o", str(tmp_path / "plan.json")], cli=True) == 0


def test_the_session_sweep_runs_under_its_budget_on_darwin(tmp_path):
    """Fork: macOS refuses to lower RLIMIT_AS, so the core's posix_budget() raised and the background session sweep
    returned 1 before doing any work. housekeep.py swaps in a Darwin budget (lowest priority, disk pacing, no
    address-space cap) in a fresh process, as the session hook runs it."""
    import pytest
    if sys.platform != "darwin":
        pytest.skip("Darwin-only resource limit behaviour")
    probe = ("import sys; sys.path.insert(0, {tools!r}); from pathlib import Path; import housekeep; "
             "from modding_harness import housekeep_budget as hb; housekeep._darwin_budget(hb); "
             "print(hb.run(Path({root!r}), lambda: 42, busy_code=0))").format(tools=str(ROOT / "tools"),
                                                                              root=str(tmp_path))
    r = subprocess.run([sys.executable, "-B", "-c", probe], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "42", r.stdout + r.stderr
    assert "resource budget" not in r.stderr
