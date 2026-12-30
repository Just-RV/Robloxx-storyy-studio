# Roblox-storyys-studio

Portable, shareable vertical (**9:16, 1080×1920, 60 fps**) Roblox story Shorts studio powered by **your voiceover** (any TTS tool or recording) + **Whisper** + **Roblox Studio** + optional **Blender 5.3 PBR** + **ffmpeg**.

Zero personal character IDs, zero pre-bundled heavy 3D sets, and zero hardcoded drive paths — designed to work smoothly with **Antigravity, Claude Code, Codex, Cursor**, and other AI agents.

---

## Prerequisites (One-Time Setup)

- **OS:** Windows (required for Roblox Studio screen capture via `focus_studio.ps1` + `record_studio.mjs`)
- **Python 3.10+** with packages:
  ```powershell
  pip install faster-whisper soundfile numpy pillow
  ```
- **Node.js 18+** (for `tools/record_studio.mjs`)
- **FFmpeg** installed and available on `PATH`
- **Roblox Studio** with the **`Roblox_Studio` MCP server** connected
- **Optional — Blender 5.3** with the **`blender_blender` MCP server** connected (only needed if you choose *Custom Blender PBR* environments/props)
- **Voiceover tool:** Any app that exports `.wav` or `.mp3` (e.g., VoiceStudio, ElevenLabs, or your own microphone)

---

## Setup With Your AI Agent

| Agent | How to Use |
| --- | --- |
| **Antigravity** | Place `Roblox-storyys-studio/` and `.agents/skills/roblox-storyys-studio/` inside your workspace root. Antigravity picks up `SKILL.md` and `AGENTS.md` automatically. |
| **Claude Code** | Open `Roblox-storyys-studio/` (or its parent workspace). Claude Code reads `CLAUDE.md` → `AGENTS.md` automatically. *(Optional: copy `.agents/skills/roblox-storyys-studio/` into `.claude/skills/roblox-storyys-studio/`.)* |
| **Codex / Cursor / Other Agents** | Open the folder in your editor/CLI; most agents read `AGENTS.md` automatically. If yours doesn't, start with: *"Read `AGENTS.md` and follow the Roblox-storyys-studio workflow."* |

> **MCP Rule:** Agents must use **`Roblox_Studio` MCP** for Studio actions and **`blender_blender` MCP** (plus the `blender` skill) for Blender assets — no headless Blender script fallbacks. If either MCP is disconnected, the agent will stop and tell you which server to connect.

---

## Quick Start (Make Your First Short)

1. Provide **2 things**:
   - Drop `story.txt` + `voice.wav` (or `.mp3`) into `input/` (or `input/<reel-name>/`), **OR**
   - Paste your story and attach the audio file right in chat.
2. Prompt your agent:
   > *"Make a Short from `input/` using `roblox-storyys-studio`."*
3. **Gate 1 — Setup Questions:** After Whisper transcribes your audio, the agent asks 3 quick questions so you can switch styles on every video:
   - **Environment:** Default Roblox Studio / Custom Blender PBR / Existing Studio map
   - **Cast style:** Classic `R15 Blocky` / Saved or existing Studio cast / Mixed stylized Roblox body types
   - **Extras & pacing:** Tempo (`1.0x` vs `1.15x`), audio bed (`ambience`/`wind`/`night`/`none`), captions, extra characters or overhead badges
4. **Build & Record:** The agent builds/stages the scene, checks Edit-mode proof stills, and records a `60 fps` Play run.
5. **Gate 2 — Visual Storyboard Approval:** The agent creates `reels/<name>/05_storyboard/storyboard.html` + `sheet_01.jpg..` (`3–4` frames/shot) and **waits for your approval** before encoding.
6. **Final Short:** After approval, the agent encodes `reels/<name>/06_final/final_short_1080x1920.mp4` (`1080×1920 @ 60 fps`, `-14 LUFS`, word-by-word captions, CC0 SFX) + `qa_sheet.jpg` + `post_copy.txt`.

---

## Folder Structure

```text
Roblox-storyys-studio\
├── AGENTS.md                  Cross-agent operating manual (Antigravity, Codex, Cursor, etc.)
├── CLAUDE.md                  Claude Code entry point (points to AGENTS.md)
├── README.md                  Human setup, onboarding & troubleshooting guide
├── input\                     Drop zone: story.txt + voice.wav (.mp3)
├── reels\<reel-name>\         One clean folder per Short:
│   ├── 01_input\              voice_raw.wav, story.txt
│   ├── 02_plan\               voiceover_synced.wav, transcript_timestamps.json, production_brief.json, shot_plan.md, shots.json
│   ├── 03_studio\             build_sets_and_cast.luau, install_director.luau, edit_proofs\
│   ├── 04_raw\                raw_studio_capture.mp4, capture_meta.json, console.txt
│   ├── 05_storyboard\         storyboard.html, sheet_01.jpg.., frames\  (USER APPROVAL GATE)
│   └── 06_final\              captions.ass, final_short_1080x1920.mp4, qa_sheet.jpg, post_copy.txt
├── assets\
│   ├── sets\                  Empty by default (optional place to store reusable .glb / .luau sets)
│   └── sfx\                   23 CC0 WAV SFX + sfx_manifest.json + LICENSE
├── config\
│   ├── rules.md               Universal Studio, posing, lighting, badge & audio rules
│   ├── cast_library.json      Standard Roblox body types, empty saved_cast schema, 24 starter hairs & accessories
│   └── poses_and_emotions.json Verified R15 pose & FaceControls emotion presets
├── references\
│   ├── blender-to-studio-assets.md Blender 5.3 scale/pivots, 4-map PBR, .glb export & Studio hygiene template
│   └── studio-tech-guide.md   Universal R15 axes, body IDs, lighting presets & upright badge math
├── luau\
│   ├── RigKit.luau            BFS poser, verified R15 signs, joint.Transform sync, upright overhead badge
│   └── DirectorTemplate.luau  90° vertical cam, Magenta->Black marker, hideAll() on cuts, DONE signal
└── tools\
    ├── transcribe.py          Whisper timestamps + 48kHz WAV (1.0x default) + comma-number merge
    ├── focus_studio.ps1       Focuses & maximizes Roblox Studio
    ├── record_studio.mjs      60 fps nvenc/x264 screen recorder
    ├── build_storyboard.py    Auto-crop (36px bottom inset) + 3-4 frames/shot HTML & JPG sheets
    └── assemble_short.py      Final 1080x1920 60fps MP4 + word captions + SFX + -14 LUFS + QA sheet
```

---

## Optional Customization
- **Save recurring characters:** Add entries under `saved_cast` in `config/cast_library.json` following `saved_cast_example_schema`.
- **Save reusable environments:** Store `.glb` + `.luau` setup files in `assets/sets/`.
- **Keep free assets only:** All 23 bundled sound effects in `assets/sfx/` are CC0 (see `assets/sfx/LICENSE`).

---

## CLI Quick Commands

```powershell
# Run from inside Roblox-storyys-studio\

# 1. Transcribe voiceover audio -> 02_plan/
python tools\transcribe.py reels\<name>\01_input\voice_raw.wav --out reels\<name>\02_plan --prompt "Names, slang"

# 2. Record raw 60 fps Play run -> 04_raw/raw_studio_capture.mp4
powershell -NoProfile -ExecutionPolicy Bypass -File tools\focus_studio.ps1
node tools\record_studio.mjs reels\<name>\04_raw\raw_studio_capture.mp4 --stop-file reels\<name>\04_raw\STOP_RECORDING --max 120 --fps 60

# 3. Build storyboard approval gate -> 05_storyboard/storyboard.html + sheet_XX.jpg
python tools\build_storyboard.py reels\<name>

# 4. After user approves storyboard -> render 06_final/final_short_1080x1920.mp4 (-14 LUFS) + qa_sheet.jpg
python tools\assemble_short.py reels\<name> --bed ambience --words-per-line 3 --lufs -14
```

## Troubleshooting
- **Agent says MCP is disconnected:** Start Roblox Studio (or Blender) and ensure the `Roblox_Studio` (or `blender_blender`) MCP server is enabled, then tell the agent to resume.
- **Missing Python/Node/FFmpeg errors:** Confirm `python --version`, `node --version`, and `ffmpeg -version` work in PowerShell, and re-run `pip install faster-whisper soundfile numpy pillow`.
- **Bottom Command Bar text visible in storyboard:** Adjust `--bottom-inset 36` (increase if your Studio display scaling is >100%) when running `tools/build_storyboard.py`.
- **Want snappier pacing or no background bed:** Choose `1.15x` or `--bed none` during Gate 1 (or pass `--speed 1.15` to `transcribe.py` and `--bed none` to `assemble_short.py`).

## Sharing With a Friend
Zip and send these two folders together (keeping the same relative layout inside the workspace root):
- `Roblox-storyys-studio/`
- `.agents/skills/roblox-storyys-studio/`
