# Roblox Studio Technical Guide — `Roblox-storyys-studio`

Universal cheat sheet for staging, posing, lighting, badges, and capturing vertical (`9:16`) story Shorts in Roblox Studio. Zero personal cast IDs or project-specific assets.

## 1. Standard Roblox Body Type Bundle IDs
Available in `config/cast_library.json` under `body_types`:

| Preset Name | Bundle / Part ID | Notes |
| --- | --- | --- |
| `R15_Blocky` | `0` | Default — cleanest fit for Classic 2D `Shirt` + `Pants` |
| `ROBLOX_Boy` | `109` | Classic stylized male silhouette |
| `ROBLOX_Girl` | `108` | Classic stylized female silhouette |
| `Man_3_0` | `238` | Stylized athletic male |
| `Woman_3_0` | `239` | Stylized female |
| `Robloxian_2_0` | `311` | Rounded classic silhouette |
| `Superhero` | `299` | Broad heroic proportions |
| `Rthro_Male` | `321` | Tall human-like proportions |
| `Rthro_Female` | `337` | Tall human-like proportions |

For hair & accessories, pick any ID from `starter_hairs` (24 verified generic UGC hairs) / `starter_accessories` in `config/cast_library.json`, or any free Roblox catalog item.

## 2. Verified R15 Local Joint Axes & Posing
Character limbs hang along **`-Y`**, character faces **`-Z`**:

| Joint | `+X` | `-X` | `-Z` / `+Z` |
| --- | --- | --- | --- |
| Shoulders & Hips | **Swing FORWARD (`-Z`)** | Swing BACKWARD (`+Z`) | `-Z` = Left OUT, `+Z` = Right OUT |
| Elbows | **Natural forward bend (`0..+115°`)** | *Never use `-X`* | Keep `Z = 0` |
| Knees | *Never use `+X`* | **Natural backward bend (`0..-110°`)** | Keep `Z = 0` |
| `Waist` / `Neck` | Tilt back / look up | Lean forward / look down | Turn via `Y` |

**Critical posing rules (`luau/RigKit.luau`):**
- Always BFS-solve `AnimationConstraint` transforms from `HumanoidRootPart` outward (`maxGap = 0.0000`). Never mutate `RigAttachment` local CFrames.
- Always sync `pcall(function() step.joint.Transform = off end)` on every frame.
- Always call **`hideAll()` on every shot transition** so actors from earlier shots never linger or overlap.

## 3. `FaceControls` Dynamic Heads
- Use `FaceControls`-enabled Dynamic Heads for emotions (`neutral`, `smile`, `talking`, `smug`, `confused`, `shocked`, `angry`, `sad`, `cringe`, `cheer`, `focused`, `awe` — see `config/poses_and_emotions.json`).
- **Known gotcha:** `LeftLipCornerDepressor` and `RightLipCornerDepressor` do **not** exist on Roblox dynamic heads — omit them.

## 4. Sets, Grounding & `SurfaceGui` Orientation
- **Prevent z-fighting:** Lift custom floors at least **`+0.08` studs above `Baseplate`**.
- **`SurfaceGui` facing camera:** On unrotated parts facing `+Z`, set `SurfaceGui.Face = Enum.NormalId.Back`.
- **Edit-mode proof stills:** Always pass explicit `camera_position` and `look_at_position` to `screen_capture` so it frames the actual set instead of empty `Baseplate`.
- **Hygiene:** Strip all `BaseScript` descendants from spawned/inserted models; disable default nameplates (`DisplayDistanceType = None`, `HealthDisplayType = AlwaysOff`, `DisplayName = ""`). Set `Workspace.StreamingEnabled = false`, use `:WaitForChild(...)` for nested props parked at `Y = -500`, and lock set parts (`Locked = true`) so accidental drags cannot move sets. Destroy `BodyColors` + call `RigKit.applyOutfitColors(model, outfit)` when coloring R15 limbs directly.

## 5. Balanced Lighting Presets (Prevents Blowout)
Match `luau/DirectorTemplate.luau`:

| Mood | `ClockTime` | `Brightness` | `ExposureCompensation` | `Ambient` / `OutdoorAmbient` | Notes |
| --- | --- | --- | --- | --- | --- |
| `day` | `14.5` | `0.90` | `-0.85` | `(64,62,66)` / `(82,80,86)` | `Bloom.Intensity = 0.03`, `Threshold = 3.6` |
| `flashback` | `15.8` | `0.80` | `-0.85` | `(78,70,62)` / `(92,82,72)` | Warm tint `(255,240,206)`, `Sat = -0.18` |
| `red` | `14.5` | `0.72` | `-0.78` | `(108,36,40)` / `(96,38,42)` | Alarm/tension wash |
| `purple` | **`17.3`** | `0.90` | `-0.72` | `(92,42,150)` / `(140,64,225)` | **Never use `19.6`** (sky turns black); set `Atmosphere.Color=(205,90,255)`, `Decay=(148,36,255)`, `Density=0.42`, `Haze=2.8` |

## 6. 9:16 Vertical Camera & Upright Overhead Badges
- **Camera roll:** `CFrame.lookAt(pos, target, up) * CFrame.Angles(0, 0, math.rad(90 + dutchDeg))`
- **Overhead `BillboardGui` badge math** (world-scaled, stays horizontal & directly above head after 90° camera roll + ffmpeg `transpose=2`):
  - `BillboardGui.Size = UDim2.fromScale(3.8, 3.8)` (world studs — scales naturally at every camera distance)
  - `StudsOffset = Vector3.zero`
  - `StudsOffsetWorldSpace = Vector3.new(0, 2.25, 0)` (world `+Y`, clears hair/hats)
  - `Pill.AnchorPoint = Vector2.new(0.5, 0.5)`
  - `Pill.Position = UDim2.fromScale(0.5, 0.5)`
  - `Pill.Size = UDim2.fromScale(0.92, 0.28)`
  - **`Pill.Rotation = 0`** (world-scaled `BillboardGui` aligns to world-up)
- **Capture crop & sync:** `tools/build_storyboard.py` defaults to `--bottom-inset 36` (strips Roblox Studio's bottom Command Bar hint sliver) and `--max-scan 120.0`.
- **Sync cover:** Full-screen `Magenta (0.8s + 1.2s) → Black (0.4s) → Hidden` + `print("DONE run=" .. runId)`. Pass `--max <dur+90>` to `record_studio.mjs`.
- **`shots.json` schema:** Top-level JSON array: `[{"n": 1, "start": 0.0, "end": 2.55, "line": "...", "sfxTag": "sparkle", "sfxAt": 0.6, "speakerColor": "#FFFFFF"}]`.
