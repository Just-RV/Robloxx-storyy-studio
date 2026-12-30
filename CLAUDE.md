# CLAUDE.md — `Roblox-storyys-studio`

Read and follow **`AGENTS.md`** in this folder as your primary operating manual, along with `config/rules.md`, `references/studio-tech-guide.md`, and `references/blender-to-studio-assets.md`.

## Critical Rules (Always Enforce)
1. **9-step workflow from 2 user inputs:** Start whenever the user provides a **story + voiceover audio** (in `input/` or attached in chat), transcribe with `tools/transcribe.py` first (`1.0x` default), and output each reel cleanly into `reels/<reel-name>/01_input/` .. `06_final/`.
2. **Gate 1 — Mandatory post-Whisper setup questions:** Right after transcription, **stop and ask** the user for (a) environment type (default Roblox / custom Blender PBR / existing Studio map), (b) cast style (`R15 Blocky` / saved or existing Studio cast / mixed body types), and (c) pacing, audio bed, captions & extras. Save to `02_plan/production_brief.json`. Never assume choices from a previous video.
3. **Gate 2 — Mandatory visual storyboard approval:** After recording raw `60 fps` footage, run `python tools/build_storyboard.py reels/<name>`, present `05_storyboard/storyboard.html` + `sheet_XX.jpg`, and **WAIT for user approval** before running `tools/assemble_short.py` to render the final MP4 (`-14 LUFS`).
4. **MCP-only execution (stop if disconnected):**
   - Use **`Roblox_Studio` MCP** for all Roblox Studio actions.
   - Use **`blender_blender` MCP** + the installed **`blender` skill** for all Blender asset/prop/set creation, edits, previews, and exports — **never** write standalone `.py` scripts or run headless Blender CLI behind the scenes.
   - If either MCP server is disconnected or unreachable, **stop immediately**, tell the user clearly which server needs to be started/connected, and wait for confirmation before resuming.

For exact commands, verified R15 axes, lighting presets, badge math, and Blender PBR/export rules, see `AGENTS.md`, `references/studio-tech-guide.md`, and `references/blender-to-studio-assets.md`.
