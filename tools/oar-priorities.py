#!/usr/bin/env python3
"""oar-priorities -- Open Animation Replacer / DAR submods that share a priority. Read-only.

OAR warns about shared priorities in its in-game menu only, not in OpenAnimationReplacer.log. A tie
matters when both submods replace the same animation and both can apply at once: which one plays is
then not decided by the priority. Those ties are listed first.

Usage:
    python tools/oar-priorities.py [--json] [--all] [--mods DIR] [--profile DIR] [--overwrite DIR]

--all   also list ties that replace no common animation (counted either way).
--json  every tie, as JSON.
Folders come from $SKYRIM_MO2_MODS, $SKYRIM_LOADORDER_DIR and $SKYRIM_MO2_OVERWRITE, then skyrim-paths.env.

What is read: loose files of the enabled mods, highest MO2 priority wins, overwrite above all, `.mohidden`
skipped. A submod's user.json replaces its config.json, as in OAR. Priorities are compared within one
skeleton folder (the path before /animations/, or before the OAR folder when a mod leaves that out). Not read: archives, conditions (two tied submods may
never apply together) and the per-animation switches in replacementAnimDatas.
Exit: 0 printed, ties or not. 2 bad usage, or no MO2 mods folder / modlist.txt.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyguard import paths as sg_paths  # noqa: E402

TOOLKIT = Path(__file__).resolve().parent.parent
OAR = "/openanimationreplacer/"
DAR = "/dynamicanimationreplacer/_customconditions/"
VARIANTS = "_variants_"


def configured(key: str) -> str | None:
    if os.environ.get(key):
        return os.environ[key]
    return sg_paths.read_install(str(TOOLKIT), os.environ).first(key)


def enabled_mods(profile: Path) -> list[str]:
    """Enabled mods, lowest priority first (modlist.txt lists the highest first)."""
    with open(profile / "modlist.txt", encoding="utf-8-sig", errors="replace") as f:
        names = [line.strip()[1:] for line in f if line.startswith("+")]
    return [n for n in reversed(names) if not n.endswith("_separator")]


def submod_of(rel: str) -> tuple[str, str] | None:
    """(submod folder, path inside it) for a lower-case path below the mod root, or None."""
    for marker, depth in ((OAR, 2), (DAR, 1)):
        head, found, tail = rel.partition(marker)
        parts = tail.split("/")
        if found and len(parts) > depth:
            return head + marker + "/".join(parts[:depth]), "/".join(parts[depth:])
    return None


def animation_of(inner: str) -> str | None:
    """The animation a file inside a submod replaces; a _variants_X folder stands for X.hkx."""
    if not inner.endswith(".hkx"):
        return None
    folder, _, _ = inner.rpartition("/")
    parent, _, last = folder.rpartition("/")
    if last.startswith(VARIANTS):
        return (parent + "/" if parent else "") + last[len(VARIANTS):] + ".hkx"
    return inner


def collect(sources: list[tuple[str, str]]) -> tuple[dict, dict]:
    """Winning settings files {submod: {file: (mod, path)}} and animations {submod: {name}}."""
    settings: dict = defaultdict(dict)
    animations: dict = defaultdict(set)
    for mod, root in sources:
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.lower().endswith(".mohidden")]
            if folder == root:
                dirs[:] = [d for d in dirs if d.lower() == "meshes"]
                continue
            base = os.path.relpath(folder, root).replace(os.sep, "/").lower()
            if "animationreplacer" not in base:
                continue
            for name in files:
                hit = submod_of(f"{base}/{name.lower()}")
                if not hit:
                    continue
                submod, inner = hit
                if inner in ("config.json", "user.json", "_conditions.txt"):
                    settings[submod][inner] = (mod, os.path.join(folder, name))
                elif animation := animation_of(inner):
                    animations[submod].add(animation)
    return settings, animations


def read_submods(settings: dict) -> tuple[list[dict], list[str]]:
    """Active submods, and one message per settings file that could not be used."""
    submods, problems = [], []
    for folder, files in sorted(settings.items()):
        label = folder.rsplit("/", 1)[1]
        is_dar = DAR in folder
        skeleton = folder.partition(DAR if is_dar else OAR)[0].removesuffix("/animations")
        if is_dar:
            if "_conditions.txt" in files and re.fullmatch(r"-?\d+", label):
                submods.append({"kind": "DAR", "mod": files["_conditions.txt"][0], "name": label, "folder": folder,
                                "skeleton": skeleton, "priority": int(label), "animations_from": folder})
            continue
        loaded = {}
        for name in ("config.json", "user.json"):
            if name not in files:
                continue
            mod, path = files[name]
            try:
                data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
                if not isinstance(data, dict):
                    raise ValueError("not a JSON object")
                loaded[name] = data
            except (OSError, ValueError) as e:
                problems.append(f"{mod}: {folder}/{name}: {e}")
        active = "user.json" if "user.json" in files else "config.json"
        if active not in loaded:
            continue
        data = loaded[active]
        if data.get("disabled"):
            continue
        priority = data.get("priority")
        if not isinstance(priority, int):
            problems.append(f"{files[active][0]}: {folder}/{active}: no whole-number priority")
            continue
        override = data.get("overrideAnimationsFolder")
        parent = folder.rsplit("/", 1)[0]
        submods.append({"kind": "OAR", "mod": files[active][0], "folder": folder, "skeleton": skeleton,
                        "name": data.get("name") or loaded.get("config.json", {}).get("name") or label,
                        "priority": priority,
                        "animations_from": f"{parent}/{str(override).lower()}" if override else folder})
    return submods, problems


def find_ties(submods: list[dict], animations: dict) -> list[dict]:
    """Groups of submods with one priority on one skeleton; the ones sharing an animation first."""
    groups = defaultdict(list)
    for s in submods:
        groups[(s["skeleton"], s["priority"])].append(s)
    ties = []
    for (skeleton, priority), members in groups.items():
        if len(members) < 2:
            continue
        users = defaultdict(int)
        for s in members:
            for animation in animations.get(s["animations_from"], ()):
                users[animation] += 1
        ties.append({"skeleton": skeleton, "priority": priority,
                     "shared": sorted(a for a, n in users.items() if n > 1),
                     "submods": [{k: s[k] for k in ("kind", "mod", "name", "folder")} for s in members]})
    ties.sort(key=lambda t: (not t["shared"], t["skeleton"], -t["priority"]))
    return ties


def main() -> int:
    ap = argparse.ArgumentParser(description="OAR/DAR submods that share a priority (read-only).")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--mods")
    ap.add_argument("--profile")
    ap.add_argument("--overwrite")
    args = ap.parse_args()

    mods = args.mods or configured("SKYRIM_MO2_MODS")
    profile = args.profile or configured("SKYRIM_LOADORDER_DIR")
    # With --mods given, the configured overwrite belongs to another instance.
    overwrite = args.overwrite or (None if args.mods else configured("SKYRIM_MO2_OVERWRITE"))
    if not mods or not os.path.isdir(mods):
        print(f"ERROR: no MO2 mods folder (got {mods!r}); set SKYRIM_MO2_MODS or pass --mods.", file=sys.stderr)
        return 2
    if not profile:
        print("ERROR: no profile folder; set SKYRIM_LOADORDER_DIR or pass --profile.", file=sys.stderr)
        return 2
    try:
        enabled = enabled_mods(Path(profile))
    except OSError as e:
        print(f"ERROR: cannot read modlist.txt: {e}", file=sys.stderr)
        return 2

    sources = [(name, os.path.join(mods, name)) for name in enabled]
    if overwrite and os.path.isdir(overwrite):
        sources.append(("<overwrite>", overwrite))
    settings, animations = collect(sources)
    submods, problems = read_submods(settings)
    ties = find_ties(submods, animations)
    overlapping = [t for t in ties if t["shared"]]

    if args.json:
        print(json.dumps({"submods": len(submods), "ties": ties, "problems": problems}, indent=2, ensure_ascii=False))
        return 0
    print(f"{len(submods)} active submods in {len(enabled)} enabled mods; {len(ties)} shared priorities, "
          f"{len(overlapping)} replacing a common animation")
    for tie in ties if args.all else overlapping:
        shared = tie["shared"]
        what = f"{len(shared)} common, e.g. {', '.join(shared[:3])}" if shared else "no common animation"
        print(f"\npriority {tie['priority']}  {tie['skeleton']}  ({what})")
        for s in tie["submods"]:
            print(f"  {s['kind']}  {s['mod']} :: {s['name']}")
    if problems:
        print(f"\nnot usable: {len(problems)}")
        for problem in problems:
            print(f"  {problem}")
    if not args.all and len(ties) > len(overlapping):
        print(f"\nnot shown: {len(ties) - len(overlapping)} without a common animation (--all)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
