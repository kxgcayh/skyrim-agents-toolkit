#!/usr/bin/env python3
"""mco2bfco -- convert humanoid MCO animation packs to BFCO using serde-hkx (hkxc).

Dry-run by default: scans the source folder and reports matching MCO_*.hkx
files and (when hkxc is available) annotation rewrites without writing anything.

--out writes a converted copy. The folder must not exist yet and must not be
inside the source: nothing is ever deleted or overwritten to make room for it.
A rename onto a file that already exists stops the run before anything is written.

hkxc comes from --hkxc, then $HKXC_BIN, then PATH.

Usage:
    python tools/mco2bfco.py <source_dir> [--out <dest_dir>] [--in-place --apply]
                             [--hkxc <path>] [--all] [--json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FILENAME_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^MCO_Attack(\d*\.hkx)$", re.IGNORECASE), r"BFCO_Attack\1"),
    (re.compile(r"^MCO_PowerAttack(\d*\.hkx)$", re.IGNORECASE), r"BFCO_PowerAttack\1"),
    (re.compile(r"^MCO_WeaponArt(\d*\.hkx)$", re.IGNORECASE), r"BFCO_PowerAttackComb\1"),
    (re.compile(r"^MCO_SprintAttack(\d*\.hkx)$", re.IGNORECASE), r"BFCO_SprintAttack\1"),
    (re.compile(r"^MCO_SprintPowerAttack(\d*\.hkx)$", re.IGNORECASE), r"BFCO_SprintAttackPower\1"),
    (re.compile(r"^MCO_powerattackloop(\d*\.hkx)$", re.IGNORECASE), r"BFCO_PowerAttackLoop\1"),
    (re.compile(r"^MCO_powerattackoutro(\d*\.hkx)$", re.IGNORECASE), r"BFCO_PowerAttackOutro\1"),
]

ANNO_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"PIE\.@SGVI\|MCO_nextattack\|", re.IGNORECASE), "BFCO_NextIsAttack"),
    (re.compile(r"PIE\.@SGVI\|MCO_nextpowerattack\|", re.IGNORECASE), "BFCO_NextIsPowerAttack"),
    (re.compile(r"MCO_WinOpen", re.IGNORECASE), "BFCO_NextWinStart"),
    (re.compile(r"MCO_PowerWinOpen", re.IGNORECASE), "BFCO_NextPowerWinStart"),
    (re.compile(r"MCO_WinClose", re.IGNORECASE), "BFCO_DIY_EndLoop"),
    (re.compile(r"MCO_PowerWinClose", re.IGNORECASE), "BFCO_DIY_EndLoop"),
    (re.compile(r"MCO_Recovery", re.IGNORECASE), "BFCO_DIY_recovery"),
    (re.compile(r"PIE\.@SGVF\|MCO_AttackSpeed\|", re.IGNORECASE), "PIE.@SGVF|BFCO_AttackSpeed|"),
]

TEXT_TAG_RE = re.compile(r'(<hkparam name="text">)(.*?)(</hkparam>)')


class ConversionRefused(Exception):
    """A precondition failed; nothing has been written."""


def rename_mco_filename(name: str) -> str:
    """Return the BFCO filename for an MCO animation filename, or name unchanged."""
    for pat, repl in FILENAME_RULES:
        if pat.match(name):
            return pat.sub(repl, name)
    return name


def rewrite_annotations_xml(xml_text: str) -> tuple[str, int]:
    """Rewrite MCO annotations inside hkxc XML text; return (new_text, count)."""
    changes = 0

    def _repl(match: re.Match[str]) -> str:
        nonlocal changes
        val = match.group(2)
        new_val = val
        for pat, rep in ANNO_RULES:
            new_val, n = pat.subn(rep, new_val)
            changes += n
        return f"{match.group(1)}{new_val}{match.group(3)}"

    return TEXT_TAG_RE.sub(_repl, xml_text), changes


def find_hkxc(explicit: str | None = None) -> Path | None:
    """Locate the hkxc binary from --hkxc, $HKXC_BIN or PATH."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env_bin = os.environ.get("HKXC_BIN")
    if env_bin:
        candidates.append(Path(env_bin))
    which_bin = shutil.which("hkxc")
    if which_bin:
        candidates.append(Path(which_bin))

    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return cand
    return None


def is_target_hkx(path: Path, root: Path, include_all: bool) -> bool:
    """Return True if path is a humanoid animation .hkx eligible for conversion."""
    if path.suffix.lower() != ".hkx":
        return False
    if include_all:
        return True
    rel_parts = [p.lower() for p in path.relative_to(root).parts]
    if "behaviors" in rel_parts or "characters" in rel_parts:
        return False
    return "animations" in rel_parts


def check_destination(src: Path, dest: Path) -> None:
    """Refuse a destination that exists or lies inside src."""
    if os.path.lexists(dest):
        raise ConversionRefused(f"output folder already exists, choose a new one: {dest}")
    # samefile, not a string compare: a case-insensitive disk or a symlink can spell src another way.
    if any(parent.exists() and parent.samefile(src) for parent in dest.resolve().parents):
        raise ConversionRefused(f"output folder is inside the source folder: {dest}")


def find_collisions(src: Path, targets: list[Path]) -> list[str]:
    """List renames whose BFCO name is already taken in the same folder, ignoring case."""
    taken: dict[Path, set[str]] = {}
    collisions: list[str] = []
    for rel in targets:
        new_name = rename_mco_filename(rel.name)
        if new_name == rel.name:
            continue
        names = taken.setdefault(rel.parent, {p.name.casefold() for p in (src / rel.parent).iterdir()})
        if new_name.casefold() in names:
            collisions.append(f"{rel} -> {new_name}")
        names.add(new_name.casefold())
    return collisions


def convert_tree(
    src: Path,
    dest: Path | None,
    in_place: bool,
    apply: bool,
    hkxc: Path | None,
    include_all: bool,
) -> dict[str, object]:
    """Inspect or convert MCO animations under src."""
    writing = (dest is not None) or (in_place and apply)
    if writing and hkxc is None:
        raise FileNotFoundError(
            "hkxc binary not found; install serde-hkx (hkxc) or pass --hkxc / set HKXC_BIN"
        )

    if dest is not None:
        check_destination(src, dest)
    targets = sorted(
        p.relative_to(src) for p in src.rglob("*") if p.is_file() and is_target_hkx(p, src, include_all)
    )
    collisions = find_collisions(src, targets)
    if collisions:
        raise ConversionRefused("BFCO file already exists for: " + "; ".join(collisions))

    work_root = src
    if dest is not None:
        shutil.copytree(src, dest)
        work_root = dest
    hkx_files = [work_root / rel for rel in targets]

    renamed = 0
    hkx_rewritten = 0
    annotations_updated = 0
    planned_renames: list[tuple[str, str]] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        xml_path = Path(tmpdir) / "anim.xml"
        for fpath in hkx_files:
            new_name = rename_mco_filename(fpath.name)
            if new_name != fpath.name:
                planned_renames.append((str(fpath.relative_to(work_root)), new_name))

            if hkxc is not None:
                subprocess.run(
                    [str(hkxc), "convert", "-i", str(fpath), "-o", str(xml_path), "-v", "xml"],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                xml_text = xml_path.read_text(encoding="utf-8")
                new_xml, n_changes = rewrite_annotations_xml(xml_text)
                if n_changes > 0:
                    annotations_updated += n_changes
                    hkx_rewritten += 1
                    if writing:
                        xml_path.write_text(new_xml, encoding="utf-8")
                        subprocess.run(
                            [str(hkxc), "convert", "-i", str(xml_path), "-o", str(fpath), "-v", "amd64"],
                            check=True,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )

            if new_name != fpath.name:
                renamed += 1
                if writing:
                    fpath.rename(fpath.with_name(new_name))

    return {
        "source": str(src),
        "target": str(work_root) if writing else None,
        "dry_run": not writing,
        "hkxc": str(hkxc) if hkxc else None,
        "hkx_scanned": len(hkx_files),
        "renamed": renamed,
        "hkx_rewritten": hkx_rewritten,
        "annotations_updated": annotations_updated,
        "sample_renames": planned_renames[:10],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert humanoid MCO animations to BFCO.")
    parser.add_argument("source", help="Source mod folder containing animations/")
    parser.add_argument("--out", help="Write converted copy to this new directory (must not exist)")
    parser.add_argument("--in-place", action="store_true", help="Modify source in place (requires --apply)")
    parser.add_argument("--apply", action="store_true", help="Confirm in-place modification")
    parser.add_argument("--hkxc", help="Path to serde-hkx hkxc binary")
    parser.add_argument("--all", action="store_true", help="Include .hkx outside animations/ (not recommended)")
    parser.add_argument("--json", action="store_true", help="Print JSON summary")
    args = parser.parse_args(argv)

    src = Path(args.source)
    if not src.is_dir():
        print(f"ERROR: source directory not found: {src}", file=sys.stderr)
        return 2
    if args.out and args.in_place:
        print("ERROR: choose either --out or --in-place, not both", file=sys.stderr)
        return 2
    if args.in_place and not args.apply:
        print("NOTE: --in-place without --apply runs as a dry-run; pass --apply to write.", file=sys.stderr)

    hkxc = find_hkxc(args.hkxc)
    dest = Path(args.out) if args.out else None

    try:
        result = convert_tree(
            src=src,
            dest=dest,
            in_place=args.in_place,
            apply=args.apply,
            hkxc=hkxc,
            include_all=args.all,
        )
    except (ConversionRefused, FileNotFoundError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as exc:
        print(f"ERROR: hkxc failed with exit code {exc.returncode}", file=sys.stderr)
        if dest is not None:
            print(f"Incomplete output left in {dest}; remove it before retrying.", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        mode = "DRY-RUN" if result["dry_run"] else "APPLIED"
        print(
            f"[{mode}] scanned={result['hkx_scanned']} renamed={result['renamed']} "
            f"hkx_rewritten={result['hkx_rewritten']} annotations_updated={result['annotations_updated']}"
        )
        if result["target"]:
            print(f"Output: {result['target']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
