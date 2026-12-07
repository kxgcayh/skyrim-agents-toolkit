# Google Antigravity

Status: **partially supported, unproven live.** The toolkit gives Antigravity what its documentation says it reads,
and a guard adapter that passes the toolkit's offline adapter tests. No live Antigravity session has run it
yet, so treat the guard as untested until the canaries below pass on your machine.

| Layer | What Antigravity gets | Source (antigravity.google/docs, read 2026-11-21) |
|---|---|---|
| Instructions | `AGENTS.md` (always on) and `.agents/rules/antigravity.md` | `/rules`: AGENTS.md, GEMINI.md and `.agents/rules/*.md` are combined |
| Skills | `.agents/skills/` (the same folders Codex reads) | `/skills` |
| Guard | `.agents/hooks/agy-guard.py`, registered by setup as SessionStart and PreToolUse | `/hooks` |
| MCP | your own `.agents/mcp_config.json` (below) | `/mcp` |

## Limits that matter

- **24,000 bytes per instruction file.** `AGENTS.md` is longer. Everything that protects your install (the safety
  rules, saves, file locks) is before the cut, with 1 KB to spare for the paths setup writes in; the working
  principles and the Codex section are at or after it.
  The rules file tells Antigravity to read the rest itself, and a repository test keeps the safety sections inside
  the first 24,000 bytes.
- **Hook failure behaviour is undocumented.** Antigravity's docs do not say what happens when a hook crashes,
  prints something unreadable or exceeds its timeout. The adapter answers `{"decision": "deny"}` for every failure
  it can see, and the 60-second pre-tool timeout is longer than the adapter's 55-second engine deadline. Whether Antigravity
  honours a deny, and fails closed on a hung hook, is what the live canaries prove.
- **Tool coverage.** PreToolUse covers `run_command`, terminal input via `manage_task`, `write_file` and `edit_file`,
  `write_to_file`, `replace_file_content`, `multi_replace_file_content`, and the toolkit's existing `call_mcp_tool`
  rules. Other tools receive no policy check. SessionStart supplies knowledgebase, housekeeping, and save-vault text.

## Set up

1. Run `bash setup.sh --agent generic` to configure the instructions and render `.agents/hooks.json`.
   Setup merges its own registrations and preserves unrelated hooks. A file it cannot read is left intact.
2. Qualify the hook in a disposable session using [ADAPTING.md](../ADAPTING.md), section 7.

Run `pytest tests/test_antigravity.py tests/test_skyguard_agy_adapter.py` from a development checkout for offline coverage.

## MCP (optional)

Antigravity reads `.agents/mcp_config.json` in the workspace, `{"mcpServers": {...}}`, with `command`/`args`/`env`
for a local server and `serverUrl` for an HTTP one. To give it House Carl, copy the server entry `setup` wrote for
Claude Code or Codex (`docs/housecarl.md`) into that file. DevBench needs no MCP entry: `tools/devbench-cli.sh`
talks to it over its local REST port.
