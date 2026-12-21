---
name: devbench
description: Drive the RUNNING game through DevBench (a localhost REST/MCP SKSE plugin) with tools/devbench-cli.sh -- liveness, console exec with output, Papyrus calls, HUD notes, scenarios. Use for any in-game test, any live-state question, and any "it doesn't work in game" problem while the game is running.
---

# DevBench — the live in-game test channel

**The single biggest time sink in modding is the in-game test loop:** change something, ask the user to
launch the game, have them trigger it, wait, hear "it didn't work", guess again. DevBench breaks that
loop. It is a dev-only SKSE plugin (alandtse, Nexus SE **181326** — same author as Engine Fixes VR) that
runs a **localhost REST + MCP server inside the running game**, so the agent can inspect live state, run
console commands *and read their output*, call Papyrus functions and get the return value, dismiss
modals, and drive scripted scenarios — directly, while the user just keeps playing.

**NOT bundled** (GPL-3.0-or-later; the toolkit ships only the wrapper). It changes no gameplay and
writes no save data.

**It is a mod, not one of the `tools/` dev utilities — so do NOT install it for the user.** Every
other optional tool lives in `tools/` and never touches the game; DevBench is an SKSE plugin that ends
up in `Data/SKSE/Plugins/`. Hand-copying a DLL there bypasses Vortex/MO2, leaves the file untracked,
and on a managed install a later deploy or purge can clobber it. If the user wants DevBench, they
install it through their own mod manager like any other SKSE plugin; the wrapper below works the
moment it's present.

```bash
bash tools/devbench-cli.sh wait [seconds] [--ingame]   # poll until the game answers (default 300 s); --ingame waits for a loaded save
bash tools/devbench-cli.sh alive                       # is the GAME running, paused, hung, or not loaded?
bash tools/devbench-cli.sh wait 300 --ingame           # block until DevBench answers AND a save is loaded (exit 0 / 3)
bash tools/devbench-cli.sh health                      # raw off-thread liveness + instance identity
bash tools/devbench-cli.sh ping                        # server self-test only -- NOT proof of liveness
bash tools/devbench-cli.sh state                       # {plugin,version,vr,playerLoaded,frame,pid,port,exe}
bash tools/devbench-cli.sh inspect vm                  # Papyrus VM health — freeze diagnosis
bash tools/devbench-cli.sh exec "player.getav health"  # console exec + capture + read output
bash tools/devbench-cli.sh call Actor IsInCombat '[]' '{"form":"0x14"}'
bash tools/devbench-cli.sh fps 5 --gpu                 # fps from the frame counter; warns if a mod menu is open
bash tools/devbench-cli.sh quest 0x1607CADF            # IsRunning / IsCompleted / current stage of a quest, by FormID
bash tools/devbench-cli.sh notify "Test 3 of 5: swing now"   # HUD narration
bash tools/devbench-cli.sh tool menu '{"action":"accept"}'   # raw: any tool, any JSON
bash tools/devbench-cli.sh safe                        # is it safe to ACT now? SAFE / UNSAFE: why
```

**Writes are gated.** `exec`, `call`, `notify` and `tool` (except `inspect`, `ping`, `capture`) run `safe` first and
refuse with exit 7 while a load is in progress, frames are not advancing (paused, or a load or save holding the
main thread), main-thread tasks are queued, any menu is open (Journal, inventory and quick menu included) or the
player is in a kill move. Exit 7: wait and retry. Exit 1: DevBench did not answer at all, so the game is not running
with a save loaded; do not retry. Exit 4: DevBench rejected the arguments (400), so a retry will not help; fix the
call. Pass `--force` right after the command only for a deliberate override (it says so on stderr), for example a
console or Papyrus write already known to work with that menu open. Reads are never gated.
The fork's `coc`, `goto`, `cellcycle`, `msgbox`, `waitcall`, `gfx` and `dialogue` commands are not gated: they work at
the Main Menu, across a load or with a menu open. Run `safe` yourself before one that would act mid-play.

**Hard requirement: the game must be running with DevBench loaded.** Current builds start the
server at `kPostLoad`, so discovery, menu, `gfx` and keyboard input can work at the Main Menu.
World inspection and Papyrus calls need a loaded game. When the game is closed the port is dead;
use offline tools (xelib, Spriggit, ReSaver, PyNifly).

**The user launches the game, you connect: retry, never assume.** An MCP server that failed to
connect at session start (ECONNREFUSED) is stale information: the game simply was not running. The
REST wrapper works the moment the game answers, with no reconnect. So:
1. When the user says the game is launched, loaded or running, run `bash tools/devbench-cli.sh wait 300 --ingame`
   (or `alive`) before anything else, and start the live checks yourself. Do not wait for them to paste console output.
2. Before asking the user to play-test a fix, write down the live checks you will run (for a quest or script
   fix: `quest <FormID>`, `inspect quests`, `call` or `exec` to read the property or stage the fix touches) and run them.
3. Never write "not verified in game" or "DevBench was down" in a report, release note or message to a third
   party unless a `wait` or `alive` after the user's launch also failed. A check you skipped is a gap in your work,
   not a limit of the tool.
4. When it does not answer, read the wrapper's diagnosis: which `runtime.json` supplied the port, whether a Skyrim
   process exists on this machine (none: the game is closed, or runs in a VM that needs `DEVBENCH_HOST`), and
   whether `skse64.log` says DevBench loaded and how old the log is (stale: the game was closed).

The wrapper retains `tool <name> '<json>'` for every registered tool and extension. Shortcuts
`gfx` and `dialogue` forward one JSON argument unchanged. Other tools continue through
`tool <name>` so existing guard routing remains intact. Run `tools` for the installed server's schemas;
local fork features are not necessarily present in a stock DLL. For example:

```bash
bash tools/devbench-cli.sh dialogue '{"action":"inspect"}'
bash tools/devbench-cli.sh gfx '{"op":"get","menu":"Dialogue Menu","path":"_root.DialogueMenu_mc.eMenuState"}'
```

`dialogue select` requires the snapshot returned by inspect and a zero-based list index. Keep
that snapshot explicit; `submitted` confirms invocation, not completed dialogue or gameplay.
`gfx` native calls require known argument types; a wrong type can crash the game.

## Game launch approval

The game starts only through the launch queue: Skyrim VR with `vr-headless --queue`, SE/AE with `skyrim-launch.py --queue`. Before every launch or restart you start, in any mode (normal, menu-only, headless, background, probe, smoke, E2E), ask approval for that specific launch and wait. Name the game, mode, desktop/focus impact and test profile/save; for each headless session ask which desktop, never reusing a prior choice. Approval of development, deployment, test plans or batches, resource exemptions, earlier launches and "continue" do not count; no launches inside test scripts. If work delays an approved launch, reconfirm just before it. Without approval, continue offline work.

A retry needs fresh approval, with one exception, a **safe retry**: rerun an approved run at once and report afterwards when it failed fast with no collateral damage (nothing left running, saves verified unchanged, swapped files restored, claims released), its cause is found and fixed, due diligence shows the rerun is safe, and it is the same run (game, runtime, mode, desktop, profile/save). One retry per diagnosed cause, within the same session (its desktop choice stands for that retry only); ask
again if the cause or state is unclear or anything material changed.

**Every launch goes through the shared launch queue** (`tools/shared_claims.py`), so two sessions, or a Skyrim and
an X4 session on one machine, never start a game over each other: `bash tools/vr-headless.sh run --desktop <choice>
--owner <your session name> --queue [--approved-at <when the user approved>]` on Skyrim VR, `python
tools/skyrim-launch.py run --owner <your session name> --queue [--test-file PATH]... [--game-file PATH]...` on SE/AE
(it starts skse64_loader.exe, or SkyrimSE.exe with `--vanilla`; the game window opens on the user's desktop and may
take focus, so say so when asking; DevBench answers on 8920). It waits its turn, claims both
shared slots for that owner, runs, and releases them afterwards (kept if restoration fails: until `off` succeeds on
VR, until `shared_claims.py restore --owner NAME` on SE/AE; the run then exits 3).
To reconfirm a delayed launch, add `--hold`: it stops at the turn with exit 10 and prints the exact next command.
After the user confirms, run the printed command (VR: `run --desktop <same> --owner <same>` plus `--park`/`--emu` if
used; SE/AE: `run --owner <same>`) within 30 minutes,
leaving out `--queue`, `--hold`, `--approved-at`, `--reason`, `--queue-timeout`, `--test-file` and `--game-file`: the
held turn already carries them. If the user declines, run the `if_declined` commands it printed (restore, then
release). A slot held by another owner is a live claim:
never clear it; `python tools/shared_claims.py status` shows who holds it, and `release-stale` frees one only when it
reports `quiet-releasable`. With a machine pin (one ledger for the whole machine), `run` and `launch` refuse without a
held turn. A user's own play session hands its turn to the game with `shared_claims.py bind-play --owner NAME --pid
GAME_PID`, which frees as soon as that game closes.
**A test's own launcher must list the files it will change** (user ruling 2026-12-08): `shared_claims.enqueue(...,
files=[absolute paths])`, or `files=[]` when it changes none or keeps its own journal (vr-headless does). The queue
refuses a test without the list, backs the files up when it grants the turn, and keeps the turn's slots until
`python tools/shared_claims.py restore --owner NAME` has run after the game closed: it puts the originals back and
keeps other sessions' edits to the same files. Run `seal --owner NAME` just before starting the game, after staging.
**Only what the test writes between its turn and the seal is undone:** an edit made before queueing is backed up as
the original, and one made while the game runs is kept as another session's. From the command line, stage after the
turn with `--queue --hold`; the seal warns about any listed file still unchanged.
Files the game itself rewrites during the run that must go back (SkyrimNet settings; never saves) are listed with
`game_files=[...]` / `--game-file PATH`: they are reset after exit, and the version the run left stays in the journal.
List only files the game rewrites: until the restore, agents' edits to them are refused (W-/S-GAME-FILE-HELD).
Drive DevBench through `python tools/devbench_own.py call ...
--pid <your game>` from any helper that could outlive its run, so it never acts on another session's game. It checks
only whose game it is, not the load, pause, menu or kill-move state: run `devbench-cli.sh safe` first before a write.

**Headless Skyrim VR (no headset): `bash tools/vr-headless.sh run --desktop <choice> --owner NAME --queue [--park]`.**
**Before every session ask the user: this desktop (`current`) or a private background desktop
(`background`)?** Wait for the answer; never reuse the last one. Neither choice may touch their
mouse, keyboard or window focus, and choosing this desktop does not authorise desktop input:
control the game through DevBench only. `run` owns the whole session: it points the game at
SteamVR's null driver (OpenComposite's `openvr_api.dll` swapped for SteamVR's; `--park` also sets
OpenComposite's SKSE plugins aside), starts SteamVR and the game, waits until DevBench answers for the
owned game at the main menu, then waits for exit and attempts restoration in `finally`. The launcher
checks the prepared journal and the same queue turn before starting SteamVR and before starting
Skyrim. Cleanup restores verified test publications and leaves independent edits live.
Default setup also backs up existing Devkit controls, sets `mouse_enabled 0` for the session and undoes that change on exit/failure, keeping other sessions' edits to the file. Launch refuses unsafe or missing recorded controls before spawning.
Detach it so you can keep working. An ownership or placement refusal keeps headless files and session evidence for inspection;
observed SteamVR also blocks restoration until the user closes it. `background` needs the user's Steam client already open (it stays
theirs); Steam is never owned or closed. End a session early with `bash tools/vr-headless.sh stop`
(from another shell): it quits only the owned game, and only when DevBench shows it running and
not loading, then attempts restoration under the same checks. A caller that wraps `run` must start it fully detached. `off` alone
undoes the test's changes (keeping other sessions' edits) only once no owned or observed runtime remains; it is safe to repeat after a crash;
`on`/`launch` remain for staging. Before the user plays, check the result itself (the game
folder's `openvr_api.dll` is the user's normal loader, null-driver forcing is off in SteamVR's
settings, the user's input plugin is present), not only that it matches the snapshot. **Valid only for pose-independent tests** -- scripts, records,
console, frame rate. Anything that depends on where the head and hands are (HIGGS, VRIK, PLANCK,
hand collision) needs the real headset. `emu on|off` (Steam closed) swaps in the official SkyrimVR
Devkit v2.0.1 driver (its hands track) once the user has fetched it (`tools/vr-emu-driver/README.md`:
pinned, hash-verified download, never shipped); prepare with `on` + `emu on`, then `run` adopts it.
Skyrim VR only (the null driver is OpenVR's). SE/AE needs no headset: `skyrim-launch.py` starts the normal game
through the queue, with the same file backup and restore, on the user's desktop.

**A headless run must not take over the user's desktop.** The user may be at the same computer: never
send keystrokes or mouse input to their desktop, and never bring a window to the foreground to drive
the game. Drive it through DevBench (REST/MCP) only. If a step seems to need window input or focus, stop
and ask the user first, every time; an earlier yes does not carry over to a new session.

**Port is deterministic per runtime: SE/AE `8920`, VR `8921`** (DevBench iterates if the port is busy
and writes the bound port to `Data/SKSE/Plugins/devbench/runtime.json`, which the wrapper reads).
Override with `DEVBENCH_PORT`. `DEVBENCH_RUNTIME_JSON` selects a runtime file explicitly
(e.g. a CrossOver bottle). Under **Mod Organizer 2 the file is written to `<overwrite>/SKSE/Plugins/devbench/runtime.json`**,
not to `Data/`: the wrapper finds it through `SKYRIM_MO2_OVERWRITE` in `skyrim-paths.env` (`DEVBENCH_PATHS_ENV`
points at another env file). The host is `127.0.0.1` unless `DEVBENCH_HOST` is set, for a game in a VM or a
bottle with its own address. Otherwise the wrapper also checks
`$LOCALAPPDATA/devbench/se/runtime.json` (`vr` for Skyrim VR) after the Data path. MCP clients can point at `http://127.0.0.1:<port>/mcp`; the REST path
the wrapper uses works any time the server is up, with no reconnect.

**Tools:** `ping` · `console` (exec/read) · `inspect` (`state|health|vm|scene|mods|player|inventory|
quests|effects|refs`) · `papyrus` (list/describe/**call**) · `menu` (list/describe/**accept**/open/close) ·
`game` (save/load/list) · `scenario` (timed steps with `waitFor`/`waitUntil`, not guessed sleeps) ·
`camera` · `record`/`replay`.

**Newer tools (from the DevBench 1.16–1.32 changelog, README and tool descriptions; this toolkit has not
exercised them against a live game).** `game` gained `loadLast` (fire-and-forget; reload the latest save), `advanceTime`
(1.17), `setTimeScale` / `getTimeScale` (1.22; scale 0.1..3.0, leased, refused with 409 while a
recording runs) · `wait` and `sleep` (1.16; step pacing, incl. in-game hours) · `input` (1.18-1.24;
actions `capabilities | status | down | up | tap | sequence | releaseAll` (the server's own list; `tap` with a key
name works, and `keyboard` is NOT an action): **synthetic input, mutating; keyboard input also supports SE/AE menus**
-- treat like `record`/`replay`; `releaseAll` frees every held key) · `camera orbit` (third person only; 501 on VR) · `inspect kind=extensions`
· `menu invoke` · since 1.29-1.32: `game getDifficulty`/`setDifficulty` (1.29), `inspect kind=draws` (a
frame breakdown a renderer plugin provides, 1.30), new tools `actor` (`playIdle`/`stopIdle`/`listIdles` on a
loaded NPC), `forms` (`find`/`describe`/`plugins`/`headParts`/`asset` over loaded forms) and `capture` (screenshot
through a capture provider; `burst`/`status`), `input vrTrackedSet reach` (all 1.31), and `game
getAlwaysActive`/`setAlwaysActive` (1.32). **Background windows (1.32):** `inspect kind=state` now reports
`windowFocused` and `alwaysActive` and adds a `warning` when the window is in the background with the engine's
`bAlwaysActive` off, the case where a game on a background desktop stops advancing. DevBench's `alwaysActive`
config key (default off) or `game setAlwaysActive` turns it on; untested here. **`scenario` now FAILS when an inner tool errors (since 1.16, #72)**; before that it
reported success, so a scenario that used to "pass" may now fail honestly -- read the step it names.
`devbench-bridge.exe` (stdio, shipped with DevBench) is the recommended MCP route for a session that must
survive game restarts; **register it under a server name containing `devbench`** (any case; `dev-bench`
works too), because the toolkit's MCP guard matches a server name containing devbench and would not see a
bridge named anything else.

**MCP on other agents.** Setup registers the `devbench` server in the project `.mcp.json`.
Agents that read a different configuration need a separate registration. Antigravity (agy) reads only `~/.gemini/config/mcp_config.json`: add `"devbench": {"url":
"http://127.0.0.1:<port>/mcp"}` under `mcpServers`, keeping the name `devbench` so the agy MCP guard
matches. Check it with `agy mcp list`, not by asking the agy model (its in-session list is unreliable).
agy connects to MCP servers at startup only: start or restart it after the game is up. The REST wrapper
needs none of this and works for every agent.

**Versions.** The toolkit's wrapper needs **1.11.0+** for `alive` (off-thread health since 1.12.0; older
builds fall back to a frame diff). Everything it documents (ports, `POST /api/tool/<tool>`,
`/api/health`, `/api/tools`, console exec/capture/read, 400/504 meanings) is unchanged in 1.32.0 per the
changelog and a diff of the README tool table against 1.28.0 (`console` and `papyrus` identical, `inspect
kind=health` unchanged, `kind=state` only gains fields); 1.32.0 (2026-10-25) is the newest release this was
read against; the one behaviour that did change is the Papyrus `call` rule below. **Keep the Address Library
for your runtime current before updating DevBench:** DevBench 1.19+ is built on CommonLibSSE-NG 8.3.0 and
needs a current Address Library. SE 1.5.97 uses `version-1-5-97-0.bin` and AE 1.6+ uses
`versionlib-<game version>.bin` (e.g. `versionlib-1-7-104-0.bin`), both from "Address Library for SKSE
Plugins" (Nexus 32444). VR uses "VR Address Library for SKSEVR" (`version-1-4-15-0.csv`).
The newest VR Address Library seen when this was written is **0.279.0**;
a stale Address Library is the usual reason an SKSE plugin fails to load.
**Console capture:** 1.19 fixed capture when the output buffer is empty (#96) and 1.24 changed how
console output is captured (#117). 1.28 (#130) makes `console exec` with `capture:true` return the
output itself as `lines` (plus `completed` and `lossPossible`); the wrapper uses that capture when the response
includes `completed`, falls back to sleep+read for older servers, and exits 3 on `completed:false` without reading another capture. `count:0` was common on older builds
and is no longer assumed normal -- many commands still print nothing, so verify by re-reading state.
1.24 also warns on unknown request keys; the wrapper sends only documented keys.

**Papyrus `call` changed in 1.25 (#118) -- omitted optional arguments.** Through 1.24 a short argument
list was padded with neutral values (`None`/`0`/`false`/`""`), which silently turned reference ops such as
`MoveTo`/`Disable`/`Kill` into no-ops. Since 1.25 an omitted trailing argument is filled from a table of
known vanilla/SKSE defaults (`PlaceAtMe` `aiCount=1`, `MoveTo` `abMatchRotation=true`, ...) and **any other
omitted argument refuses the call with 400 and nothing runs**. Pass every argument explicitly, or add
`"fillNeutral":true` (raw `tool papyrus`) to accept the old neutral padding; the answer lists every fill
under `filledArgs` and warns about any neutral guess. 1.28 also accepts `null` for `None` (object and array
parameters only; 400 otherwise, #129), resolves forms behind custom scripts such as a quest script (#128),
and a 504 now says whether the call was already dispatched (it may still run).
**Other changes since 1.24 that nothing here depends on:** `game setTimeScale` returns a terminal snapshot
with a `generation` and `state` and waits up to `waitMs` (default 2000); a request still ramping is an
answer, not a 504, unless `requireReached:true` (1.26+); `inspect` gained `lights`, per-hand `hands` data
and, on actor refs, alive/3D-loaded/attack-state/stamina (1.25-1.28); `camera` gained `frame` and
`camAngles` (1.25); synthetic keys carry an empty user event so menus receive them (1.28, #127); the `wait`
tool lets the engine advance the wait (1.29, #133; the wrapper paces with shell `sleep`, not this tool);
`record` samples poses inside a scenario run (1.30); the HMD drives VR replays (1.31).

**Your own SKSE plugin can add a DevBench tool** (`RegisterTool`, MIT API glue): the recipe, threading rule and
build gates are in `docs/skse-devbench-tools.md`.

**Check `alive` first, and believe it over `ping`.** Every tool call above runs *on the game's main
thread* and 504s after 5s if that thread is stuck — so tool calls fail in exactly the situation you
most need diagnosed. `GET /api/health` (DevBench **1.11.0+**, answered off-thread since **1.12.0**) is
the one endpoint that always replies; `alive` samples it twice and separates the four states that a
raw `ping` flattens into one: **running** · **paused/loading** (frame frozen, task queue draining —
not a hang) · **hung** (frame frozen *and* `pendingTasks` piling up while `lastTaskFrame` stalls) ·
**not in game** (`frame < 0`, no save loaded). It also prints the answering instance's
`pid`/`exe`/`vr`, so if you have two Skyrims open you catch a wrong-port misattach in one call instead
of chasing phantom results. On older DevBench the wrapper falls back to the legacy frame diff and says
so. MCP clients get the same signal as `inspect kind=health`.

**Live Skyrim VR with menus open.** Use DevBench REST first. Its `blockedBy` field reports open
menus. Check the exact operation, response, and resulting game state before asking the user to
unpause. The [verified REST workflow](../../../KNOWLEDGEBASE.md#devbench-with-menus-open) gives
examples for inspection, console commands, and Papyrus readback. Apply the same approach to other
live operations and honor the project's safety rules and actual tool refusals.

**Standing practice — automate the test, don't delegate it.** On any in-game problem, ask "how do I
test this myself instead of asking the user to?" Build a *parameterized* harness (a global Papyrus
function callable via `call`, logging to a file you read off disk) rather than a one-shot, so sweeping
a value or swapping a mechanism is another DevBench call — not another edit → recompile → user reload.
Reserve manual testing for the final confirmation gate. See kb/environment-and-guards.md for the hazards
(`game save` deadlock, paused-state semantics, heavy console commands) — read them before your first
live session.

## Wrapper conveniences (`tools/devbench-cli.sh`)

Everything below is wrapper-side; the exit codes of the existing commands (0 ok, 3 could not check) are unchanged.
Shapes were checked against the DevBench source (`blockedBy` is `[{name,hint}]`, `call` returns `returned` /
`returnedType`, `describe` returns `globalFunctions` / `memberFunctions` with `params:[{name,type}]` and `parent`,
`menu list` returns `openMenus`). Items marked jq need `jq` on PATH and say so when it is missing.

- **`wait [seconds=300] [--ingame]`** -- polls the off-thread `/api/health` every 3 s until DevBench answers. `--ingame`
  also requires `frame >= 0` and, when `inspect state` reports it, `playerLoaded` not false. Prints one line
  (`READY: ...` or `TIMEOUT: ... : <last reason>`), no JSON; exit 0 ready, 3 timeout. The standing user preference after
  "the game is loaded" is `devbench-cli.sh wait 300 --ingame` before any live check. Works on pre-1.11.0 servers via the
  main-thread `inspect state`.
- **`blockedBy` noise (jq)** -- every reply lists open menus as `blockedBy`, and always-open HUD menus (BTPS Menu,
  BTPS Ovelay Menu, CastingBar_Center/Left/Right, SkyParkour, TrueHUD, oxygenMeter2, HUD Menu) are permanent
  "blockers" that do not block anything. Printed JSON drops those entries (and the key when nothing is left); any other
  entry stays and is named once on stderr (`NOTE: blocked by non-HUD menu: ...`), because a real modal (a message
  box, a mod menu) is what makes `exec` and `call` stall. `DEVBENCH_HUD_MENUS="A,B,C"` replaces the list (empty strips
  nothing); `DEVBENCH_RAW=1` or `--raw` (before or after the command) on any command prints the reply untouched.
- **`exec "<cmd>" --lines`** (jq) prints only the captured console lines, one per line. **`call ... --value`** (jq)
  prints only `returned` as compact JSON (a string keeps its quotes; an error body prints as-is). Default output
  stays JSON.
- **`fps [seconds=5] [--gpu]`** -- two off-thread health samples `seconds` apart, `(frame2 - frame1) / elapsed`.
  Before sampling it lists open menus (jq); a non-HUD one (the Community Shaders menu or any mod menu) prints a
  warning, since the game can sit idle behind it and the number then measures nothing. A frozen frame counter prints
  its own warning (paused, loading or hung: run `alive`). `--gpu` adds `ioreg ... IOAccelerator` "Device
  Utilization %" on macOS and is silently skipped elsewhere. Exit 3 when no save is loaded.
- **`call` argument coercion (jq)** -- Papyrus `call` answers 400 "bad type/shape" for an integer where the function
  declares a `Float` (`SetAngle`, `MoveTo`). Before sending, the wrapper `describe`s the script (walking `parent` for
  inherited functions), then rewrites JSON numbers to the declared type (`0` becomes `0.0` for a Float; `3.0` becomes
  `3` for an Int) and prints one `NOTE: coerced ...` line. If describe fails or the function is not found, the
  arguments go out unchanged. On any 400 the server's `error` text is now printed on stderr as `  server: ...`.
  Pass every argument explicitly regardless (the 1.25 rule above).
- **`logmark` / `logdiff [--errors]`** -- `logmark` records the byte size of `Logs/Script/Papyrus.0.log` (found the
  way `tools/papyrus-triage.py` finds it via `skyrim_paths`; `DEVBENCH_PAPYRUS_LOG=<file>` or `PAPYRUS_LOG_DIR`
  override) in `.claude/diag/devbench/papyrus-mark` and prints it. `logdiff` prints everything written since;
  `--errors` keeps entries whose timestamped first line contains error or warning, with their stack continuation
  lines (a continuation line that merely mentions the word does not keep its entry). A shrunk log, a changed
  path or changed opening bytes (the mark hashes the first min(size, 256) bytes, so a log that was short when marked
  is still identified) is reported as "rotated or replaced" and the whole current log is shown.
  `DEVBENCH_DIAG_DIR` relocates the mark file. Mark, run
  the test, diff: this replaces tailing the log by hand. It only reads the log. **`--name X`** on both keeps a
  separate mark (`papyrus-mark.X`), so a listener and a tester never overwrite each other's mark (that clash made the
  2026-11-13 shrine test skip `logmark`). `logdiff --grep <ERE>` (case-insensitive, anywhere in the entry) and
  `--ref <0xID | Plugin:id>` (the 8-digit FormID as Papyrus prints it, `(3B015490)`) keep whole entries, stack lines
  included; they combine with `--errors` and with each other.

Added after the 2026-11-13 live shrine test, where each of these had to be scripted by hand (tests: mode `sim` in
`tests/mock_devbench.py`):

- **Plugin-relative forms everywhere `call` / `waitcall` take a form**: `{"form":"BSHeartland.esm:0012F7"}` (or
  `0012F7:BSHeartland.esm`) is turned into the runtime FormID from `inspect mods` (full plugin: index << 24 plus the
  low 24 bits; light plugin: `0xFE000000 | index << 12` plus the low 12 bits; a load index given in the ID is
  ignored). Unlike `Game.GetFormFromFile` this also works for a temporary reference in an unloaded cell.
  **`form <Plugin>:<id>`** prints the runtime ID. An unloaded plugin fails with `plugin not loaded: <name>`.
- **`coc <Cell> [--timeout 120]`** -- runs `coc`, then waits until there is no `Loading Menu`, the player's cell is the
  target and the frame counter advances; before the load visibly starts it waits at least 3 s, so the old cell (even
  the same one) is not taken as arrival. An exterior `coc` that lands in a neighbouring cell is accepted after 5
  settled seconds and says so. Exit 0 arrived, 3 timeout, 4 cell rejected by the console.
- **`cellcycle <CellA> <CellB> [--doors <refAtoB>,<refBtoA>] [--rounds 10] [--settle 3] [--timeout 40] [--log F]`** --
  a crash-reproduction loop: round-trips the player between two cells until the first failure, checking `alive` after
  each entry (after `--settle` seconds). Without `--doors` each entry is a `coc`; with `--doors` the player activates
  the door, as walking through it does, and it waits for arrival (no `Loading Menu`, player in the cell, frame
  advancing). Turns god mode on only if it was off and turns it back, also on Ctrl-C. A `coc` that lands in a
  neighbouring exterior cell counts as not there. `--log` must name a NEW file. The game counts as stopped only after
  `alive` has not said RUNNING for 15 s (`DEVBENCH_CELLCYCLE_GRACE`), so a load screen or short pause is ridden out.
  Exit 0 every entry ok, 1 the game stopped (crash, hang or a pause left open; then `tools/crash-triage.py`), 2 the
  player did not reach the cell, 4 a bad door ref (unresolved, rejected by DevBench, or refusing activation).
  **A crash seen only with `coc` is not proof of a mod fault:** `coc` runs the cell change on a job thread while the
  main thread draws; on 2026-11-25 five of five `coc` loops crashed and 40 of 40 door round trips did not. Confirm
  with `--doors` before blaming a mod.
- **`goto <0xREF | Plugin:id> [--dist 150] [--z 20] [--if-unloaded] [--timeout 30]`** -- never `exec "player.moveto
  <ref>"` onto a solid activator: it puts the player inside the ref's collision (trapped in a LOTD runestone,
  2026-11-13). `goto` moves the player `--dist` units in front of the ref along its `GetAngleZ`, `--z` up, turns the
  player to face it and waits for its 3D. `--if-unloaded` does nothing when the 3D is already loaded (`Activate` works
  from across the cell). A reference not in memory (temporary, cell unloaded) exits 4 with "coc to its cell first".
- **`waitcall <Script> <Function> [args] [self] --equals <json> [--timeout 15] [--every 1]`** -- repeats the call until
  `returned` equals `--equals` (compact JSON; a string needs its quotes). A script's result can land seconds after the
  trigger (a blessing cast then `AddSpell`): a fixed 3 s sleep gave false failures on 2026-11-13. Exit 0 matched,
  3 timeout (prints the last value), otherwise the call's own error code.
- **`msgbox [--wait N] [--answer <label | index>]`** -- prints the open message box as `{bodyText, buttons}`; `--wait`
  polls up to N s for one; `--answer` clicks a button by case-insensitive label or by index, then prints `ANSWERED:`
  and any box that opened next (`NEXT BOX:`). Exit 3 no box, 4 no such button (nothing clicked).
- **`inspect <kind> [key=value | {json}]... [--grep <text>]`** -- extra arguments are merged into the request
  (`formType=Actor radius=800 limit=50 filter=...`; numbers and true/false/null stay unquoted, a JSON object is
  merged as-is), so the server-side `filter` is passed through. `--grep` (jq) is a client-side, case-insensitive
  substring filter over each ref's `formType`, `name`, `editorId`, `model` and `base`; the reply keeps `count` as the
  server's and gains `grep: {text, matched, of}`. `--grep` only sees the page the server returned (default limit
  100), so prefer the server-side `filter=<text>` (user's DevBench fork, commit cea84b9 and later: case-insensitive
  over base editorId/name, model path and the ref's editorId/name, applied before the limit; measured 2026-11-12:
  `filter=door` 34 of 5,582 refs where `--grep door` matched 0 of the first 100).
- **`wait --ingame`** prints a progress line every 15 s on stderr and names the reason (`at the Main Menu: no save
  loaded yet`, `loading a save`), so a wait at the Main Menu is visible instead of silent.
- **Fork-only fields** (commit cea84b9 and later): `inspect player`/`state` carry `godMode` (null on VR);
  `state`, `health` and `/api/health` carry `menusOpen`, `hudMenus` and `modalOpen`; `blockedBy` is computed from
  the menu flags captured at open, so always-open HUD overlays no longer appear in it. A stock DevBench build has none
  of these.

## bench-vr — frame rate before and after a change

```bash
python tools/bench-vr.py run --label before --coc RiverwoodSleepingGiantInn --coc WhiterunOrigin
# make the change, restart the game, return to the same point, then:
python tools/bench-vr.py run --label after  --coc RiverwoodSleepingGiantInn --coc WhiterunOrigin
python tools/bench-vr.py compare <before.json> <after.json>
```

It pins timescale 0, one game hour, one forced weather and god mode, travels to each location, and
derives fps from the off-thread `/api/health` frame counter (a stall shows as ~0 fps, not a gap).
**Window 1 at each location is discarded**; windows 2+ are pooled. God mode, timescale and game hour
are put back even when the run fails (anything it could not restore is printed with its command);
god mode is toggled back only if its `tgm` went through. The forced weather is not put back, so measure where
reverting is easy, and neither is the player's location: the run prints `LEFT AS IS (by design)` with the start
and end cell -- reload the save to return. `compare` refuses two runs taken under
different conditions. Results go to `.claude/backups/bench-vr/`. Default location: one vanilla
`coc WhiterunOrigin`. Trust a number only when nothing caps it: a refresh cap (a headset's frame
synthesis or a fixed-rate mode) makes every location read the same value, and then any change
"reproduces" it -- an interior reading above the exteriors is what shows nothing is capping.

**Cautions, each one measured on a live game:**
- **Never `coc` into the cell the player is already in.** Re-entering it re-fires its Story Manager
  checks, which crashed the game. bench-vr skips that location's travel and measures it in place.
- **Toggling shader-framework features live is not free.** Turning Light Limit Fix OFF at runtime hung
  the GPU (driver reset, game aborted). Disabling many features at once collapsed rendering to ~0.5 fps
  until they were re-enabled. One change per launch, measured before and after, is the safe way.
