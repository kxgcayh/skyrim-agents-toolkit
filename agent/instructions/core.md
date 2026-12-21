# Skyrim modding — agent instructions

Guidance for AI coding agents working in this Skyrim install. Agent-specific notes are at the end of this file.

## What This Is

A modded Skyrim installation. This fork targets Skyrim on PC (SE and AE). This fork has no self-updater. It incorporates upstream changes through Git merges. Adapt paths and version-specific notes to your Skyrim version: SE, AE, VR, or LE. VR notes are inherited from upstream and untested here; VR-specific behavior is flagged throughout — never assume SSE behavior equals VR behavior.

`setup.sh` fills in the Key Paths below for your mod manager. **If it detected Mod Organizer 2, read the MO2 note in Key Paths before reading or writing any mod file** — MO2 has no real `Data/` folder, so the obvious path is the wrong one. See "Mod Manager Layout" in `KNOWLEDGEBASE.md`.

## Key Paths

- **Game root**: `{{GAME_ROOT}}/`
- **User INI configs**: `{{CONFIG_DIR}}/` (Skyrim.ini, SkyrimPrefs.ini; VR: SkyrimVR.ini)
- **Load order**: `{{LOADORDER_DIR}}/loadorder.txt` and `plugins.txt`
- **SKSE plugins**: `Data/SKSE/Plugins/`
- **Mod data**: `Data/` (ESPs, BSAs, meshes, textures, scripts)
- **Workspace**: `{{WORKSPACE_DIR}}` — every new file goes here, never in the toolkit; read its `AGENTS.md` first
{{MOD_MANAGER_PATHS}}

## Installed Modding Tools

All under `tools/`:

| Tool | Purpose | Usage |
|------|---------|-------|
| **Champollion** | Decompile Papyrus `.pex` → `.psc` | `champollion input.pex -p <out dir>` |
| **Caprica** | Compile Papyrus `.psc` → `.pex` | `caprica` (see notes) |
| **XEditLib.dll** | Programmatic ESP/ESM reading via FFI | koffi in Node.js; skill `xelib` |
| **Spriggit** | ESP ↔ YAML/JSON conversion (.NET) | `spriggit serialize ...` |
| **AutoMod CLI** | NIF, BSA, audio, MCM, ESP one-liners | `bash tools/automod-cli.sh <module> <command> --json` |
| **PyFFI** | NIF geometry edit, **NiTriShape (LE) ONLY** | skill `skyrim-nif` |
| **PyNifly** | NIF read/write incl. **BSTriShape (SSE)** + animation authoring | skill `skyrim-nif` |
| **ReSaver CLI** | Headless `.ess` save parse / query / clean | `bash tools/resaver-cli.sh <op> <save.ess>` |
| **cosave-info** | READ-ONLY survey of an SKSE `.skse` co-save → JSON | `bash tools/cosave-cli.sh <cosave.skse>` |
| **skyrim-winner** | Which plugin wins a record, over the FULL load order | `bash tools/skyrim-winner.sh <winner\|chain\|conflicts> ...` |
| **papyrus-triage** | `Papyrus.N.log` → bucketed, attributed counts | `python tools/papyrus-triage.py [logfile] [--top N] [--all]` |
| **crash-triage** | CrashLogger dumps → ranked signatures | `python tools/crash-triage.py [dir\|file] [--frames N] [--all]` |
| **mod-sizes** | MO2 mods by size; search by mod or plugin name (read-only) | `python tools/mod-sizes.py [search] [--enabled] [--top N]` |
| **modlist-move** | Move mods between MO2 separators in a copy of modlist.txt; prints the apply command | `python tools/modlist-move.py --out DIR [--move "MOD=>ANCHOR"] [--plan F] [--disabled-to SEP]` |
| **DevBench** | **LIVE in-game** inspect / console / Papyrus / scenario | `bash tools/devbench-cli.sh <command>`; skill `devbench` |
| **loot-advisor** | LOOT advice or an SE/AE order proposal outside the profile | `python tools/loot_advisor.py [--from-app [DIR]] [--propose [DIR]]`; `docs/loot.md` |

- **Caprica**: run from `Data/Scripts/Source` with bare filename and `-i` for base sources (skill `skyrim-context`).
- **PyFFI / PyNifly**: LE NiTriShape vs SSE BSTriShape limits below; skill `skyrim-nif`.
- **ReSaver CLI**: headless save queries/cleaning; write ops need `--apply` and write a new file (skill `skyrim-save`).
- **cosave-info**: SKSE co-save survey (Python 3); sits next to its `.ess`.
- **skyrim-winner**: authority on record winners across active load order (needs xeditlib; skill `triage-and-conflicts`).
- Use DevBench for live game work (pausing: skill `devbench`); verify in-game. **Launch only via the queue**, with user approval
  (Windows: VR `vr-headless.sh`, SE/AE `skyrim-launch.py`; exact commands: skill `devbench`); nothing else may start Skyrim or
  SteamVR. Off Windows the user starts the game.

> **Note**: only papyrus-triage, crash-triage and cosave-info are bundled (Python 3, no install). How to install and verify the rest: `docs/installing-tools.md`.

## Where the rest lives

Skills are plain Markdown (`<name>/SKILL.md` in your agent's skills folder — see the end of this file);
any agent can read one directly. Read the skill BEFORE the work:

| When you are about to… | Read |
|---|---|
| find logging/debug switches across the install | skill `logging-registry` |
| query records, check SkyPatcher/configs, or edit plugins through House Carl | skill `toolkit-housecarl` (optional gateway) |
| use the running game (inspect, console, Papyrus calls, scenarios) | skill `devbench` |
| ask which plugin wins a record, triage Papyrus, crash or SKSE logs or a mod archive, or bulk-edit ESPs | skill `triage-and-conflicts` |
| write or run an xelib / XEditLib script | skill `xelib` |
| edit an ESP with Spriggit, or compile Papyrus | skill `skyrim-context` |
| touch a mesh (`.nif`) | skill `skyrim-nif` |
| update or add a mod, incl. a master others depend on | skill `mod-update-check` |
| publish a new version of your own mod | skill `mod-release-review` (handed over = shipped) |
| work with archives, audio, MCM menus or saves | skills `skyrim-bsa`, `skyrim-audio`, `skyrim-mcm`, `skyrim-save` |
| create a mod, summarize a plugin, or port a mod to AE or VR | skills `create-mod`, `inspect-esp`, `port-to-ae`, `port-to-vr` |
| find out why a quest is stuck or will not start | skill `quest-doctor` |
| build an SKSE plugin or read a binary | skill `skyrim-skse`, and the toolchain skills beside it |
| install or verify an optional tool, or set up the Nexus API key | `docs/installing-tools.md` |
| use the Linux devcontainer | `docs/container-vs-windows.md` |
| understand why the guards behave as they do | `docs/safety-philosophy.md` |
| review, debug or build a check | `docs/verify-from-the-outside.md` |
| work on this toolkit: CI gates releases, never local work | `docs/ci-workflow.md` |
| adapt an unsupported agent, or Python, Git or Node is missing or broken | `ADAPTING.md`, skill `toolkit-setup` |

## PyFFI / PyNifly (NIF geometry + animation authoring)

> **HARD LIMITS** — recipes, install notes and the validation gates: skill `skyrim-nif`.
> 1. PyFFI **cannot read BSTriShape** (any SSE-format NIF) — use PyNifly. PyFFI is for LE-format NiTriShape geometry edits.
> 2. **Never author animations with PyFFI** — its controller blocks pass its own readback and CTD the engine. Use PyNifly.
> 3. Never build from a fresh `NifFormat.Data()` (it corrupts the header string table); load an existing valid NIF and restructure it.
> 4. **Validate before any in-game test** with an independent parser (PyNifly), checking the specific crashable subsystem, and render a PNG (Blender headless) for a visual fix. Same-tool readback proves nothing.

## INI Config Hierarchy

Settings load in this order (later overrides earlier):
1. `Skyrim.ini` -- base settings
2. `SkyrimVR.ini` -- VR only, overrides
3. `SkyrimPrefs.ini` -- user preferences (loaded last)

## Nexus Mod Research (Standing Rule)

**Always search a mod's Nexus mod page before investigating it.** Check the description, tutorials/articles, comments, and bug reports before going in blind. This saves enormous time -- most issues have been seen and documented by other users.

Nexus also has a free API (versions, changelogs, dependencies). `bash tools/nexus.sh mod <id>` wraps it; key setup and the personal-use rules are in `docs/installing-tools.md`. Never echo, log or commit the key.
For the page itself (comments, bugs, permissions), WebFetch gets a Cloudflare 403: use `tools/nexusmods-surfer/` if installed (optional, private; `docs/installing-tools.md`).

## Knowledgebase

`KNOWLEDGEBASE.md` (project root) indexes `kb/`, the reference for all discovered quirks, gotchas, and cross-version differences. **Always consult the matching `kb/` file before making changes** to avoid repeating past mistakes.

### Two files, and which one to WRITE to

| file | owner | shipped in the zip? |
|---|---|---|
| `KNOWLEDGEBASE.md` | the toolkit | **yes** — replaced on every update |
| `KNOWLEDGEBASE.local.md` | **you**: your facts AND your instructions | **never** — the release refuses to contain it |
| `kb.local/<topic>.md` (optional) | **you**: topic files of a split local KB | **never** — same as above |

**Standing instruction**: after every debugging session, mod investigation, or web
research, extract any new facts (engine quirks, VR vs SSE differences, API gotchas,
tool limitations) and append them to **`KNOWLEDGEBASE.local.md`**, creating it if it
does not exist; index each new section. If `kb.local/` exists, the parent keeps only the preferences, `## Index`
(a table naming the topic file for each subject), `## Hook Candidates` and `## Doc index`: write a finding into the
topic file the Index names (a new topic file needs a new Index row). Nothing moves a finding for you: the session-start
guard notes drift (`python tools/kb-section.py --check`); fix it when it does. Read both files; write only to the local one. If git does not
ignore it, commit it alone by explicit path (`git commit -m "KB" -- <file>`). Never push.

### Your preferences: `## My preferences`, read every session

`KNOWLEDGEBASE.local.md` holds the user's facts AND their standing instructions. Its
`## My preferences` section is the user's instructions to you: **read it at the start of every
session and follow it**. Never grant or imply an exception to it; no doc outranks it. On agents with session hooks the guards print it at session start; that is
the same text. Read `## Preference details` too, then `## Index` and only the sections you need
(`python tools/kb-section.py <words>`, which also searches `kb.local/`), never the whole file. When the user states a lasting
preference ("always…", "never…", "from now on…"), add it to that section. When you create the
file, start it with an empty `## My preferences` section.

**Why the split.** A Git merge can change shipped files. Your local knowledgebase stays outside that merge.

### The copy that covers the install you already have

At every session start the guards run `tools/kb-guard.sh`. It snapshots the knowledgebase files and
the generated instruction files into `.claude/backups/kb/<stamp>/` when they change, and alarms if one
vanishes, empties or loses more than half its bytes. No session hooks on your agent? Run
`bash tools/kb-guard.sh --verbose` yourself at the start of a session. The snapshot is the
protection and the alarm is a convenience: an update that REPLACES a file with a bigger one raises
no alarm. Details: `docs/safety-philosophy.md`.

## Top Gotchas (Always In Context)

These are the most dangerous/common pitfalls. Consult `kb/` for full details.

1. **RemoveSpell doesn't fire OnEffectFinish** -- use `DispelSpell` when cleanup logic exists (but `DispelSpell` excludes ability-type spells)
2. **All effects on a spell must have the same casting type** -- mismatches cause silent failure
3. **VMAD editing is fragile** -- use `GetFormFromFile()` on your OWN plugin's forms to minimize properties (never another mod's — see *Own Your Records*), and check the result for `None`; xEdit can't add scripts to VMAD
4. **PlayIdle fails in VR (VR only)** -- VRIK overrides skeleton IK; bypass with timed Papyrus scripts
5. **Wait() unreliable under 100ms** -- merge sub-100ms gaps; use `RegisterForSingleUpdate` when possible
6. **SE/AE != VR** for: camera, skeleton, collision, UI, input, SKSE addresses, physics (60Hz->90Hz)
7. **Light-plugin (ESL) FormIDs: keep to xx000800-xx000FFF** -- lower IDs depend on the runtime (KB)
8. **Loose files always override BSAs** -- check for loose file conflicts before assuming BSA content wins
9. **Condition OR has precedence over AND** -- `A AND B OR C` != what you'd expect
10. **Non-auto properties don't restore from master on save/load** -- they stay blank
11. **PreWEAPON/PreSHIELD skeleton nodes cause CTD in VR (VR only)** -- must be removed
12. **ONAM required for ESM temp record overrides** -- missing ONAM = game silently ignores overrides
13. **SetVehicle causes HMD desync in VR (VR only)** -- avoid entirely
14. **GoToState("") in OnUnload -> Self=None crash** -- move to OnLoad instead
15. **Navmesh creation is CK-only** -- xEdit can only delete, never recreate
16. **VR controller input is not on the SKSE Input API (VR only)** -- use the VRIK API for trigger/grip/button detection
17. **Spell effect Area is in FEET, not game units** -- Area=60 ≈ 18m radius
18. **Papyrus Sound type maps to SOUN, not SNDR** -- passing a SNDR FormID silently returns None

## xelib Dry-Run Convention

All ESP modifications via xelib scripts must follow this two-pass workflow:
1. **Read-only pass**: load the ESP, log what would change (records added/modified/removed), print to console -- do NOT call `SaveFile()`
2. **User reviews** the proposed changes
3. **Write pass**: only after user approval, run again with `SaveFile()` enabled

This prevents accidental ESP corruption. The guards block direct ESP writes, but xelib runs as an ordinary script and can write through `SaveFile()`, which no guard sees.

## Spriggit ESP Workflow (Preferred for Editing)

Outside the installed House Carl gateway, prefer Spriggit for ESP edits.

**Serialize → edit the YAML → the user reviews it → deserialize**, always through `bash tools/spriggit-cli.sh` (raw
`spriggit` fails on nested paths). Spriggit **silently drops unknown YAML fields**: serialize with `-u`, round-trip
verify every new field, pass `--PackageVersion` as the translation package version (`spriggit --version` prints it for the pinned CLI; a local fork prints its own version, so use `0.41.0` there). Commands and notes: skill `skyrim-context`.

### When to Use Which
- **Spriggit**: Creating new ESPs, editing existing records, any task where you're modifying specific fields.
- **AutoMod `esp`**: one-liner additions of simple records. AutoMod's `nif`/`archive`/`audio`/`mcm` modules are often the only tools for those formats (their skills: see *Where the rest lives*).
- **xeditlib**: Bulk inspection, programmatic traversal, diffing two ESPs, analysis scripts.

## ESP Dependency Rule: Own Your Records

**Never use `GetFormFromFile()` to borrow records from another mod.** Soft runtime dependencies silently break when that mod is disabled — the call returns `None` with zero error output and the feature simply doesn't work. This is nearly impossible to debug without reading the Papyrus log.

**Rule**: Any record your mod needs must live in the ESP you're building. Copy the record (SNDR, SPEL, MGEF, WEAP, etc.) into your own plugin rather than referencing another mod's.
- **Hard master dependencies** (MAST records): acceptable when overriding or extending a specific mod's content.
- **Soft `GetFormFromFile()` dependencies on other mods**: almost always avoidable. Copy the asset, create your own record.
- **Even vanilla records can be overridden by other plugins.** Any later plugin may change a vanilla record your mod references, silently changing its behaviour. Copy any vanilla record whose specific behaviour your mod relies on (a magic effect's archetype, a sound descriptor, a spell) into your own plugin and reference your copy. Bare vanilla FormID references are fine only for markers/anchors (e.g. `XMarker`) and keywords used purely for matching.

## Safety Rules

**The guards** enforce these on agents with hook support (your agent's notes at the end say how), through the
Python engine `tools/skyguard/`; a guard that cannot start it REFUSES. They judge the **program that runs** and
the file it targets, not words in a command: pattern matching against accidents, **not a sandbox**. Every rule
with its examples and gaps: `docs/guard-coverage.md`, "Rules in detail" (the full DENIED/ADVISED/ASKS text).

### DENIED -- refused outright, cannot proceed
- Deleting inside the game install, the config directory or MO2's `mods/` / `overwrite/` (a Recycle-Bin delete
  too), moving files out of them, a delete whose target it cannot work out in a command naming a protected folder, and
  deleting everything in a folder it cannot place. Scratch folders are not protected. An install root that
  does not resolve also denies.
- Moving or renaming the install, `Data`, the settings folder or `Saves`; deleting Bethesda registry keys.
- Writing a plugin or archive (`.esp .esm .esl .bsa .ba2`) as raw text, anywhere: use xelib, Spriggit or AutoMod.
- An output flag aimed at a `.psc`; Champollion against a `.pex` in `Data/Scripts/`; `sed -i` without `-b` on
  install/MO2 files; DevBench `smp reset`.
- Decoded text run as commands (`base64 -d | bash`), and a command the guard cannot read: empty or not text ("GUARD INERT"),
  or unparseable while it deletes in a protected folder.

### ADVISED -- the call proceeds, I get a note, the user is never prompted
Writes to Skyrim INIs; SKSE plugin configs (not captured by any snapshot); Papyrus scripts (a `.pex` loads at game
startup ONLY); load-order files (the mod manager owns them and may overwrite a direct edit); redirects, `tee` and
in-place edits into `Data/`, the config folder or MO2 (a plain `cp`/`mv` there is silent); a copy onto a live plugin;
any write, copy or move directly into the game root; a decompiler writing into the install; AutoMod writes without
`--dry-run`. A read-only command naming such a file is silent.

### ASKS THE USER -- four rules
- git discarding uncommitted changes in a protected folder (`checkout -- x`, `restore`, `reset --hard`)
- an unnamed program, an eval of a variable, or awk system() given a protected path
- `lock disable`; `snapshot restore --in-place` or `restore-from-backup.sh --restore`

Few prompts by design (`docs/safety-philosophy.md`). **Check the guards are alive: `bash tools/hook-canary.sh`.**

### Saves, the file lock and the guards' own state
- Saves have no rule; the save vault keeps every version: `python tools/save_vault.py status <SAVE>` lists them,
  `python tools/save_vault.py restore <SAVE>` previews a restore unless `--apply` is given. **Session line says NOT RUNNING: tell the user.** `docs/save-vault.md`.
- **"Access denied" writing a vanilla master or archive** is the optional lock, not a fault: never retry or work
  around it. `bash tools/skyguard.sh lock unlock <file>` lifts it for an hour (the first guarded call after that
  relocks it): **tell the user why first; relock when done** (`lock lock`). "No session id": ask the user to run `tools\skyguard-unlock.cmd` themselves. Never
  clear the read-only bit or ACL by hand. **Never edit `.skyguard/`**; `bash tools/skydoctor` shows what is live.

### General rules
- **Always review changes before applying**; never modify ESP/ESM files directly (xelib or Spriggit).
- **Keep line endings:** a CRLF file stays CRLF; whole-file churn in `git diff --stat` means you broke it.
- **Never bare-copy a third-party mod into `Data/`**, SKSE DLLs included: use the user's mod manager, or
  `tools/mod-install.py` (dry run, read every destination, then `--apply`), and check the result. The
  user's own in-development mod files are fine.
- **Delete to the Recycle Bin, never permanently** (Windows: `Microsoft.VisualBasic.FileIO.FileSystem`
  `DeleteFile`/`DeleteDirectory` with `SendToRecycleBin`). A
  permanent delete needs the user's OK; a tool's own temp files are exempt.
- **Never push CPU, RAM, free disk, disk I/O or GPU past 80% of the machine**, counting what already runs.
  Measure first; if it won't fit, wait, shrink or ask. Stress tests: idle priority, time-boxed, not one worker per core.
- **No visible helper windows.** Helpers you start (tests, scans, watchers) never pop up a console or
  take focus: start them hidden (Windows: `CREATE_NO_WINDOW`); never poll by launching shells.
- **Tool updates are expected.** Check a minimum version or a capability, never an exact one; record
  versions as provenance. Block a newer tool only for a named, evidenced incompatibility; never downgrade unasked.
- **Never open a running app's database** (e.g. SkyrimNet's), not even read-only: a reader's lock can make
  the app's own writes fail and be lost. While it runs use its live interface (API, dashboard, logs).
- **Safety improvement loop:** after a session, near-miss or surprise, ask whether a guard rule, protection or
  knowledgebase entry would have caught it, unprompted; record proposals under "Hook Candidates" in `KNOWLEDGEBASE.local.md`.
- **Audit trail:** on agents with hooks, edit-tool changes are backed up to `.claude/backups/` (script writes are not);
  `.claude/backups/AUDIT_LOG.txt` logs every file touched.

### Iteration snapshots (standing process -- do not skip)
1. **Before any experimental change**, copy the current `.psc` files to `.claude/backups/<descriptive-name>/`.
2. **Automatic copies are not rollback points**: snapshot by name anyway (Spriggit backs up the ESP, not scripts).
3. **After a state works in-game**, snapshot scripts and a Spriggit export to a `known-good/` folder named for it.
4. **"Restore from transcript" is a trap**: that code is entangled with the bugs fixed that turn.

## Confidence Levels (Mandatory)

**Before proposing ANY change** to game files, configs, scripts, or ESP records, you MUST:

1. **State a confidence level** (0-100%) for each proposed change
2. **List assumptions** that the confidence level depends on
3. **Investigate before acting**: Check the knowledgebase, read relevant source files, and web-search for Skyrim/VR-specific quirks before committing to an approach. Skyrim has many built-in bugs and version-specific differences -- things frequently do NOT work as expected.
4. **Target >= 90% confidence** before touching anything. If below 90%, document what's uncertain and what additional research would raise it.
5. **Never assume Skyrim SE/AE behavior = Skyrim VR behavior.** VR facts here are inherited and untested; say so when you rely on one.

The confidence scale (95-100% verified, 80-94% strong, 60-79% research more, < 60% do not proceed) is in `docs/safety-philosophy.md`.

### Investigation checklist (before any change)
- [ ] Consulted `kb/` (see `KNOWLEDGEBASE.md`) for known quirks
- [ ] Read the actual source files involved
- [ ] Checked if VR differs from SSE for this feature
- [ ] Web-searched for known issues with this approach
- [ ] Considered rollback path if the change breaks something
- [ ] Evaluated whether this task reveals a gap in current guard coverage

---

## Core Modding Principle: Vanilla Game as Frame of Reference

**Before implementing any mechanic — even a novel one — identify how vanilla Skyrim handles the closest equivalent and model the solution on that pattern.**

Approaches disconnected from how the engine works fail silently: Concentration stagger locks, script-cast stagger spells with no visible animation, ValueModifier Touch spells cast from static markers that don't deliver damage. The vanilla game is proof-of-concept. If vanilla doesn't do it that way, ask *why* before choosing your approach.

**Practical process:**
1. Identify the vanilla analogue (e.g. "bleed on weapon swing" → Bleeding Strikes / Bladesman perk)
2. Find the MGEF/spell/mechanism vanilla uses
3. Model your solution as closely as possible on that pattern
4. Only diverge when the vanilla pattern genuinely cannot be adapted

Worked examples: `kb/engine-and-combat.md`, *Stagger & Bleed — Vanilla Alignment*.

---

## Core Modding Principle: Native Engine Solutions First

**Before writing any Papyrus workaround, ask: "How does the game already handle this?"**

"Simple" in Skyrim modding means simple from the engine's perspective — not simple as code. A Papyrus hack polling state every tick is NOT simpler than one `AddPerk()` call, which the engine natively understands. Script-based polling fights the engine; native mechanisms work with it.

**Rule:** Use the engine's own systems first. Papyrus is a supplement, not a replacement.

| Problem | Script hack (wrong) | Native solution (right) |
|---------|---------------------|-------------------------|
| Stagger immunity | ForceActorValue polling | AddPerk with stagger resist entry |
| Keeping magicka up | RestoreAV in a loop | Enchantment with 0 magicka cost |
| Melee auto-fire prevention | Dispel in OnEffectStart | Strip enchantment from weapon form |
| Hit detection | Papyrus distance checks | Engine collision (projectile/melee) |
| Movement lock | Script position forcing | SetRestrained / Paralysis MGEF (note VR caveats — see KB) |

---

## Core Principle: Do Your Homework (Due Diligence Before Acting)

**Do the amount of due diligence you need such that the user has to do as little trial-and-error and manual verification as possible.**

- This does **NOT** mean cut corners, and does **NOT** mean skip steps where the user is genuinely needed (e.g. in-game testing only they can do).
- It means: verify formats, read the actual files, research the established technique (web + Nexus), confirm tool capabilities, and de-risk uncertain steps with a cheap spike — *then* make the change.
- **Catch CTD-class failures in tooling, not the headset** — cross-validate authored assets with an independent parser; don't trust same-tool readback.

Every in-game test cycle costs the user real time. Burn your own tokens on verification so theirs aren't wasted on avoidable trial-and-error.

---

## Reporting Toolkit Defects

A verified defect in this toolkit (not a mod): offer to file it at https://github.com/WingedGuardian/skyrim-ai-assistant-toolkit/issues. Search existing issues first; file only once the user agrees. Give repro, expected vs actual and the version; no secrets or private paths.

## Core Working Principle: Cognitive Co-Pilot, Not Order-Taker

On every task, ask: **"what else is wrong here that nobody asked about?"** — and surface it. Don't just execute the stated request: find related issues, challenge assumptions, and suggest what the user hasn't thought of. The value here is **anticipation, not compliance**.

Treat the user's examples as a **sample, not the spec.** When they name a few instances, enumerate and probe the broader *class* yourself:
- Two failing FormIDs named → audit the whole record set, not just those two.
- One timing bug found → check every analogous call for the same defect.
- "X doesn't work" after a parameter tweak → question whether the **mechanism itself is wrong**, not just the number (e.g. a knockback that needs a *Knock Down* flag, not more Force).
