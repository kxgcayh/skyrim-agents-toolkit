"""Tests for tools/mco2bfco.py."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import mco2bfco  # noqa: E402


def test_rename_mco_filename():
    assert mco2bfco.rename_mco_filename("MCO_Attack1.hkx") == "BFCO_Attack1.hkx"
    assert mco2bfco.rename_mco_filename("mco_powerattack2.HKX") == "BFCO_PowerAttack2.HKX"
    assert mco2bfco.rename_mco_filename("MCO_WeaponArt1.hkx") == "BFCO_PowerAttackComb1.hkx"
    assert mco2bfco.rename_mco_filename("MCO_SprintAttack.hkx") == "BFCO_SprintAttack.hkx"
    assert mco2bfco.rename_mco_filename("MCO_SprintPowerAttack1.hkx") == "BFCO_SprintAttackPower1.hkx"
    assert mco2bfco.rename_mco_filename("MCO_powerattackloop.hkx") == "BFCO_PowerAttackLoop.hkx"
    assert mco2bfco.rename_mco_filename("MCO_powerattackoutro1.hkx") == "BFCO_PowerAttackOutro1.hkx"
    assert mco2bfco.rename_mco_filename("idle.hkx") == "idle.hkx"


def test_rewrite_annotations_xml():
    xml = (
        '<hkparam name="annotations" numelements="4">'
        '<hkobject><hkparam name="text">PIE.@SGVI|MCO_nextattack|1</hkparam></hkobject>'
        '<hkobject><hkparam name="text">MCO_WinOpen</hkparam></hkobject>'
        '<hkobject><hkparam name="text">MCO_PowerWinClose</hkparam></hkobject>'
        '<hkobject><hkparam name="text">PIE.@SGVF|MCO_AttackSpeed|1.2</hkparam></hkobject>'
        "</hkparam>"
    )
    out, count = mco2bfco.rewrite_annotations_xml(xml)
    assert count == 4
    assert "BFCO_NextIsAttack1" in out
    assert "BFCO_NextWinStart" in out
    assert "BFCO_DIY_EndLoop" in out
    assert "PIE.@SGVF|BFCO_AttackSpeed|1.2" in out


@pytest.fixture
def hkxc(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A stand-in hkxc: the test files are already XML, so converting is copying -i to -o."""
    binary = tmp_path / "bin" / "hkxc"
    binary.parent.mkdir()
    binary.write_text("", encoding="utf-8")
    binary.chmod(0o755)

    def fake_run(argv, **_kwargs):
        assert argv[0] == str(binary)
        shutil.copyfile(argv[argv.index("-i") + 1], argv[argv.index("-o") + 1])
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(mco2bfco.subprocess, "run", fake_run)
    return binary


@pytest.fixture
def pack(tmp_path: Path) -> Path:
    """A one-animation MCO pack next to a file that does not belong to it."""
    src = tmp_path / "work" / "pack"
    (src / "animations").mkdir(parents=True)
    (src / "animations" / "MCO_Attack1.hkx").write_text("mco", encoding="utf-8")
    (tmp_path / "work" / "unrelated.txt").write_text("keep", encoding="utf-8")
    return src


def tree(root: Path) -> dict[str, str | None]:
    """Every path under root with its text, so a test can assert that nothing changed."""
    return {
        p.relative_to(root).as_posix(): p.read_text(encoding="utf-8") if p.is_file() else None
        for p in root.rglob("*")
    }


def convert(src: Path, hkxc: Path, *extra: str) -> int:
    return mco2bfco.main([str(src), "--hkxc", str(hkxc), *extra])


def test_out_writes_a_converted_copy(tmp_path: Path, hkxc: Path):
    src = tmp_path / "src_mod"
    anim_dir = src / "meshes" / "actors" / "character" / "animations" / "OAR" / "Pack"
    anim_dir.mkdir(parents=True)
    hkx = anim_dir / "MCO_Attack1.hkx"
    hkx.write_text('<hkparam name="text">MCO_WinOpen</hkparam>', encoding="utf-8")
    beh_dir = src / "meshes" / "actors" / "troll" / "behaviors"
    beh_dir.mkdir(parents=True)
    (beh_dir / "MCO_PowerAttack_Main.hkx").write_text("behavior", encoding="utf-8")
    before = tree(src)

    out_dir = tmp_path / "out_mod"
    assert convert(src, hkxc, "--out", str(out_dir), "--json") == 0

    converted = out_dir / "meshes" / "actors" / "character" / "animations" / "OAR" / "Pack" / "BFCO_Attack1.hkx"
    assert converted.read_text(encoding="utf-8") == '<hkparam name="text">BFCO_NextWinStart</hkparam>'
    assert not converted.with_name("MCO_Attack1.hkx").exists()
    # Creature behavior graph outside animations/ must remain untouched
    assert (out_dir / "meshes" / "actors" / "troll" / "behaviors" / "MCO_PowerAttack_Main.hkx").is_file()
    assert tree(src) == before


@pytest.mark.parametrize("out", ["pack", ".", "other"], ids=["source", "parent-of-source", "existing-folder"])
def test_out_refuses_a_folder_that_exists(pack: Path, hkxc: Path, capsys, out: str):
    work = pack.parent
    (work / "other").mkdir()
    (work / "other" / "mine.txt").write_text("keep", encoding="utf-8")
    before = tree(work)
    assert convert(pack, hkxc, "--out", str(work / out)) == 2
    assert "already exists" in capsys.readouterr().err
    assert tree(work) == before


def test_out_refuses_a_folder_inside_the_source(pack: Path, hkxc: Path, capsys):
    before = tree(pack)
    assert convert(pack, hkxc, "--out", str(pack / "new" / "out")) == 2
    assert "inside the source" in capsys.readouterr().err
    assert tree(pack) == before


def test_out_sees_through_a_symlink_into_the_source(pack: Path, hkxc: Path, capsys):
    alias = pack.parent / "alias"
    try:
        os.symlink(pack, alias, target_is_directory=True)
    except OSError:
        pytest.skip("this account cannot create symlinks")
    assert convert(pack, hkxc, "--out", str(alias / "out")) == 2
    assert "inside the source" in capsys.readouterr().err
    assert not (pack / "out").exists()


def test_out_accepts_a_sibling_whose_name_starts_like_the_source(pack: Path, hkxc: Path):
    out = pack.with_name("pack-bfco")
    assert convert(pack, hkxc, "--out", str(out)) == 0
    assert tree(out) == {"animations": None, "animations/BFCO_Attack1.hkx": "mco"}


@pytest.mark.parametrize("mode", ["dry-run", "out", "in-place"])
@pytest.mark.parametrize("existing", ["BFCO_Attack1.hkx", "bfco_attack1.HKX"])
def test_a_rename_onto_an_existing_file_is_refused(pack: Path, hkxc: Path, capsys, mode: str, existing: str):
    (pack / "animations" / existing).write_text("original bfco", encoding="utf-8")
    before = tree(pack.parent)
    extra = {"dry-run": [], "out": ["--out", str(pack.parent / "out")], "in-place": ["--in-place", "--apply"]}[mode]
    assert convert(pack, hkxc, *extra) == 2
    assert "MCO_Attack1.hkx -> BFCO_Attack1.hkx" in capsys.readouterr().err
    assert tree(pack.parent) == before


def test_the_same_name_in_another_folder_is_not_a_collision(pack: Path, hkxc: Path):
    (pack / "animations" / "sword").mkdir()
    (pack / "animations" / "sword" / "BFCO_Attack1.hkx").write_text("other", encoding="utf-8")
    assert convert(pack, hkxc, "--in-place", "--apply") == 0
    assert tree(pack) == {
        "animations": None,
        "animations/BFCO_Attack1.hkx": "mco",
        "animations/sword": None,
        "animations/sword/BFCO_Attack1.hkx": "other",
    }


def test_hkxc_is_looked_up_only_where_the_user_pointed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, hkxc: Path):
    monkeypatch.delenv("HKXC_BIN", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert mco2bfco.find_hkxc() is None
    monkeypatch.setenv("HKXC_BIN", str(hkxc))
    assert mco2bfco.find_hkxc() == hkxc
