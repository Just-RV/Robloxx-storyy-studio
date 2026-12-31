# Production Rules — `Roblox-storyys-studio`

Universal technical and workflow rules for vertical (**9:16, 1080×1920, 60 fps**) Roblox story Shorts.

## 1. Story, Voiceover & Mandatory Production Questions
- **User provides 2 inputs per video:** story/script (or topic/bullets) + voiceover audio (`.wav`/`.mp3`, from any TTS app or personal recording).
- **Default tempo:** `1.0x` (preserve exact voiceover delivery unless the user chooses faster pacing).
- **Transcription first:** Run `tools/transcribe.py` → `02_plan/voiceover_synced.wav` (`48 kHz` stereo PCM) + `02_plan/transcript_timestamps.json`. Fix misheard slang/names and merge split comma-numbers (`10,000`, `50,000`).
- **Mandatory post-Whisper setup questions:** After reading the transcript and identifying characters/locations, **ask the user before planning or building**:
  1. **Environment type:** Default Roblox Studio environment / Custom Blender PBR environment / Existing map already open in Studio.
  2. **Characters / cast style:** Classic `R15 Blocky` / Saved or existing Studio cast / Mixed stylized Roblox body types (plus any extra recurring characters needed).
  3. **Pacing & audio extras:** Tempo (`1.0x` default vs `1.15x` snappy), audio bed (`ambience`/`wind`/`night`/`none`), and caption style (default: bold 3-word color-coded).
- Save answers to `02_plan/production_brief.json` for that reel.

## 2. Characters, Clothing & Hygiene
- **Default body:** Classic **`R15 Blocky`** (`Enum.HumanoidRigType.R15`, body part IDs `0`) for both Male and Female; switch easily to any preset in `config/cast_library.json` (`ROBLOX_Boy`, `ROBLOX_Girl`, `Man_3_0`, `Woman_3_0`, `Robloxian_2_0`, `Superhero`, `Rthro_Male`, `Rthro_Female`) when requested.
- **Clothing:** Classic 2D Clothing (`Shirt` + `Pants`) gives crisp, predictable fit across rigs.
- **Hair & accessories:** Pick from `starter_hairs` / `starter_accessories` in `config/cast_library.json` or any free Roblox catalog ID. Add recurring characters to `saved_cast` only when the user wants to reuse them.
- **Hygiene:** Strip all `BaseScript` descendants from spawned/inserted models; disable default Roblox nameplates (`DisplayDistanceType = None`, `HealthDisplayType = AlwaysOff`, `DisplayName = ""`); anchor parts during Edit-mode staging; ground rotated feet cleanly; when tinting R15 limbs directly instead of 2D Shirt/Pants IDs, destroy `BodyColors` and call `RigKit.applyOutfitColors(model, outfit)` in both Edit and Play start.
- **Free assets only:** Never publish the Roblox place.

## 3. R15 Posing & Joint Sync (CRITICAL)
See `references/studio-tech-guide.md` for full body-type IDs and quick reference tables.
- Always use BFS `AnimationConstraint` posing from `HumanoidRootPart` outward (`maxGap = 0.0000`). Never modify `RigAttachment` local CFrames.
- **Always sync `joint.Transform = off`** inside `poseRig`.
- **Verified R15 local axes (limbs along `-Y`, character facing `-Z`):**
  - Shoulders / Hips: **`+X` = swing FORWARD (`-Z`)**, `-X` = swing BACKWARD (`+Z`), `-Z` = Left OUT, `+Z` = Right OUT.
  - Elbows: **`+X` = natural bend FORWARD** (`0..+115°`). Never use `-X`.
  - Knees: **`-X` = natural bend BACKWARD** (`0..-110°`). Never use `+X`.
  - Torso / Head (`Waist`, `Neck`): `+X` = tilt back / look up, `-X` = lean forward / look down.
- **Always call `hideAll()` on every shot transition** so leftover actors from previous shots never clip or linger into the next shot.

## 4. Dynamic Faces & Emotions
- Use `FaceControls`-enabled Dynamic Heads on all speaking/reacting characters to match dialogue and story beats.
- Do **not** use `LeftLipCornerDepressor` / `RightLipCornerDepressor` (non-existent on Roblox `FaceControls`).

## 5. Sets, Lighting & Floating Badges
- **Environments follow `production_brief.json`:** Default Roblox Studio parts/terrain, custom Blender modular `.glb` (4-map PBR, beveled, triangulated `< 10k–15k` tris/mesh — see `references/blender-to-studio-assets.md`), or an already-open Studio map.
- **MCP-only execution:** Build/edit/export Blender assets live via **`blender_blender` MCP** + the installed `blender` skill (no standalone/headless Blender script fallbacks), and perform Studio actions via **`Roblox_Studio` MCP**. If either MCP server is disconnected or unreachable, stop immediately, inform the user which server needs connecting, and wait before resuming.
- **`SurfaceGui.Face = Enum.NormalId.Back`** for unrotated parts facing `+Z` (toward the camera).
- **Floor lift & safety:** Place custom floors at least **`+0.08` studs above `Baseplate`** to prevent z-fighting; set **`Workspace.StreamingEnabled = false`** and use `:WaitForChild(...)` for nested props parked at `Y = -500`; set **`Locked = true`** on all `Workspace.ReelSets` parts to prevent accidental Studio drags.
- **Balanced lighting presets (prevents white blowout):**
  - `day`: `ClockTime=14.5, Brightness=0.90, ExposureCompensation=-0.85, Ambient=(64,62,66), OutdoorAmbient=(82,80,86), Bloom.Intensity=0.03, Threshold=3.6`
  - `flashback`: `ClockTime=15.8, Brightness=0.80, ExposureCompensation=-0.85, Ambient=(78,70,62), OutdoorAmbient=(92,82,72)`
  - `red`: `ClockTime=14.5, Brightness=0.72, ExposureCompensation=-0.78, Ambient=(108,36,40), OutdoorAmbient=(96,38,42)`
  - `purple` (dramatic sky shift): `ClockTime=17.3` (**not** `19.6`, which turns black), `Brightness=0.90, ExposureCompensation=-0.72, Atmosphere.Color=(205,90,255), Decay=(148,36,255), Density=0.42, Haze=2.8, stageFill=0.85`.
- **Floating overhead story badges (e.g., numbers/labels above heads):**
  - `BillboardGui.Size = UDim2.fromScale(3.8, 3.8)` (world-stud container scales naturally at every distance)
  - `StudsOffset = Vector3.zero`, **`StudsOffsetWorldSpace = Vector3.new(0, 2.25, 0)`** (world `+Y`, cleanly clears hair/hats)
  - `Pill.AnchorPoint = (0.5, 0.5)`, `Position = (0.5, 0.5)`, `Size = UDim2.fromScale(0.92, 0.28)`, **`Pill.Rotation = 0`** (world-scaled `BillboardGui` stays aligned with world-up, so `Rotation = 0` renders **100% horizontal & upright** after 90° camera roll + `ffmpeg transpose=2`).

## 6. Recording, Storyboard Gate & Post-Production
- **Zero in-Studio UI:** No captions, subtitles, titles, or music inside Roblox Studio.
- **Vertical 9:16 roll & capture:** `CFrame.lookAt(pos, target, up) * CFrame.Angles(0, 0, math.rad(90 + dutch))`, `Magenta (0.8s+1.2s) → Black (0.4s)` sync cover, `DONE run=<id>` console marker, `--max <dur+90>` on `record_studio.mjs`.
- **`shots.json` schema:** Must be a top-level JSON array of `{"n", "start", "end", "line", "sfxTag", "sfxAt", "speakerColor"}` objects.
- **Mandatory Edit-mode proof:** Capture 4–6 key poses/sets before recording.
- **Mandatory `05_storyboard` approval gate:** Run `tools/build_storyboard.py` right after raw 60 fps capture (`36px` bottom inset strips Roblox's Command Bar hint text). **STOP and wait for user approval** of `05_storyboard/storyboard.html` (or fix flagged shots) **before** encoding the final MP4.
- **Final mastering (`06_final`):** `tools/assemble_short.py` reads `04_raw/capture_meta.json`, renders `1080×1920 @ 60 fps` (`h264 crf 18`, `aac 192k`), burns bold word-by-word color-coded captions, mixes timed CC0 SFX + optional bed/music, masters to **`-14 LUFS`** by default (`loudnorm=I=-14:TP=-1.0:LRA=11`), and builds `06_final/qa_sheet.jpg`.
