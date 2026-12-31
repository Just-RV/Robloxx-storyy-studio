# AGENTS.md — `Roblox-storyys-studio`

Cross-agent operating manual for **Antigravity, Codex, Cursor, Claude Code, OpenCode**, and any AI coding agent working inside `Roblox-storyys-studio/`.

## 1. Purpose & Entry Points
This studio produces narrated vertical (**9:16, `1080×1920`, `60 fps`**) Roblox story Shorts from **two user inputs**:
1. A story / script (`story.txt` or pasted in chat)
2. A voiceover audio file (`voice.wav` / `voice.mp3` from any TTS tool or mic recording)

Read these files as needed (all paths relative to `Roblox-storyys-studio/`):
- **Production Rules:** `config/rules.md`
- **Body Types, `saved_cast` Schema & 24 Starter Hairs:** `config/cast_library.json`
- **Verified R15 Poses & `FaceControls`:** `config/poses_and_emotions.json`
- **Roblox Studio Technical Cheat Sheet:** `references/studio-tech-guide.md`
- **Blender-to-Studio 4-Map PBR Guide:** `references/blender-to-studio-assets.md`
- **Reusable Luau:** `luau/RigKit.luau`, `luau/DirectorTemplate.luau`
- **SFX Library (23 CC0 WAVs):** `assets/sfx/sfx_manifest.json`
- **Optional Reusable Sets (empty by default):** `assets/sets/`

## 2. Non-Negotiable MCP-Only Execution Rule
- **Roblox Studio MCP (`Roblox_Studio`):** Use the **`Roblox_Studio` MCP server** for all Studio actions (staging sets, spawning/posing cast, Edit-mode proof captures, and Play-run control).
- **Blender MCP (`blender_blender`):** Whenever creating, editing, previewing, or exporting Blender assets, props, or sets, use the **`blender_blender` MCP server** together with the installed **`blender` skill** (e.g., `~/.gemini/config/plugins/blender/skills/blender/SKILL.md` if installed). **NEVER** fall back to writing standalone `.py` scripts on disk or running headless Blender CLI scripts (`blender --background --python ...`) behind the scenes.
- **If either MCP server is disconnected or unreachable:** **STOP immediately**, tell the user clearly which MCP server needs to be started/connected, wait for their reply, and resume only once it is live.

## 3. Two Mandatory User Gates (Never Skip)
1. **Gate 1 — Production Setup Questions (Step 3, immediately after Whisper transcription):**
   Do **not** assume environment or cast style from any earlier video. Ask the user before planning or building:
   - **Q1 — Environment type:** Default Roblox Studio environment / Custom Blender PBR environment / Existing map already open in Studio.
   - **Q2 — Characters / cast style:** Classic `R15 Blocky` (`body part IDs = 0`) / Saved or existing Studio cast (`saved_cast` or rigs already in Workspace) / Mixed stylized Roblox body types.
   - **Q3 — Extras & pacing:** Voiceover tempo (`1.0x` default vs `1.15x` snappy), audio bed (`ambience` / `wind` / `night` / `none`, mastered to `-14 LUFS`), captions (bold 3-word color-coded default), and any extra recurring characters or overhead story badges.
   Save answers to `reels/<name>/02_plan/production_brief.json`.

2. **Gate 2 — Visual Storyboard Approval (Step 8, immediately after raw 60 fps capture):**
   Run `python tools/build_storyboard.py reels/<name>`, share links/paths to `05_storyboard/storyboard.html` and `05_storyboard/sheet_01.jpg..`, and **STOP for user approval**. Do **not** run `tools/assemble_short.py` until the user approves (or after you fix flagged shots and re-check the storyboard).

## 4. 9-Step Workflow
Run shell commands from inside `Roblox-storyys-studio/`.

1. **Ingest Input (`01_input/`):** Create `reels/<name>/01_input/` through `06_final/` and copy `story.txt` + `voice_raw.wav` (or `.mp3`) from `input/` or chat attachment.
2. **Transcribe (`02_plan/`):**
   ```powershell
   python tools\transcribe.py reels\<name>\01_input\voice_raw.wav --out reels\<name>\02_plan --prompt "<names, slang>"
   ```
   Review `02_plan/transcript_timestamps.json`, fix misheard words/slang (comma-numbers auto-merge), and note characters/locations.
3. **GATE 1 — Production Setup Questions:** Ask Q1–Q3 above. If tempo is `1.15x`, re-run `transcribe.py --speed 1.15`. Save `02_plan/production_brief.json`.
4. **Shot Plan (`02_plan/`):** Write `shot_plan.md` and `shots.json` as a **top-level JSON array** (`[{"n", "start", "end", "line", "sfxTag", "sfxAt", "speakerColor"}]`; `1.5–3.5s` per shot, visual hook in first `1.5s`, SFX tags from `assets/sfx/sfx_manifest.json`).
5. **Build / Stage Sets & Cast (`03_studio/`):**
   - Custom Blender PBR sets/props → build/export live via **`blender_blender` MCP** + `blender` skill (never headless scripts).
   - Studio sets & cast → stage/spawn live via **`Roblox_Studio` MCP** using `luau/RigKit.luau` + `config/cast_library.json`.
   - If either MCP is unreachable, **stop and ask the user to connect it**.
6. **Director & Edit-Mode Proofs (`03_studio/edit_proofs/`):** Build `install_director.luau` from `luau/DirectorTemplate.luau` + `luau/RigKit.luau`. Capture & visually inspect 4–6 Edit-mode proof stills (`screen_capture` with explicit `camera_position` + `look_at_position`) before recording.
7. **Raw 60 fps Capture (`04_raw/`):** Set `workspace:SetAttribute("ReelRun", "<name>_run1")`, ensure `Workspace.StreamingEnabled = false`, restore `day` lighting + `Fixed` camera, focus Studio, start recorder (`--max <dur+90>` to cover Play load time), run Play via `Roblox_Studio` MCP until `DONE run=<id>` (0 errors), stop Play & stop recorder, save console log to `04_raw/console.txt`:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools\focus_studio.ps1
   node tools\record_studio.mjs reels\<name>\04_raw\raw_studio_capture.mp4 --stop-file reels\<name>\04_raw\STOP_RECORDING --max <dur+90> --fps 60
   ```
8. **GATE 2 — Visual Storyboard Approval (`05_storyboard/`):**
   ```powershell
   python tools\build_storyboard.py reels\<name>
   ```
   Present `storyboard.html` + `sheet_*.jpg` (`3–4` frames/shot, `36px` bottom inset stripping Studio's Command Bar hint) and **WAIT for user approval**.
9. **Final Render, QA & Delivery (`06_final/`):** Only after Gate 2 approval:
   ```powershell
   python tools\assemble_short.py reels\<name> --bed <bed_from_brief> --words-per-line 3 --lufs -14
   ```
   Inspect `06_final/qa_sheet.jpg`, verify `ffprobe` (`1080×1920`, `60 fps`, duration) and loudness (`-14 LUFS`), write title + caption + hashtags to `06_final/post_copy.txt`, and deliver final MP4 + QA sheet paths.

## 5. Critical Technical Guardrails
Full details in `references/studio-tech-guide.md` and `references/blender-to-studio-assets.md`:
- **R15 local axes (limbs `-Y`, facing `-Z`):** Shoulders/Hips **`+X` forward**, Elbows **`+X` bend**, Knees **`-X` bend** (never invert!).
- **Posing:** BFS `AnimationConstraint` solve from `HumanoidRootPart` (`maxGap = 0.0000`), always sync `joint.Transform = off`, and always call **`hideAll()` on every shot transition**.
- **Faces & hygiene:** Dynamic `FaceControls` (omit non-existent `LeftLipCornerDepressor` / `RightLipCornerDepressor`), strip all `BaseScript` descendants, disable default Roblox nameplates, free assets only, **never publish the place**.
- **Sets, replication & lighting:** `SurfaceGui.Face = Enum.NormalId.Back` for `+Z` parts; lift custom floors **`>= +0.08` studs above `Baseplate`**; set **`Workspace.StreamingEnabled = false`** and use `:WaitForChild(...)` for nested props parked at `Y = -500`; set **`Locked = true`** on all `Workspace.ReelSets` parts to prevent accidental Studio drags; balanced lighting (`day`: `Brightness=0.90, ExposureCompensation=-0.85`; `purple`: **`ClockTime=17.3`**, never `19.6`).
- **Direct outfit colors:** Destroy `BodyColors` and call `RigKit.applyOutfitColors(model, outfit)` (in Edit & Play start) when coloring R15 limbs directly so `Humanoid` never reverts outfits to skin color.
- **Upright 9:16 overhead badges:** World-stud `BillboardGui.Size=UDim2.fromScale(3.8,3.8)`, `StudsOffset=Vector3.zero`, `StudsOffsetWorldSpace=(0,2.25,0)`, centered `Pill` with `Size=UDim2.fromScale(0.92,0.28)` and **`Rotation=0`**.
- **Audio & UI:** Zero captions, titles, or music inside Roblox Studio. Never auto-generate TTS unless asked. Default mastering is `-14 LUFS`.
