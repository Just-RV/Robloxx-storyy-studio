---
name: roblox-storyys-studio
description: Produce narrated vertical (9:16, 1080x1920, 60 fps) Roblox story Shorts from a script and voiceover audio using Whisper, Roblox Studio MCP, optional Blender PBR MCP, and FFmpeg.
---

# Roblox Storyys Studio (Free Core)

Turn **two user inputs** — a story/script (`story.txt` or pasted in chat) and a voiceover audio file (`voice.wav` / `voice.mp3`) — into a finished vertical (**9:16, `1080×1920`, `60 fps`**) Roblox story Short with word-by-word color-coded captions, CC0 sound effects, and `-14 LUFS` audio mastering.

> Full operating manual and technical guardrails live in **`AGENTS.md`**, **`config/rules.md`**, **`references/studio-tech-guide.md`**, and **`references/blender-to-studio-assets.md`**. Always read them as needed.

## Prerequisites
- **Windows** (required for Roblox Studio capture via `tools/focus_studio.ps1` + `tools/record_studio.mjs`)
- **Python 3.10+**: `pip install faster-whisper soundfile numpy pillow`
- **Node.js 18+** and **FFmpeg** on `PATH`
- **Roblox Studio** with **`Roblox_Studio` MCP** connected
- **Optional — Blender 5.3** with **`blender_blender` MCP** connected (only for custom Blender PBR assets)

## Non-Negotiable MCP-Only Rule
- Use **`Roblox_Studio` MCP** for all Studio actions (staging sets, spawning/posing cast, Edit-mode proofs, Play runs).
- Use **`blender_blender` MCP** + the `blender` skill for any Blender work — **never** fall back to standalone/headless Blender CLI scripts.
- If either MCP server is disconnected or unreachable, **STOP immediately**, tell the user which server needs connecting, and wait before resuming.

## Two Mandatory User Gates (Never Skip)
1. **Gate 1 — Production Setup (after Step 2 Whisper transcription):** Ask the user before planning or building:
   - **Q1 — Environment:** Default Roblox Studio / Custom Blender PBR / Existing Studio map
   - **Q2 — Cast style:** Classic `R15 Blocky` / Saved or existing Studio cast / Mixed stylized Roblox body types
   - **Q3 — Pacing & extras:** Tempo (`1.0x` vs `1.15x`), audio bed (`ambience` / `wind` / `night` / `none`), captions (bold 3-word color-coded default), overhead story badges
   Save answers to `reels/<name>/02_plan/production_brief.json`.
2. **Gate 2 — Visual Storyboard Approval (after Step 7 raw 60 fps capture):** Run `python tools/build_storyboard.py reels/<name>`, share `05_storyboard/storyboard.html` + `sheet_*.jpg`, and **WAIT for user approval** before running `tools/assemble_short.py`.

## 9-Step Workflow
Run commands from inside the studio folder.

1. **Ingest (`01_input/`):** Create `reels/<name>/01_input/` .. `06_final/` and save `story.txt` + `voice_raw.wav` (or `.mp3`).
2. **Transcribe (`02_plan/`):**
   ```powershell
   python tools\transcribe.py reels\<name>\01_input\voice_raw.wav --out reels\<name>\02_plan --prompt "<names, slang>"
   ```
   Review `02_plan/transcript_timestamps.json` and fix any misheard slang/names.
3. **GATE 1:** Ask Q1–Q3 above (re-run `transcribe.py --speed 1.15` if requested) and save `02_plan/production_brief.json`.
4. **Shot Plan (`02_plan/`):** Write `shot_plan.md` and `shots.json` (`1.5–3.5s`/shot, hook in first `1.5s`, SFX tags from `assets/sfx/sfx_manifest.json`).
   **Exact `shots.json` top-level JSON array schema:**
   ```json
   [
     { "n": 1, "start": 0.0, "end": 2.55, "line": "In this world...", "sfxTag": "sparkle", "sfxAt": 0.6, "speakerColor": "#FFFFFF" }
   ]
   ```
5. **Stage Sets & Cast (`03_studio/`):** Build sets & spawn rigs live via **`Roblox_Studio` MCP** using `luau/RigKit.luau` + `config/cast_library.json` (or Blender PBR sets via `blender_blender` MCP).
   - Set `Workspace.StreamingEnabled = false` and `Locked = true` on all set parts in `Workspace.ReelSets`.
   - Use `RigKit.applyOutfitColors(model, outfit)` (destroys `BodyColors`) when tinting R15 limbs directly.
6. **Director & Edit-Mode Proofs (`03_studio/edit_proofs/`):** Install `ReelDirector` from `luau/DirectorTemplate.luau` + `luau/RigKit.luau`. Capture & visually inspect 4–6 Edit-mode proof stills (`screen_capture` with explicit `camera_position` + `look_at_position`).
7. **Raw 60 fps Capture (`04_raw/`):** Set `workspace:SetAttribute("ReelRun", "<name>_run1")`, restore `day` lighting + `Fixed` camera, focus Studio, start recorder (`--max <dur+90>`), run Play until `DONE run=<id>` (0 errors), stop Play & stop recorder, save console log to `04_raw/console.txt`:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools\focus_studio.ps1
   node tools\record_studio.mjs reels\<name>\04_raw\raw_studio_capture.mp4 --stop-file reels\<name>\04_raw\STOP_RECORDING --max <dur+90> --fps 60
   ```
8. **GATE 2 — Storyboard (`05_storyboard/`):**
   ```powershell
   python tools\build_storyboard.py reels\<name>
   ```
   Inspect `05_storyboard/sheet_*.jpg` and present `storyboard.html` + sheets for **user approval**. Do **not** render the final MP4 yet.
9. **Final Render & QA (`06_final/`):** Only after Gate 2 approval:
   ```powershell
   python tools\assemble_short.py reels\<name> --bed <bed_from_brief> --words-per-line 3 --lufs -14
   ```
   Inspect `06_final/qa_sheet.jpg`, verify `ffprobe` (`1080×1920`, `60 fps`) and `-14 LUFS`, write `06_final/post_copy.txt`, and deliver.

## Key Technical Files
- `AGENTS.md` — Complete cross-agent manual
- `config/rules.md`, `config/cast_library.json`, `config/poses_and_emotions.json`
- `luau/RigKit.luau`, `luau/DirectorTemplate.luau`
- `references/studio-tech-guide.md`, `references/blender-to-studio-assets.md`
- `assets/sfx/` — 23 bundled CC0 WAV sound effects + `sfx_manifest.json`
- `tools/` — `transcribe.py`, `focus_studio.ps1`, `record_studio.mjs`, `build_storyboard.py`, `assemble_short.py`
