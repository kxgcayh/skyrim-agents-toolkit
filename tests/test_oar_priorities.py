"""oar-priorities: ties per skeleton, MO2 winners, user.json over config.json, common animations first."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from conftest import REPO

TOOL = REPO / "tools" / "oar-priorities.py"
CHARACTER = "meshes/actors/character/animations/OpenAnimationReplacer"


@pytest.fixture
def mo2(tmp_path):
    (tmp_path / "mods").mkdir()
    (tmp_path / "overwrite").mkdir()
    (tmp_path / "modlist.txt").write_bytes(b"# written by MO2\r\n+High\r\n-Off\r\n+Group_separator\r\n+Low\r\n")
    return tmp_path


def submod(mo2, mod, name, priority, *animations, root=CHARACTER, file="config.json", **extra):
    base = mo2 / "overwrite" if mod == "overwrite" else mo2 / "mods" / mod
    folder = base / root / "Pack" / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / file).write_text(json.dumps({"name": name, "priority": priority, **extra}), encoding="utf-8")
    for animation in animations:
        (folder / animation).parent.mkdir(parents=True, exist_ok=True)
        (folder / animation).write_bytes(b"")
    return folder


def run(mo2, *args):
    return subprocess.run(
        [sys.executable, str(TOOL), *args, "--mods", str(mo2 / "mods"), "--profile", str(mo2),
         "--overwrite", str(mo2 / "overwrite")], capture_output=True, text=True, encoding="utf-8")


def ties(mo2):
    result = run(mo2, "--json")
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    return data, [(t["priority"], sorted(s["name"] for s in t["submods"]), t["shared"]) for t in data["ties"]]


def test_a_tie_with_a_common_animation_comes_before_one_without(mo2):
    submod(mo2, "Low", "Walk", 9, "walk.hkx")
    submod(mo2, "High", "Swim", 9, "swim.hkx")
    submod(mo2, "Low", "Dodge", 5, "Dodge.hkx", "roll.hkx")
    submod(mo2, "High", "Fire dodge", 5, "dodge.hkx")
    submod(mo2, "High", "Alone", 7, "dodge.hkx")
    data, found = ties(mo2)
    assert data["submods"] == 5
    assert found == [(5, ["Dodge", "Fire dodge"], ["dodge.hkx"]), (9, ["Swim", "Walk"], [])]


def test_text_output_counts_what_it_leaves_out(mo2):
    submod(mo2, "Low", "Walk", 9, "walk.hkx")
    submod(mo2, "High", "Swim", 9, "swim.hkx")
    short, full = run(mo2).stdout, run(mo2, "--all").stdout
    assert "1 shared priorities, 0 replacing a common animation" in short
    assert "not shown: 1" in short and "Low :: Walk" not in short
    assert "Low :: Walk" in full and "not shown" not in full


def test_the_same_priority_on_two_skeletons_is_not_a_tie(mo2):
    submod(mo2, "Low", "Man", 5, "walk.hkx")
    submod(mo2, "High", "Wolf", 5, "walk.hkx", root="meshes/actors/canine/animations/OpenAnimationReplacer")
    assert ties(mo2)[1] == []


def test_a_mod_that_leaves_out_the_animations_folder_is_on_the_same_skeleton(mo2):
    submod(mo2, "Low", "A", 5, "jump.hkx")
    submod(mo2, "High", "B", 5, "jump.hkx", root="meshes/actors/character/OpenAnimationReplacer")
    assert ties(mo2)[1] == [(5, ["A", "B"], ["jump.hkx"])]


def test_user_json_replaces_config_json(mo2):
    submod(mo2, "Low", "A", 5, "a.hkx")
    submod(mo2, "Low", "B", 5, "a.hkx", disabled=True)
    submod(mo2, "Low", "B", 6, file="user.json")
    data, found = ties(mo2)
    assert (data["submods"], found) == (2, [])


def test_the_higher_mod_and_then_overwrite_win_the_settings_file(mo2):
    submod(mo2, "Low", "A", 5, "a.hkx")
    submod(mo2, "Low", "B", 5, "a.hkx")
    submod(mo2, "High", "B", 6)
    assert ties(mo2)[1] == []
    submod(mo2, "overwrite", "B", 5)
    data, found = ties(mo2)
    assert found == [(5, ["A", "B"], ["a.hkx"])]
    assert {s["mod"] for s in data["ties"][0]["submods"]} == {"Low", "<overwrite>"}


def test_animations_another_mod_adds_to_a_submod_count(mo2):
    submod(mo2, "Low", "A", 5, "a.hkx")
    submod(mo2, "Low", "B", 5)
    extra = mo2 / "mods/High" / CHARACTER / "pack" / "b"
    extra.mkdir(parents=True)
    (extra / "A.HKX").write_bytes(b"")
    assert ties(mo2)[1] == [(5, ["A", "B"], ["a.hkx"])]


def test_a_variants_folder_stands_for_the_animation_it_varies(mo2):
    submod(mo2, "Low", "A", 5, "male/idle.hkx")
    submod(mo2, "Low", "B", 5, "male/_variants_idle/1.hkx")
    assert ties(mo2)[1] == [(5, ["A", "B"], ["male/idle.hkx"])]


def test_an_animations_override_reads_the_named_sibling_folder(mo2):
    submod(mo2, "Low", "Source", 4, "idle.hkx")
    submod(mo2, "Low", "A", 5, "idle.hkx")
    submod(mo2, "Low", "B", 5, "unused.hkx", overrideAnimationsFolder="Source")
    assert ties(mo2)[1] == [(5, ["A", "B"], ["idle.hkx"])]


def test_a_dar_folder_ties_with_an_oar_submod(mo2):
    dar = mo2 / "mods/High/meshes/actors/character/animations/DynamicAnimationReplacer/_CustomConditions"
    for name in ("5", "55 - notes"):
        (dar / name).mkdir(parents=True)
        (dar / name / "_conditions.txt").write_text("")
    (dar / "5/a.hkx").write_bytes(b"")
    submod(mo2, "Low", "A", 5, "a.hkx")
    data, found = ties(mo2)
    assert (data["submods"], found) == (2, [(5, ["5", "A"], ["a.hkx"])])


def test_disabled_hidden_and_switched_off_submods_are_left_out(mo2):
    submod(mo2, "Low", "A", 5, "a.hkx")
    submod(mo2, "Low", "B", 5, "a.hkx", disabled=True)
    submod(mo2, "Off", "C", 5, "a.hkx")
    submod(mo2, "Low", "D", 5, "a.hkx", file="config.json.mohidden")
    submod(mo2, "Low", "E.mohidden", 5, "a.hkx")
    data, found = ties(mo2)
    assert (data["submods"], found) == (1, [])


def test_a_broken_settings_file_is_reported_not_skipped(mo2):
    submod(mo2, "Low", "A", 5, "a.hkx")
    (submod(mo2, "Low", "B", 5) / "config.json").write_text("{", encoding="utf-8")
    submod(mo2, "Low", "C", "5")
    result = run(mo2)
    assert result.returncode == 0
    assert "not usable: 2" in result.stdout
    assert "pack/b/config.json" in result.stdout and "pack/c/config.json: no whole-number priority" in result.stdout


@pytest.mark.parametrize("missing", ["mods", "modlist.txt"])
def test_a_missing_folder_is_bad_usage_not_a_clean_result(mo2, missing):
    (mo2 / missing).rename(mo2 / "gone")
    result = run(mo2)
    assert (result.returncode, result.stdout) == (2, "")
    assert "ERROR" in result.stderr
