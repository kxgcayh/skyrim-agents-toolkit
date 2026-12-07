"""Manifest byte and tracked-inventory contracts without relying on the mutation copy's .git.

The existing real-checkout drift/inventory tests remain unchanged. These anchors
also run in gitless mutation copies: verification reads the actual guard bytes,
and inventory selection uses a separate, genuinely tracked, operation-owned tree.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys

import pytest

from conftest import REPO

sys.path.insert(0, str(REPO / "tools"))


def _generator():
    spec = importlib.util.spec_from_file_location(
        "manifest_component_generator", REPO / "scripts/gen-guard-hashes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_manifest_matches_actual_guard_bytes():
    assert _generator().verify(REPO) == []


def test_guard_inventory_excludes_setup_writes_from_owned_tracked_tree(tmp_path, monkeypatch):
    # No inherited Git directory/index/config may redirect a fixture command to
    # the actual checkout. This fixture has an index, no commits or release tags.
    external_index = tmp_path / "external-index"
    sentinel = b"not a fixture index; preserve these bytes\n"
    external_index.write_bytes(sentinel)
    monkeypatch.setenv("GIT_INDEX_FILE", str(external_index))
    for key in list(os.environ):
        if key.upper().startswith("GIT_"):
            monkeypatch.delenv(key)
    empty_config = tmp_path / "git-global-empty"
    empty_config.write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    template = tmp_path / "empty-template"
    template.mkdir()
    root = tmp_path / "tracked-tree"
    root.mkdir()
    guards = ["tools/skyguard/engine.py", ".claude/hooks/protect-bash.sh",
              ".claude/settings.json", ".codex/hooks/skyguard-entry.ps1", ".agents/hooks.json.template"]
    removed = "tools/skyguard/removed.py"
    excluded = [".codex/hooks.json", ".agents/hooks.json", "notes.txt", ".claude/skills/example/SKILL.md"]
    for name in [*guards, *excluded, removed]:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"owned inventory fixture\n")
    for args in (["init", "--quiet", "--template", str(template)],
                 ["add", "--intent-to-add", "--force", "--", *guards, *excluded, removed]):
        subprocess.run(["git", "-C", str(root), *args], check=True,
                       capture_output=True, timeout=10)
    (root / removed).unlink()
    assert _generator().guard_files(root) == sorted(guards)
    assert external_index.read_bytes() == sentinel


def test_setup_encoding_preserves_utf8_bytes_and_is_idempotent(tmp_path):
    from skyguard import guard_hash

    path = tmp_path / ".codex/hooks/skyguard-entry.ps1"
    path.parent.mkdir(parents=True)
    raw = "$PY = 'C:/Python 火/python.exe'\r\n".encode("utf-8")
    path.write_bytes(raw)
    assert guard_hash.encode_powershell(path)
    assert path.read_bytes() == guard_hash.BOM + raw
    assert not guard_hash.encode_powershell(path)
    assert not list(path.parent.glob(".encoding-*"))


@pytest.mark.parametrize("defect", ["readonly", "invalid_utf8", "foreign_filename"])
def test_setup_encoding_refuses_without_changing_protected_or_invalid_input(tmp_path, defect):
    from skyguard import guard_hash

    path = tmp_path / ".codex/hooks" / ("foreign.ps1" if defect == "foreign_filename" else "skyguard-entry.ps1")
    path.parent.mkdir(parents=True)
    raw = b"\x81\xff" if defect == "invalid_utf8" else "$PY = 'C:/火/python.exe'\r\n".encode("utf-8")
    path.write_bytes(raw)
    if defect == "readonly":
        path.chmod(0o444)
    mode = path.stat().st_mode
    try:
        with pytest.raises((ValueError, UnicodeDecodeError)):
            guard_hash.encode_powershell(path)
        assert path.read_bytes() == raw and path.stat().st_mode == mode
        assert not list(path.parent.glob(".encoding-*"))
    finally:
        path.chmod(0o644)


def test_setup_encoding_refuses_a_redirected_hook_directory(tmp_path):
    from skyguard import guard_hash

    other = tmp_path / "unrelated"
    other.mkdir()
    hook = other / "skyguard-entry.ps1"
    original = "$PY = 'C:/火/python.exe'\r\n".encode("utf-8")
    hook.write_bytes(original)
    configured = tmp_path / "toolkit" / ".codex" / "hooks"
    configured.parent.mkdir(parents=True)
    try:
        configured.symlink_to(other, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"directory symlinks unavailable: {exc}")
    with pytest.raises(ValueError, match="symbolic link or redirected reparse point"):
        guard_hash.encode_powershell(configured / hook.name)
    assert hook.read_bytes() == original
