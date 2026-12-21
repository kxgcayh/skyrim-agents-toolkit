"""Fork rule (user ruling 2026-12-07): the Python floor is 3.11 and the tested range 3.11-3.13.

Upstream still states 3.10. An upstream merge that brings back a 3.10 floor, a 3.10 CI leg or a cp310 libloot wheel
must be translated to the fork's floor, not kept: this file fails the merge until it is. Fork-only, so upstream never
touches it. Exempt: the pinned shared core (tools/modding_harness/, vendored bytes checked against its lock) and
history (CHANGELOG, measurements, plans, evidence), which record what was true then.
"""
import json
import re
import subprocess

from conftest import REPO

FLOOR = (3, 11)
PATTERNS = [
    re.compile(r"version_info[^\n]{0,12}\(3, ?10\)"),          # a probe that accepts 3.10
    re.compile(r"PYTHON_FLOOR = \(3, ?10\)"),
    re.compile(r"3\.10[-–]3\.1\d"),                            # "tested range 3.10-3.13"
    re.compile(r"3\.10 through 3\.1\d"),
    re.compile(r"3\.10\+"),
    re.compile(r"3\.10 or newer"),
    re.compile(r"[<>]=? 3\.10\b"),
    re.compile(r"\b3\.10\|3\.11"),                             # setup.sh's accepted-range case
]
EXEMPT_PREFIXES = ("tools/modding_harness/", "tools/vendor/codehair/",      # vendored, hash-locked bytes
                   "docs/superpowers/", "docs/evidence/", "tests/test_fork_python_floor.py",
                   "tests/test_cli_python_floor.py")      # simulates a 3.10 interpreter on purpose
EXEMPT_FILES = {"CHANGELOG.md", ".github/ci-leg.json"}     # ci-leg.json: dated CI measurements


def _tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=str(REPO), capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def test_no_tracked_file_states_a_3_10_floor():
    hits = []
    for rel in _tracked():
        if rel in EXEMPT_FILES or rel.startswith(EXEMPT_PREFIXES):
            continue
        path = REPO / rel
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if any(p.search(line) for p in PATTERNS):
                hits.append("%s:%d: %s" % (rel, n, line.strip()[:120]))
    assert not hits, "3.10 floor is back (translate to 3.11):\n" + "\n".join(hits)


def test_ci_matrices_start_at_the_floor():
    floor = "%d.%d" % FLOOR
    for wf in ("full-qualification.yml", "libloot-wheels.yml"):
        text = (REPO / ".github" / "workflows" / wf).read_text(encoding="utf-8")
        versions = re.findall(r'python: "?\[?"(3\.\d+)"', text) + re.findall(r'"(3\.\d+)"', " ".join(
            re.findall(r"python: \[([^\]]*)\]", text)))
        assert versions and min(versions, key=lambda v: tuple(map(int, v.split(".")))) == floor, (wf, versions)


def test_libloot_ships_no_wheel_below_the_floor():
    lib = REPO / "tools" / "libloot"
    tags = re.findall(r"-cp3(\d+)-", (lib / "wheels" / "SHA256SUMS").read_text(encoding="utf-8"))
    tags += [p.name.split("-cp3")[1].split("-")[0] for p in (lib / "wheels").glob("*.whl")]
    assert tags and min(int(t) for t in tags) == FLOOR[1], tags
    pythons = json.loads((lib / "PROVENANCE.json").read_text(encoding="utf-8"))["build"]["pythons"]
    assert pythons[0] == "%d.%d" % FLOOR, pythons
