# Installing the optional tools

This fork has no self-updater. It incorporates upstream changes through Git merges.

None of the modding tools are bundled — install only the ones you need. Per tool: what it is, how to acquire it, and a quick verify.

**ToolkitProbe** is a toolkit-owned optional SKSE extension, distributed as a separate mod archive with source and build provenance. Requires DevBench 1.35 or newer; newer compatible versions are accepted. Install through the mod manager or an authorized `mod-install` dry-run/apply workflow, never through the diagnostic CLI. See [What's here](whats-here.md); native acceptance is pending.

**House Carl 2.1.2** is an optional record/query backend with a shared Claude/Codex gateway, Wrye-managed
or MO2-profile inputs, and verified staged plugin edits. Setup, pinned archive hash, prerequisites and
capability limits: [House Carl integration](housecarl.md). Start with `python tools/housecarl.py --help`.

**Every install here is ONE exact version — the one this toolkit was tested with — and every one can be verified** (user ruling, v4: not older, not newer). Packages install from a lock or an exact pin; downloads are checked against the SHA-256 in [Pinned downloads](#pinned-downloads) before you unpack them. If a hash does not match, stop: you have a different file than the one that was tested.

Install them into the `tools/` folder in your game directory; the setup prompt walks through this. See the [xeditlib](https://github.com/kxgcayh/xeditlib) repo for XEditLib setup. NifSkope and Blender (used for NIF render-verification and mesh repair) are large external GUI apps installed separately, not bundled.

- **xeditlib** — Node.js wrapper around XEditLib.dll / libXEditLib.dylib for programmatic ESP/ESM read/write.
  - Acquire, **pinned and integrity-checked**: run `npm ci --ignore-scripts --no-audit --no-fund` **from the toolkit
    root** to install `koffi 2.15.1` from `package-lock.json`, then run `python3 tools/xeditlib/fetch.py`. This
    downloads xeditlib v1.1.0 = commit `96326630099662f14578d273d40b7d9cf7220277` from
    `https://github.com/kxgcayh/xeditlib`, verifies its pinned per-file SHA-256 manifest in memory, and installs the
    16 package files atomically into `tools/xeditlib/lib/` with metadata in `fetched.json`. No GitHub account or SSH
    key is needed. `--ignore-scripts` is safe because koffi ships prebuilt binaries. MEASURED 2026-10-06: in a copy of
    the toolkit root, with SSH disabled and an empty npm cache, `npm ci` installed both, both load, and a following
    plain install at the root kept them. It bundles `libXEditLib.dylib` (SHA-256
    `373547cd0f18173607b01e65ab287096985a0938422bcdf1a7609b6ea8b4f36a`), a native macOS arm64 build (Free Pascal
    3.2.2, macOS 11+, links system zlib) from `https://github.com/kxgcayh/xedit-lib` branch `macos-arm64` commit
    `df2f8773c67a11b49b9d83fd0fd80067832ced6d`. They are optional because on Linux (the devcontainer, CI) npm skips
    it; Intel Macs / x64 node under Rosetta (dylib is arm64 only) and Linux (no .so) are not supported. Scripts
    resolve xelib via `tools/xelib/load.js`, which checks `XEDITLIB_JS`, `tools/xeditlib/lib/xelib.js`, and
    `require('xeditlib')`, and resolves koffi by upward lookup to the root `node_modules/koffi`. The bundled
    `XEditLib.dll`, `libXEditLib.dylib` and `*.Hardcoded.dat` load relative to the package folder, so the scripts are
    cwd-independent once installed. Known differences from the Windows DLL are in the xeditlib README.
  - **Platform paths and registry**: On Windows, XEditLib loads in `gmSSE` mode (game mode 4) even on VR, so it reads
    the game path from the **SSE** registry key. If
    `HKLM\SOFTWARE\WOW6432Node\Bethesda Softworks\Skyrim Special Edition` is missing (common on a VR-only install),
    ESP loads fail. Create it from an **admin** terminal:
    `reg add "HKLM\SOFTWARE\WOW6432Node\Bethesda Softworks\Skyrim Special Edition" /v "Installed Path" /t REG_SZ /d "<GAME_DIR>\" /f`.
    On macOS, no registry or CrossOver is required; the game path is supplied by `GAME_ROOT` or `skyrim-paths.env`.
    Not yet tested: a full modded load order; MO2 has no virtual Data folder on macOS, so the plugins must be in the
    Data folder skyrim-winner reads (GAME_ROOT) and listed in the plugins.txt it reads (PLUGINS_TXT or
    skyrim-paths.env).
  - Verify: run `python3 tools/xeditlib/fetch.py --check` (exits 0, verifies 16 package files against pinned
    manifest), and `bash tools/skyrim-winner.sh chain <formid>` exits 0 and prints a WINNER line. MEASURED 2026-11-11
    on macOS arm64: `npm ci --ignore-scripts` installs koffi 2.15.1; `python3 tools/xeditlib/fetch.py` fetched and
    verified 16 package files into `tools/xeditlib/lib/` (commit 9632663); `fetch.py --check` exited 0;
    `tools/skyrim-winner.sh chain 0000000A` resolved WINNER: Update.esm with no CrossOver.
- **Champollion** — decompiles Papyrus `.pex` → `.psc`. Built from source from the fork <https://github.com/kxgcayh/Champollion> (Orvid/Champollion v1.3.2 plus a Windows/macOS/Linux build; the installed command is lowercase `champollion`), pinned to commit `c527ee708097707d188b8256b3fcaa83f99b50f0`.
  - Needs Git, CMake 3.15+, a C++20 compiler and vcpkg with `VCPKG_ROOT` set (the fork's README, *Requirements*). These are system software: the user installs them.
  - Acquire: `git clone --branch main https://github.com/kxgcayh/Champollion.git`, then
    `git -C Champollion checkout c527ee708097707d188b8256b3fcaa83f99b50f0`, then from that folder
    `cmake -B build -DCMAKE_BUILD_TYPE=Release`, `cmake --build build --config Release`,
    `cmake --install build --config Release --prefix ~/.local` (PowerShell: `--prefix "$HOME\.local"`). This puts
    `champollion` in `~/.local/bin`, which must be on `PATH`. vcpkg builds Boost and fmt on the first build.
  - Verify: `champollion --version` prints `Champollion PEX decompiler v1.3.2`. MEASURED 2026-11-04 on macOS (native arm64 build, no CrossOver).
  - A folder argument decompiles every `.pex` in it, with or without `-r`/`-t`: the fork's `c527ee7` fixes upstream's `main.cpp` loop, which passed the folder instead of each file ("N files failed to decompile", exit 0). MEASURED 2026-11-17: 14,026 vanilla scripts, output byte-identical to `-r`.
- **Caprica** — compiles Papyrus `.psc` → `.pex`. Built from source from the fork <https://github.com/kxgcayh/Caprica> (Orvid/Caprica master, banner v0.3.0, plus a Windows/macOS/Linux build; the installed command is lowercase `caprica`), pinned to commit `d8f70641a38697e1c0d89a404d40c0bcdb75afa7`.
  - Needs Git, CMake 3.15+, a C++23 compiler (Linux: Clang 17+ with libstdc++ 13+; GCC cannot build it) and vcpkg with `VCPKG_ROOT` set (the fork's README, *Build and install from source*). These are system software: the user installs them.
  - Acquire: `git clone --branch main https://github.com/kxgcayh/Caprica.git`, then
    `git -C Caprica checkout d8f70641a38697e1c0d89a404d40c0bcdb75afa7`, then from that folder
    `cmake -B build -DCMAKE_BUILD_TYPE=Release` (Linux: add `-DCMAKE_CXX_COMPILER=clang++`),
    `cmake --build build --config Release`, `cmake --install build --config Release --prefix ~/.local` (PowerShell:
    `--prefix "$HOME\.local"`). This puts `caprica` in `~/.local/bin`, which must be on `PATH`. vcpkg builds Boost,
    fmt and pugixml on the first build.
  - Verify: `caprica --help` prints `Caprica Papyrus Compiler v0.3.0` (there is no `--version`). MEASURED 2026-11-04 on macOS (native arm64): a one-function script compiled to a valid `.pex` (magic `fa57c0de`, version 3.2, exit 0), no CrossOver.
- **Spriggit** — ESP ↔ YAML/JSON serialization.
  - Acquire, **pinned to 0.41.0** (the version every serialize/deserialize command here was tested against; needs the **.NET 10 SDK**, the toolkit's single .NET requirement: the optional House Carl gateway runs on the runtime that SDK includes): `dotnet tool restore` from the toolkit root (installs exactly the version in `.config/dotnet-tools.json`, also 0.41.0, as a local tool you run as `dotnet tool run spriggit`) or `dotnet tool install --global Spriggit.CLI --version 0.41.0`. Either works with everything here: `tools/spriggit-cli.sh`, the ESP guard `tools/esp-verify-wrapper.sh` and `tools/toolchain-check.sh` use a global `spriggit` when one is on PATH and fall back to the local tool otherwise. **Never install it unpinned**: you get whatever is newest, not what was tested. 0.41.0 ships only a `net10.0` tool, so on an SDK-9 machine it starts, prints a version, and cannot serialize. `bash tools/toolchain-check.sh` reports DEGRADED when the installed version differs from the pin (older or newer) or its target SDK is missing.
  - The first round trip of an ESP another tool wrote is **not byte-stable** (on 0.40 and 0.41 alike): deserializing unchanged YAML gives an ESP of the same size whose records can come out in a different order; after that the output is a fixed point. To prove a round trip lossless, re-serialize and compare the YAML.
  - Still pass the version `spriggit --version` prints as `--PackageVersion`, never a hardcoded one.
  - For deeply-nested output paths that trip `UnauthorizedAccessException`, call `tools/spriggit-cli.sh` (same args; it runs in a shallow workspace and copies the result back).
  - Verify: `spriggit --help`.
  - **macOS and Linux: the pinned fork.** The stock CLI cannot serialize on macOS (`docs/macos-crossover.md`). Run `python3 tools/spriggit-fork/fetch.py`. It fetches `kxgcayh/Spriggit` commit `90e6fc550e2f04b6a424c70ce57d9ad713da3255` with git, refuses to build unless `HEAD` equals that pin, and publishes a self-contained CLI into `tools/spriggit-fork/bin/` (needs Git and the .NET 10 SDK; never shipped). `tools/spriggit-cli.sh` uses it ahead of any `spriggit` on PATH. Verify with `python3 tools/spriggit-fork/fetch.py --check`, which checks the pin and the binary's SHA-256 without network access. Its `--version` prints the fork's version, so still pass `--PackageVersion 0.41.0`. MEASURED 2026-11-11 on macOS arm64: build OK, `--check` exit 0, fixture round trip through the wrapper byte-identical.
- **AutoMod CLI** — NIF / BSA / audio / MCM / ESP one-liners.
  - Acquire, **pinned to the tested tag**: `git clone --branch v1.11.2-native.1 https://github.com/kxgcayh/spookys-automod-toolkit tools/automod` (v1.11.2-native.1 = commit `70da6dd8ca26c15ff3d6d43eefcf65a856af6b52`). This is the toolkit's fork of [SpookyPirate's AutoMod](https://github.com/SpookyPirate/spookys-automod-toolkit) v1.11.2: it adds a native nif-tool (`native/nif-tool`, Rust) and runs `papyrus` with native Caprica, Champollion or russo-2025 builds on macOS and Linux. A clone of upstream that an older toolkit told you to make is fine: `--rebuild` fetches the pinned tag from the fork's URL and leaves your remotes alone.
  - Build: `bash tools/automod-cli.sh --rebuild`. Needs only the **.NET 10 SDK** (the single .NET requirement of the core tools) and, the first time, internet for the NuGet restore. The wrapper does four things, so you don't have to:
    0. puts the clone on the tested commit `70da6dd`: a clean clone at any other commit (e.g. one an older toolkit told you to clone unpinned) is checked out to it, fetching the tag if needed; a clone with **your own changes is never touched** -- the wrapper stops and tells you to commit or stash them first. The same goes for a detached commit of your own that no branch or tag holds (it tells you how to give it a branch). Its own one-line patch (step 2) is undone before moving, so it never blocks the move;
    1. writes `tools/automod/global.json` selecting SDK 10 (`{ "sdk": { "version": "10.0.100", "rollForward": "latestFeature" } }`), replacing the `8.0.100` pin older toolkits told you to create;
    2. retargets the clone from net8.0 to net10.0 — a one-line **local patch** of upstream's `Directory.Build.props` (`git -C tools/automod diff` shows it). Retargeting, not roll-forward: a net8.0 build does not start on a machine with only .NET 10 unless `DOTNET_ROLL_FORWARD=Major` is set on every launch;
    3. builds the **Cli project only** (the WPF `Setup` project targets `net8.0-windows` — never build it headless). The built artifact is `src/SpookysAutomod.Cli/bin/Release/net10.0/spookys-automod.dll`, and `toolkit-built-from.txt` beside it records the commit it was built from. `bash tools/automod-cli.sh --built` (and `tools/toolchain-check.sh`) compares that with the pin, and reads DEGRADED for a build made with local changes or a DLL replaced after its last `--rebuild`.
  - Upgrading from a toolkit that built AutoMod for net8.0: the wrapper refuses the old build and tells you to run `--rebuild`; no clean is needed. Move a placed `bsarch.exe` from `bin/Release/net8.0/tools/bsarch/` to `bin/Release/net10.0/tools/bsarch/` (`archive create`/`extract` need it).
  - Run via the wrapper: `bash tools/automod-cli.sh <module> <command> --json`. Never `dotnet build` it yourself: that skips the commit check and the retarget.
  - `archive` module on **macOS and Linux**: `create`, `extract` and everything built on them run BSArch, a Windows
    program. Build the native stand-in once with `python3 tools/bsarch-native/build.py` (needs git, cmake, a C++20
    compiler and a static lz4: `brew install lz4`; pinned commits, never shipped; `tools/bsarch-native/README.md`).
    The wrapper then copies it to the path AutoMod starts BSArch from, after `--rebuild` and before each run, and
    never replaces a `bsarch.exe` it did not install. `bash tools/automod-cli.sh archive status --json` shows the path
    in use. On Windows use the real `bsarch.exe` from *Pinned downloads* below.
  - `nif` module: `nif info` is AutoMod's own code. `list-textures`, `replace-textures`, `list-strings`,
    `rename-strings`, `shader-info`, `fix-eyes`, `verify` and `restore` start nif-tool.
    - **macOS and Linux**: `--rebuild` builds the fork's native nif-tool with Rust (`cargo`; install from
      https://rustup.rs) and installs it as `tools/automod/tools/nif-tool/nif-tool`, which AutoMod prefers there. No Rust:
      `--rebuild` says so and builds the rest, and those commands print a note. Same flags and output as the
      Windows nif-tool (MEASURED 2026-11-17: byte-identical on 22,047 vanilla and 2,839 mod NIFs); one deliberate
      difference: a string table holding invalid UTF-8 (6 vanilla meshes) passes `verify` and keeps its bytes on a
      write, where the Windows build fails it and writes U+FFFD over them. No Wine.
    - **Windows**: `nif-tool.exe` is not in git: it ships in upstream's release zip
      `spookys-automod-toolkit-v1.11.2.zip` (SHA-256 `2e7848961785eedda3702851d477d878cf01e98a61710ca50fe8b0aafcb28bef`)
      as `tools/nif-tool/nif-tool.exe` (SHA-256 `880e8c86506f34818dd8d88c557989e3610a871dc605ee6939cb0244a00a9906`).
      Extract it to `tools/automod/tools/nif-tool/nif-tool.exe`.
  - `papyrus` module on **macOS and Linux**: `compile` uses `caprica` (tools folder, then PATH; the pinned fork under
    *Pinned downloads*), else russo-2025's native build (`papyrus download` fetches `papyrus-compiler-macos.tar.gz` /
    `-ubuntu.tar.gz`); `decompile` uses `champollion` on PATH. Caprica needs `TESV_Papyrus_Flags.flg` (Creation Kit):
    AutoMod finds it in `tools/automod/skyrim-script-headers/` or in a `--headers` folder. `papyrus setup-headers`
    cannot auto-detect the game off Windows: pass `--skyrim-path`.
  - `audio wav-to-xwm` is Windows-only (Microsoft's `xWMAEncode.exe`); ffmpeg's WMAv2 encoder does not produce
    playable xWMA (MEASURED 2026-11-17).
  - Verify: `bash tools/automod-cli.sh esp --help --json`.
- **PyFFI** — LE-format NiTriShape geometry edits.
  - **Works on any modern Python (verified through 3.14) as long as `setuptools` is installed in that same
    environment** — no dedicated Python 3.10 needed. PyFFI 2.2.3's real (and only) Python-version blocker is a single
    unconditional `from distutils.cmd import Command` in `pyffi/utils/__init__.py` (used only by an unused,
    `# pragma: no cover` doc-building helper class) — `distutils` was removed from the stdlib in Python 3.12 (PEP
    632). Installing setuptools beside it fixes it: setuptools ships its own vendored `distutils` plus a compatibility
    shim that transparently satisfies that import, which is the officially-sanctioned PEP 632 migration path, not a
    fragile workaround. Confirmed end-to-end on Python 3.14.6: imported cleanly, read a real 735-block Skyrim skeleton
    NIF spanning ~15 block types (NiNode, several bhk\* physics types, controllers, etc.), modified it, wrote it back
    out, and re-read the result — all clean. The upstream [niftools/pyffi](https://github.com/niftools/pyffi) repo
    itself has had no real commits since **January 2020** (only a stray dependabot branch since), so this is the
    practical path forward rather than expecting an upstream fix there.
  - Acquire, **pinned and hash-locked** (PyFFI 2.2.3 + setuptools 84.0.0, plus lz4 4.4.5 for `scripts/read-save.py`),
    with the Python you will run it from, from the toolkit root:
    `python -m pip install --only-binary=:all: --require-hashes -r tools/requirements-tools.lock`. pip refuses any
    file whose hash is not in the lock. MEASURED 2026-10-05: installs into fresh venvs on Python 3.10.10 and 3.12.10,
    and on both PyFFI reads a real NIF and lz4 decompresses a real save.
  - The `time.clock = time.perf_counter` monkey-patch (recipe: the `skyrim-nif` skill) is still required (`time.clock` was removed in Python 3.8 — the only OTHER Python-version issue, also the only one ever reported upstream, still open/unfixed as [GitHub issue #80](https://github.com/niftools/pyffi/issues/80)).
  - Verify with that same interpreter: `python -c "import pyffi; print(pyffi.__version__)"`.
- **PyNifly** — SSE BSTriShape read/write + animation/controller authoring + the independent parse gate.
  - Acquire: download `io_scene_nifly.zip` of release **V27.2.0** (see [Pinned downloads](#pinned-downloads)), check
    its SHA-256, and extract it into `tools/pynifly/` so the prebuilt DLL lands at
    `tools/pynifly/io_scene_nifly/NiflyDLL.dll` (the version this was verified with: 27.2.0; the zip also contains
    `io_scene_nifly/pyn/NiflyDLL.dll`, and that copy is never loaded). One PyNifly version for the library and the
    Blender add-on: 29.1.0 failed re-validation (2026-10-06) because its Blender add-on strips effect shaders on a
    round trip when the texture is not beside the NIF. No build step. (A `git clone` of the repo does NOT contain the
    compiled DLL — it only ships in the release zip.)
  - Verify: `python -c "import sys; sys.path.insert(0,'tools/pynifly/io_scene_nifly'); from pyn import pynifly"` (it loads the DLL on import (27.2.0 and later; `NifFile.Load` is a no-op)).
- **Blender (headless)** — NIF mesh repair + render-to-PNG verification.
  - Acquire: Blender **4.2.9 LTS** (`blender-4.2.9-windows-x64.zip`, see [Pinned downloads](#pinned-downloads)) — check its SHA-256, then install the PyNifly Blender add-on: the **same** 27.2.0 `io_scene_nifly.zip` as PyNifly above.
  - Verify: `blender --background --version`.
- **NifSkope** — independent visual NIF render gate (GUI).
  - Acquire: **NifSkope v2.0.dev9** from the maintained hexabits fork (`NifSkope_2_0_2023-09-29-x64.7z`, see [Pinned downloads](#pinned-downloads)); check its SHA-256. The original niftools repo stopped at v2.0.dev7 (2017); dev9 is the build this toolkit was tested with.
  - Verify: launch it and open any NIF.
- **ReSaver CLI** — headless `.ess` save parse / cross-reference / clean / changeform-level diagnostics.
  - Acquire: ReSaver **6.0.643** (FallrimTools, Nexus mod 5031, file `Resaver 6.0.643-5031-6-0-643-1694115572.7z`; see [Pinned downloads](#pinned-downloads)): drop `ReSaver.jar` plus its `lib/` folder into `tools/resaver-cli/` and compare `ReSaver.jar`'s SHA-256 with the table. Needs JDK 17+ (JDK 21 LTS recommended, the same JDK 21.0.12 the devcontainer uses; a manual step, for you to run -- an agent may not install this: `winget install --id Microsoft.OpenJDK.21 --exact --version 21.0.12.8 --no-upgrade`). The wrapper auto-compiles its small driver on first run.
  - The read/diagnostic ops layer a small **analysis overlay** (modified ReSaver source, Apache-2.0 — see `tools/resaver-cli/analysis-overlay/NOTICE.md`) in front of your jar for extra changeform parse coverage; write ops always run the STOCK jar (corruption safety), and if the overlay can't compile against your ReSaver version the wrapper falls back to stock parsing automatically.
  - Verify: `bash tools/resaver-cli.sh info <save.ess>` prints JSON.
- **ReSaver Plus** (optional, Windows only) — a second, native ReSaver backend for the same `tools/resaver-cli.sh` operations plus `writer-scan`. **Java above stays the default**; this one is opt-in (`RESAVER_BACKEND=native`, or the word `native` in `tools/resaver-plus/backend`), and the selected backend failing never falls back to the other.
  - Acquire: nothing is downloaded by hand and no binary ships. `python tools/resaver-plus/build.py` fetches [Tonycubed2/ResaverPP](https://github.com/Tonycubed2/ResaverPP) **51** at commit `098eb8c1c3a23552c7662a2083f4aca9a2ff41f4`, applies the toolkit's 10 patches and 16 additions, checks every changed file against `tools/resaver-plus/SOURCE-SHA256`, builds the CLI and tests with the GUI off, and installs into `tools/resaver-plus/build/` only if all seven tests pass. Needs git and Visual Studio 2022 Build Tools with *Desktop development with C++* (MSVC, a Windows SDK, the bundled CMake 3.21+): a manual step, for you to run -- an agent may not install this: `winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --version 17.14.39 --no-upgrade`, then add that workload in the Visual Studio Installer. Tested with Build Tools 17.14.39, MSVC 19.44.35228 (toolset 14.44.35207), CMake 3.31.6-msvc6, Windows SDK 10.0.26100.0; `setup.sh` reports what it finds against these.
  - Verify: `bash tools/resaver-cli.sh verify-native` (BUILD-INFO.json and the executable's SHA-256), then `RESAVER_BACKEND=native bash tools/resaver-cli.sh info <save.ess>` prints JSON. Apache-2.0 notices and limits: `tools/resaver-plus/NOTICE.md` and `README.md`.
- **cosave-info** — READ-ONLY structural survey of an SKSE `.skse` co-save (which mods stashed co-save data + how much — the mod-state landscape the `.ess` never exposes). No install beyond Python 3.
  - Verify: `bash tools/cosave-cli.sh <SaveN_...>.skse` prints JSON (the `.skse` sits next to its `.ess`).
- **7-Zip** — reads mod archives (`.7z`, `.zip`, `.rar`) for `tools/archive-triage.py`.
  - Acquire: **7-Zip 26.00** (see [Pinned downloads](#pinned-downloads)) and check its SHA-256 before running it. Windows: the x64 installer `7z2600-x64.exe` (the default install puts `7z.exe` in `C:\Program Files\7-Zip\`). Linux: `7z2600-linux-x64.tar.xz`, whose console program is `7zz`; put it on `PATH`. 7-Zip is a program you install yourself -- an agent may not install it.
  - The tools look for it in this order: `$SEVENZIP` (a full path; when it is set and wrong, nothing else is tried), then `7z`, `7zz` or `7za` on `PATH`, then `7-Zip\7z.exe` under Program Files.
  - Verify: `7z` (or `7zz`) with no arguments prints `7-Zip 26.00` on its first line.
- **nexusmods-surfer** — reads nexusmods.com pages (description, requirements, files, changelogs, permissions, posts, bug reports) as JSON, past the Cloudflare check that makes WebFetch/WebSearch return 403. It also downloads files, reads forum topics and messages, and fills mod pages you own (dry run unless `--save`). Complements `tools/nexus.sh`: the API has no comments, bug reports or permissions.
  - **Private repository** (`git@github.com:kxgcayh/nexusmods-surfer.git`): access is granted per person. Contact the toolkit maintainer (GitHub: kxgcayh) to be added, and have an SSH key on your GitHub account.
  - Acquire, pinned to commit `621395e7c5d15330c03726aa81b9dd19e5fa7656`: `bash setup.sh --with-surfer` (clones into `tools/nexusmods-surfer/`, gitignored, and leaves local branch `main` at the pin, tracking `origin/main`; a clone that fails says why and setup exits 1).
  - Update to a newer pin: re-run `bash setup.sh --with-surfer`. It fetches and moves `main` to the pin only when that
    loses nothing; it refuses (exit 1, nothing moved) on uncommitted changes to tracked files, on commits on local
    `main` that are not on `origin/main`, and on a detached HEAD holding commits no pushed branch has. Your other
    branches, `node_modules/` and `.auth/` are kept. Run `npm ci` afterwards if `package-lock.json` changed.
  - Then, from `tools/nexusmods-surfer/`: `npm ci`, then `npm run auth` (interactive: sign in and pass the Cloudflare check in the Brave window it opens, leave the window open and press Enter in the terminal; the session is saved to `.auth/brave.json`). Needs the toolkit's Node 24, Brave for `auth`, and Lightpanda for the other commands (`brew install lightpanda`).
  - Use, from `tools/nexusmods-surfer/` `npm run desc|files|logs|perms|posts|bugs|reqs -- <mod URL>`, each printing JSON. No window opens: `desc`, `files` and `logs` ask the Nexus API first (key: see *Nexus API key* below), the rest use headless Lightpanda with the saved session. `BROWSER=brave` uses Brave instead, which opens a window for a few seconds; without a display (the devcontainer, CI), prefix that with `xvfb-run`. All commands: the surfer's own `README.md`.
  - Verify: `npm run perms -- https://www.nexusmods.com/skyrimspecialedition/mods/196870` prints JSON.
- **`tools/nexus.sh`** — built-in Nexus API helper (no install). Needs your Nexus key (see *Nexus API key* below).
  - Verify: `bash tools/nexus.sh mod <id>` prints a mod's name/version.
  - Also: `find "<name>"`, `page <id> --since <version>`, `contents <id>` (skill `mod-update-check`). Any failure prints `RESULT: COULD-NOT-CHECK` and exits 3.
  - Download: `files <id>` lists every file with its file id; `download <id> <file_id> <file or folder>` saves one file (into a folder: under its Nexus file name), refuses to overwrite, checks the size against Nexus and prints the SHA-256. The API gives download links to **Premium accounts only** (otherwise HTTP 403: download on the site). The signed mirror URLs are never printed. It writes nowhere else: no `.meta`, nothing into a mod manager's downloads folder unless you name that folder.

## Pinned downloads

The exact files this toolkit was tested with. **Check the SHA-256 before you unpack anything**: in Git Bash
`sha256sum <file>`, in PowerShell `Get-FileHash <file> -Algorithm SHA256` (it prints upper case; compare
ignoring case). A different hash means a different file than the one tested — do not use it.

| Tool | Version | File | SHA-256 | From |
|---|---|---|---|---|
| PyNifly | 27.2.0 | `io_scene_nifly.zip` | `920a17c8c4001c4f2a12eff85aad8e54fd19ebcf7e828624733f1fb2bba972da` | <https://github.com/BadDogSkyrim/PyNifly/releases/download/V27.2.0/io_scene_nifly.zip> |
| PyNifly Blender add-on | 27.2.0 | `io_scene_nifly.zip` | `920a17c8c4001c4f2a12eff85aad8e54fd19ebcf7e828624733f1fb2bba972da` | <https://github.com/BadDogSkyrim/PyNifly/releases/download/V27.2.0/io_scene_nifly.zip> |
| Blender | 4.2.9 | `blender-4.2.9-windows-x64.zip` | `223cd22afc5cab3f8cb43006574f1c962ff9bb9e07418c3f4f2542b7c34899cb` | <https://download.blender.org/release/Blender4.2/blender-4.2.9-windows-x64.zip> |
| NifSkope | v2.0.dev9 | `NifSkope_2_0_2023-09-29-x64.7z` | `8d608e558b2cdd32edb7e09acc26f491f8ec2faa11fac984682570df55330e0d` | <https://github.com/hexabits/nifskope/releases/download/v2.0.dev9/NifSkope_2_0_2023-09-29-x64.7z> |
| 7-Zip | 26.00 | `7z2600-x64.exe` | `6fe18d5b3080e39678cabfa6cef12cfb25086377389b803a36a3c43236a8a82c` | <https://github.com/ip7z/7zip/releases/download/26.00/7z2600-x64.exe> |
| 7-Zip (Linux) | 26.00 | `7z2600-linux-x64.tar.xz` | `c74dc4a48492cde43f5fec10d53fb2a66f520e4a62a69d630c44cb22c477edc6` | <https://github.com/ip7z/7zip/releases/download/26.00/7z2600-linux-x64.tar.xz> |
| ReSaver | 6.0.643 | `ReSaver.jar` inside `Resaver 6.0.643-5031-6-0-643-1694115572.7z` | `af6f632d561de9d2f8b97f860d5f1c997a79fb77d821d31a3e0111fabb22c1d3` | Nexus mod 5031 (manual download) |
| BSArch | 1.0 | `bsarch.exe` inside `BSArch-64745-1-0-1769253446.zip` | `8ca75290b2ec4c821802a3975f10e1d2ddb4e94297357340b1a9b9979e947911` | Nexus (Fallout New Vegas) mod 64745, *Old files* (manual download) |

How each hash was obtained (MEASURED 2026-10-05): NifSkope was downloaded and hashed,
and the unpacked `NifSkope.exe` is byte-identical to the copy this toolkit
was tested with; both PyNifly rows equal the SHA-256 GitHub publishes for that release asset (27.2.0 fetched and hashed
2026-10-06; one file serves both rows); Blender's row is the hash blender.org publishes in `blender-4.2.9.sha256`, and the
tested Blender reports `4.2.9 LTS`. 7-Zip (MEASURED 2026-10-13): 7-zip.org's download page links both files from the
ip7z/7zip GitHub release `26.00` and publishes no hash; both were downloaded and hashed and equal the SHA-256 GitHub
publishes for those release assets, and the `7z.exe` and `7z.dll` inside the x64 installer are byte-identical to the
7-Zip 26.00 that `archive-triage` was tested with (on Windows; the Linux `7zz` was hashed, not run).
`python scripts/thirdparty-audit.py` re-checks each published hash.

**Nexus gives no direct download link and no published hash**, so the two Nexus rows cannot be checked before
you unpack: get exactly the named file (the mod's *Files* tab; BSArch 1.0 is under *Old files*), unpack it, and
compare the hash of the file named in the *File* column — `ReSaver.jar` (its manifest says
`Implementation-Build: 643`) and `bsarch.exe` (it prints `BSArch v1.0`). Those two hashes are of the tested files
themselves.

**ReSaver's `lib/`.** The same archive's `target/lib/` becomes `tools/resaver-cli/lib/`, and every jar there is on
the driver's classpath, so each file is pinned too. *Required* files are the ones the driver was tested with; the
others (the GUI's JavaFX, picocli, the build's JUnit) may be left out, but a file that is present must be the
pinned one, and a jar not in this table must not be there. `bash tools/resaver-cli.sh verify` checks
`ReSaver.jar` and `lib/` against these hashes (it needs no JDK). MEASURED 2026-10-13: hashed from an extraction of
`Resaver 6.0.643-5031-6-0-643-1694115572.7z` whose `ReSaver.jar` matches the row above; the four required jars are
byte-identical to the tested install's.

| `lib/` file | Required | SHA-256 |
|---|---|---|
| `annotations-16.0.2.jar` | yes | `245abad9a39eab1266ac9a8796980f462577e708ef3f6d43be2e008e4b72b9b4` |
| `j2html-1.5.0.jar` | yes | `de40093737108d75f5bf832cce596308e8f90c36d36383b7aec40dff224d1e64` |
| `juniversalchardet-1.0.3.jar` | yes | `757bfe906193b8b651e79dc26cd67d6b55d0770a2cdfb0381591504f779d4a76` |
| `lz4-pure-java-1.7.0.jar` | yes | `452da15ae42910d6475a0b9d73a404cbfd37d8ebe29558ad54439fe4b0d4e089` |
| `apiguardian-api-1.1.2.jar` | no | `b509448ac506d607319f182537f0b35d71007582ec741832a1f111e5b5b70b38` |
| `javafx-base-11-win.jar` | no | `901e382f96b53c91a949f91b07201ec5433bf3c864186cb50446a6b0951aa778` |
| `javafx-base-11.jar` | no | `df7ef2e994be4a86153be0aaf0dcafa697ba4be0db55caefb8bda85e02d66ead` |
| `javafx-controls-11-win.jar` | no | `af625a0b813f051bcb5bd1f00a35af61648264d7b792aabcff032f57dfbfa9a4` |
| `javafx-controls-11.jar` | no | `dec3f34ca06ca9be71ce8c72646a31eb751b1df5a2b354dcd10fb64df842da4f` |
| `javafx-graphics-11-win.jar` | no | `5a278411a777a1215b1b6c0c6c2192c94857fe0253a6de805c67a9c9d29d29d1` |
| `javafx-graphics-11.jar` | no | `6b846071b1fdae103f1b0e80c988d9d0b9cae37391b00f8ea3dc11e1e8e021b0` |
| `javafx-swing-11-win.jar` | no | `585ec5d61cbbe53df15e2713527b79364ac281de4fbc11d862a04c52f8ecc578` |
| `javafx-swing-11.jar` | no | `ba599dc31f2f8f098346198ce0125c2aee5358f89e13e7f59cdb290ab6807f59` |
| `junit-jupiter-5.8.2.module` | no | `d9df47b3c7431883ab1f1f1d820c2980ebcbd753edc4c82b99bf5ec2c533ad2e` |
| `junit-jupiter-api-5.8.2.jar` | no | `1808ee87e0f718cd6e25f3b75afc17956ac8a3edc48c7e9bab9f19f9a79e3801` |
| `junit-jupiter-engine-5.8.2.jar` | no | `753b7726cdd158bb34cedb94c161e2291896f47832a1e9eda53d970020a8184e` |
| `junit-jupiter-params-5.8.2.jar` | no | `d1c22d6fe5483568c08c8913f34abd2303490c3480ce6c18a2ea31c65e44102a` |
| `junit-platform-commons-1.8.2.jar` | no | `d2e015fca7130e79af2f4608dc54415e4b10b592d77333decb4b1a274c185050` |
| `junit-platform-engine-1.8.2.jar` | no | `0b7d000f8c3e8e5f7d6b819649936e7b9938314e87c8f983805218ea57567e59` |
| `opentest4j-1.2.0.jar` | no | `58812de60898d976fb81ef3b62da05c6604c18fd4a249f5044282479fc286af2` |
| `picocli-4.6.3.jar` | no | `b0a5159e926de8084ff066025142270443533656bc599b8bb31d14d11fd138a4` |

## Git for Windows

The hooks and `setup.sh` run under Git Bash, which comes with Git for Windows. This toolkit is tested with Git for Windows 2.55.0.5 (release `v2.55.0.windows.5`). Git is system software: an agent installs it only when your setup prompt authorizes exactly `git=Git.Git==2.55.0.5`, so normally you install it yourself. For you to run, in Windows Terminal:
`winget install --id Git.Git --exact --version 2.55.0.5 --no-upgrade`
or download `Git-2.55.0.5-64-bit.exe` from <https://github.com/git-for-windows/git/releases/tag/v2.55.0.windows.5> and check that its SHA-256 is `d065a4e23c3d9a6b5073d609b5be0830227ec3ca053c083ba385061ddfaf94c6` before running it. MEASURED 2026-10-13: downloaded and hashed, equal to the digest GitHub publishes for that release asset and to the installer hash in winget's `Git.Git` 2.55.0.5 manifest; the installer's Authenticode signature is valid.

**Git for Windows 2.55 changed `$OSTYPE`.** From 2.55 (bash 5.3 on the MSYS2 3.6 runtime) Git Bash reports `$OSTYPE` as `cygwin`; 2.54 and earlier report `msys`. `uname -s` still starts with `MINGW`. The hooks support both from toolkit commit `d908198` (2026-10-11, first released in v4.0.0): they treat `cygwin` as Git Bash when the MSYS runtime (`/usr/bin/msys-2.0.dll`) is present. A v4 development checkout from `d6b1ca1` up to, not including, `d908198` fails closed under Git 2.55 -- nothing is let through, but every hook call reports GUARD INERT -- so **update the toolkit before you update Git**. v3.9.1's hooks do not read `$OSTYPE` (READ from its source; not run under Git 2.55).

## Why some tools have wrappers

1. **AutoMod** — `tools/automod-cli.sh` invokes the **prebuilt `spookys-automod.dll`** directly rather than `dotnet run`. This fixes the per-call recompile / MSB1025 failures that the old `dotnet run` form produced; rebuild once with `--rebuild` after changing AutoMod source.
2. **Spriggit** — deep/nested output paths throw `UnauthorizedAccessException`. Use `tools/spriggit-cli.sh`, which runs in a shallow workspace and copies the result back. It **preserves the exact ESP basename** (= the Spriggit ModKey) so FormKey master references aren't corrupted.

The xelib loader hazard (fix 3) is a usage rule; it lives in the `xelib` skill.

## Nexus API key

Nexus also offers a free REST+GraphQL API ([api-docs.nexusmods.com](https://api-docs.nexusmods.com/)) for mod
**version, update dates, changelogs, file info, and dependencies** — useful for update detection and migration/triage.
Supply your own free **Personal API Key** (nexusmods.com → Site preferences → API Access) and send it raw as the
`apikey` request header. Skyrim SE/VR domain = `skyrimspecialedition`; endpoints take `game_domain_name` + `mod_id`. A
personal key is for personal/local use only — never commit or log it, and a shared tool must have each user supply
their own. In this toolkit the key is resolved **file-first, then env**: `tools/.nexus_api_key` (one line) if present,
else `$NEXUS_API_KEY`. The key file is gitignored — never echo, log, or commit it. `tools/nexus.sh` wraps this (e.g.
`bash tools/nexus.sh mod <id>`).

The mod pages themselves are not readable by a plain fetch: `www.nexusmods.com` and `forums.nexusmods.com` answer
an agent's web-fetch tool and `curl` with HTTP 403 (MEASURED 2026-10-25). The API does not serve comments, posts or
bug reports either (MEASURED 2026-08-27: 404 on v1, and no such field on the GraphQL v2 `Mod` type). For those,
use a browser tool that renders the page (for example the Playwright MCP), for targeted reads only. The example
`settings.local.json` therefore no longer pre-allows web fetches of the Nexus domains.
