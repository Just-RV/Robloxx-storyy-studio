# Blender-to-Roblox-Studio Assets & Environments (`Blender 5.3` → `Roblox Studio`)

Reusable rules, budgets, 4-map PBR export settings, a procedural Python prop template, and Roblox Studio import hygiene for creating custom **props** and **hero sets** that match the **R15 Blocky** aesthetic.

---

## 0. Mandatory MCP Execution Rule (`blender_blender` & `Roblox_Studio`)

- **Blender assets/props/sets:** Always create, edit, preview, and export through the **`blender_blender` MCP server** together with the installed **`blender` skill** (`~/.gemini/config/plugins/blender/skills/blender/SKILL.md`).
- **No standalone/headless fallback:** Do **NOT** fall back to writing standalone `.py` scripts on disk or running headless Blender (`blender --background --python ...`) behind the scenes to create assets.
- **Roblox Studio actions:** Always run Studio import hygiene, staging, posing, and captures through the **`Roblox_Studio` MCP server**.
- **If either MCP server is disconnected or unreachable:** Stop immediately, tell the user clearly which MCP server needs to be started/connected, wait for their reply, and resume only once it is live.

---

## 1. Unit Scale, Orientation & Pivot Rules

### Scene Units & Conversion (`1 stud = 0.28 m`)
In Blender, keep metric units at default length:
- `scene.unit_settings.system = 'METRIC'`
- `scene.unit_settings.scale_length = 1.0`
- **Conversion:** `meters = studs * 0.28` · `studs = meters / 0.28`

| Reference Object | Roblox Studio (`studs`) | Blender (`meters`) |
| --- | --- | --- |
| R15 Blocky avatar height | `5.0–5.2` | `1.40–1.46` |
| R15 eye height | `4.3` | `1.20` |
| R15 hand grip width | `0.30` | `0.084` |
| Desk / table top height | `2.8` | `0.78` |
| Standard doorway height | `7.8` | `2.18` |
| Interior room wall height | `11.1` | `3.12` |
| Floor lift above `Baseplate` | `+0.08` min | *(set in Studio to prevent z-fighting)* |

### Orientation / Forward Axis
- Build in Blender with **`+Z` Up**, **`-Y` Forward** (front of prop faces `-Y`), **`+X` Right**.
- Export `.glb` with **`export_yup=True`**, which maps cleanly to Roblox Studio's **`+Y` Up**, **`-Z` Forward**, **`+X` Right** — matching R15 character facing (`-Z`).

### Pivot Placement (Origin)
| Asset Type | Origin Placement | Local Coordinates |
| --- | --- | --- |
| **Floor props & modular set pieces** | **Bottom-center** | `cx = 0, cy = 0, min_z = 0` (`scale=(1,1,1)`, `rot=(0,0,0)`) so assets drop flush on floors/tables without sinking or floating. |
| **Handheld props** (mug, phone, mic, book, flashlight, axe) | **Grip-point** | Place `(0, 0, 0)` where `RightHand` / `LeftHand` palm wraps the handle. Working front points along `-Y` (Blender) → `-Z` (Studio); vertical axis along `+Z` (Blender) → `+Y` (Studio). |

---

## 2. Stylized Geometry & Polygon Budget (R15 Blocky Aesthetic)

Match chunky, clean Roblox proportions rather than high-poly photoreal shapes:
- **Beveled boxes:** `2–3` bevel segments with chamfer offset `0.008–0.025 m` (props) or `0.010–0.016 m` (walls/floors/furniture). Avoid razor-sharp 90° edges and avoid `Subdivision Surface` modifiers on blocky forms.
- **Cylinders:** `16–24` vertices (e.g., mugs, mic handles, lamp posts, tree trunks).
- **Spheres:** `16–20` segments × `10–12` rings (e.g., orbs, mic grilles, seals, rounded knobs).
- **Separate material slots per surface type:** Never join an entire room or multi-surface prop under one giant shared material. Name slots by material (e.g., `Wood_Floor_Planks`, `Brick_Wall_Matte`, `Brushed_Steel_Trim`, `Fabric_Bed_Linen`).
- **Predictable mesh naming for Studio post-import repair:** Use suffixes so Luau scripts can restore special Roblox materials automatically:
  - `*_Glass` → `Enum.Material.Glass`, `Transparency = 0.82`, `CanCollide = false`
  - `*_Bulb` / `*_Screen` → `Enum.Material.Neon` (+ optional `PointLight` on bulbs)
  - `*_FoliageCards` / `*_LeafCards` / `*_Canvas` → `DoubleSided = true`
- **Set dressing & architecture:** Recessed window frame depth (never flat stickers), baseboard and crown molding trim, alpha-masked layered foliage cards for trees/plants, and light edge clutter (pebbles, leaves, books) to break up flat slabs.

### Triangulated Polygon Budgets
| Asset Category | Target Triangles |
| --- | --- |
| Handheld prop | `100–800` tris |
| Hero furniture / large prop | `500–3,500` tris |
| Modular wall / floor / trim piece | `50–1,500` tris |
| Hard per-mesh Studio ceiling | `< 10,000` tris target (`< 15,000` max) |

Always **apply transforms** (`location=False, rotation=True, scale=True`), **recalculate outside normals**, and **triangulate** before export.

---

## 3. 4-Map PBR Texturing, Baking & `.glb` Export (`Blender 5.3`)

### Image-Based `Principled BSDF` (4 Maps)
Every textured surface should wire image files (never unbaked procedural nodes):

| Map | Color Space | Channel / Notes |
| --- | --- | --- |
| **Albedo / Base Color** | `sRGB` | Clean diffuse color with **no baked-in harsh shadows**. Put cutout alpha in this image's Alpha channel if needed. |
| **Normal** | `Non-Color` | **OpenGL (`+Y`) Tangent Space** connected via `ShaderNodeNormalMap` (`space='TANGENT'`). |
| **Roughness** | `Non-Color` | Controls matte vs. glossy variation (prevents uniform plastic look). |
| **Metalness** | `Non-Color` | Pure black (`0.0`) for wood, brick, plaster, fabric, ceramic; pure white (`1.0`) only for raw metals. |

### UVs & Mandatory Baking Rule
- Run **Box / Cube Projection** (architecture/blocky props) or **Smart UV Project** (curved props) with **non-overlapping UV islands** and **consistent texel density** (e.g., `1.5–2.2 m` world UV scale for walls/floors, `0.6–1.0 m` for furniture/props).
- **Bake procedural shaders before export:** Roblox Studio cannot read Blender `Noise` / `Voronoi` / `ColorRamp` graphs. Bake `Diffuse`, `Roughness`, and `Normal` to **`1024×1024`** (props) or **`2048×2048`** (hero sets).
- **Free CC0 texture sources:**
  - **Poly Haven** (`https://polyhaven.com/textures`) — 1K–8K CC0 PBR packs + HDRIs
  - **ambientCG** (`https://ambientcg.com/`) — 2,000+ free CC0 PBR materials
  - **ShareTextures** (`https://www.sharetextures.com/`) — architectural interiors
  - Use **Node Wrangler** (`Ctrl+Shift+T` on a `Principled BSDF`) to auto-wire maps quickly.

### Blender 5.3 Notes & Safe Scene Reset
- **Never call `bpy.ops.wm.read_factory_settings()`** in automated scripts — clear `bpy.data.objects`, `meshes`, `materials`, `images`, `cameras`, `lights`, and extra `collections` manually.
- **Alpha-cutout foliage/cards (Blender 4/5 EEVEE + glTF `MASK` export):**
  - Link `albedo.Alpha` → `Principled BSDF.Alpha`.
  - Set `mat.surface_render_method = 'DITHERED'` (if present), `mat.blend_method = 'CLIP'` (if present), and `mat.alpha_threshold = 0.45`.
- **EEVEE preview engine check:**
  - `engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]`
  - `scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in engines else 'BLENDER_EEVEE_NEXT'`
  - Color management: `view_transform = 'AgX'`, `look = 'AgX - Medium High Contrast'`.

### Exact `.glb` Export Settings
1. Pack all images into the `.blend`: `bpy.ops.file.pack_all()`
2. Deselect everything, then select **ONLY `MESH` objects** (never export cameras, lights, or empty rigs).
3. Export with:
```python
bpy.ops.export_scene.gltf(
    filepath=str(glb_path),
    export_format='GLB',
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
)
```

---

## 4. Procedural Python Prop Template (`blender_blender` MCP)

Execute this template live via the **`blender_blender` MCP server (`execute_blender_code`)** — do **not** save/run it as a standalone headless Blender CLI script. It combines stylized blocky builders (`mat_pbr`, `_box`, `_cyl`, `_sphere`), box UVs, triangulation, and dual pivot support (`"bottom_center"` for floor props vs. `"grip_point"` for handheld props).

```python
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Euler

STUDS_TO_M = 0.28  # 1 Roblox stud = 0.28 m


def reset_scene_safely():
    """Clear scene data without calling read_factory_settings()."""
    for group in (
        bpy.data.objects,
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.cameras,
        bpy.data.lights,
    ):
        for item in list(group):
            group.remove(item, do_unlink=True)
    for col in list(bpy.data.collections):
        if col != bpy.context.scene.collection:
            bpy.data.collections.remove(col)

    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    return scene


def hex_rgba(h: str, a: float = 1.0):
    h = h.lstrip("#")
    return tuple(pow(int(h[i:i + 2], 16) / 255.0, 2.2) for i in (0, 2, 4)) + (a,)


def mat_pbr(name, col="#cccccc", rough=0.48, metal=0.0, coat=0.0, emit=None, emit_str=0.0, alpha=1.0):
    """Stylized solid Principled BSDF material (or base slot before baking)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba(col)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emit and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(emit)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = 'BLENDED'
    return m


def make_4map_pbr_mat(name, tex_dir: Path, prefix: str, normal_strength=1.0, alpha_mask=False, double_sided=False):
    """Wire Albedo (sRGB), Normal (OpenGL Non-Color), Roughness, and Metalness maps."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not double_sided
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def _tex(suffix, colorspace):
        n = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(tex_dir / f"{prefix}_{suffix}.png"), check_existing=True)
        img.colorspace_settings.name = colorspace
        n.image = img
        return n

    t_alb = _tex("albedo", "sRGB")
    t_rgh = _tex("roughness", "Non-Color")
    t_mtl = _tex("metalness", "Non-Color")
    t_nrm = _tex("normal", "Non-Color")

    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(t_mtl.outputs["Color"], bsdf.inputs["Metallic"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.space = 'TANGENT'
    nmap.inputs["Strength"].default_value = normal_strength
    nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if alpha_mask:
        nt.links.new(t_alb.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = 'DITHERED'
        if hasattr(m, "blend_method"):
            m.blend_method = 'CLIP'
        if hasattr(m, "alpha_threshold"):
            m.alpha_threshold = 0.45
    return m


def apply_box_uv(bm, scale=0.8):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            x, y, z = loop.vert.co
            if az >= ax and az >= ay:
                u, v = x, y
            elif ax >= ay and ax >= az:
                u, v = y, z
            else:
                u, v = x, z
            loop[uv_layer].uv = (u / scale, v / scale)


def finalize_mesh(name, bm, mat, col, pivot="bottom_center", grip_offset=(0.0, 0.0, 0.0), loc=(0.0, 0.0, 0.0), smooth=False):
    """Recalc normals, triangulate, and place origin at bottom-center or hand grip-point."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    if pivot == "bottom_center":
        min_z = min(v.co.z for v in bm.verts)
        cx = (min(v.co.x for v in bm.verts) + max(v.co.x for v in bm.verts)) * 0.5
        cy = (min(v.co.y for v in bm.verts) + max(v.co.y for v in bm.verts)) * 0.5
        bmesh.ops.translate(bm, vec=Vector((-cx, -cy, -min_z)), verts=bm.verts)
    elif pivot == "grip_point":
        bmesh.ops.translate(bm, vec=-Vector(grip_offset), verts=bm.verts)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
    obj.scale = Vector((1.0, 1.0, 1.0))
    if mat:
        obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    col.objects.link(obj)
    return obj


def _box(name, size, loc, mat, col, bevel=0.012, segs=2, uv_scale=0.8, pivot="bottom_center", grip_offset=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect='EDGES', clamp_overlap=True)
    apply_box_uv(bm, scale=uv_scale)
    return finalize_mesh(name, bm, mat, col, pivot=pivot, grip_offset=grip_offset, loc=loc, smooth=False)


def _cyl(name, radius, depth, loc, mat, col, segs=20, uv_scale=0.6, pivot="bottom_center", grip_offset=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    apply_box_uv(bm, scale=uv_scale)
    return finalize_mesh(name, bm, mat, col, pivot=pivot, grip_offset=grip_offset, loc=loc, smooth=True)


def _sphere(name, radius, loc, mat, col, segs=18, rings=10, uv_scale=0.6, pivot="bottom_center", grip_offset=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    apply_box_uv(bm, scale=uv_scale)
    return finalize_mesh(name, bm, mat, col, pivot=pivot, grip_offset=grip_offset, loc=loc, smooth=True)


def export_meshes_glb(objs, out_path: Path):
    bpy.ops.file.pack_all()
    bpy.ops.object.select_all(action='DESELECT')
    total_tris = 0
    for obj in objs:
        if obj.type == 'MESH':
            obj.select_set(True)
            total_tris += len(obj.data.polygons)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
    )
    return total_tris


def build_example_props(out_dir: Path):
    scene = reset_scene_safely()
    out_dir.mkdir(parents=True, exist_ok=True)
    col = scene.collection

    # Example A — Handheld Microphone (origin at grip center Z = 0.0)
    m_handle = mat_pbr("Mic_Handle_Matte", "#1e2028", rough=0.38)
    m_grille = mat_pbr("Mic_Grille_Metal", "#b0b4be", rough=0.22, metal=0.90)
    mic_parts = [
        _cyl("Prop_Mic_Handle", 0.028, 0.18, (0, 0, 0), m_handle, col, pivot="grip_point", grip_offset=(0, 0, 0)),
        _sphere("Prop_Mic_Grille", 0.056, (0, 0, 0.12), m_grille, col, pivot="grip_point", grip_offset=(0, 0, 0)),
    ]
    export_meshes_glb(mic_parts, out_dir / "prop_mic.glb")

    # Example B — Floor Prop Crate (bottom-center origin resting at Z = 0.0)
    m_wood = mat_pbr("Crate_Wood_Planks", "#8c6239", rough=0.72)
    crate = _box("Prop_Crate_Body", (0.70, 0.70, 0.70), (1.4, 0, 0), m_wood, col, bevel=0.018, segs=2, pivot="bottom_center")
    export_meshes_glb([crate], out_dir / "prop_crate.glb")
```

---

## 5. Roblox Studio Import & Hygiene Snippet (`Roblox_Studio` MCP)

After importing a `.glb` via **File → Import 3D** in Roblox Studio, run a cleanup snippet like this via the **`Roblox_Studio` MCP server (`execute_luau`)**:

```lua
local Workspace = game:GetService("Workspace")
local Lighting = game:GetService("Lighting")

local function prepareImportedAsset(model, opts)
	opts = opts or {}
	-- 1. Strip any unexpected scripts (security & hygiene)
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BaseScript") then
			d:Destroy()
		end
	end

	-- 2. Verify stud scale if a target width in meters is provided
	if opts.expectedWidthMeters and opts.referencePartName then
		local ref = model:FindFirstChild(opts.referencePartName, true)
		if ref and ref:IsA("BasePart") then
			local targetStuds = opts.expectedWidthMeters / 0.28
			local curWidth = math.max(ref.Size.X, ref.Size.Z)
			if curWidth > 0 and math.abs(targetStuds / curWidth - 1.0) > 0.05 then
				model:ScaleTo(model:GetScale() * (targetStuds / curWidth))
			end
		end
	end

	-- 3. Configure Anchor, Collisions, DoubleSided & Accent Materials
	local isHandheld = opts.isHandheld == true
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BasePart") then
			d.Anchored = not isHandheld
			local n = d.Name
			if d:IsA("MeshPart") and (n:find("FoliageCards") or n:find("LeafCards") or n:find("Canvas")) then
				pcall(function() d.DoubleSided = true end)
			end
			if n:find("_Glass") then
				d.Material = Enum.Material.Glass
				d.Transparency = 0.82
				d.CanCollide = false
			elseif n:find("_Bulb") or n:find("_Screen") then
				d.Material = Enum.Material.Neon
				d.CanCollide = not isHandheld
			elseif isHandheld or n:find("FoliageCards") or n:find("LeafCards") then
				d.CanCollide = false
			else
				d.CanCollide = true
			end
		end
	end

	-- 4. Lift static floor sets at least +0.08 studs above Baseplate (prevents z-fighting)
	if not isHandheld and opts.floorLiftStuds then
		local cf, size = model:GetBoundingBox()
		local baseplate = Workspace:FindFirstChild("Baseplate")
		local groundY = (baseplate and baseplate:IsA("BasePart")) and (baseplate.Position.Y + baseplate.Size.Y / 2) or 0
		local minY = cf.Position.Y - size.Y / 2
		model:PivotTo(model:GetPivot() + Vector3.new(0, (groundY + opts.floorLiftStuds) - minY, 0))
	end
end

-- Balanced Studio lighting for PBR sets (prevents white blowout)
Lighting.Technology = Enum.Technology.Future
Lighting.ClockTime = 14.5
Lighting.Brightness = 0.90
Lighting.ExposureCompensation = -0.85
```

For **handheld props**, parent the prop under the character model, keep `Anchored = false`, `CanCollide = false`, `Massless = true`, and weld its grip root to `RightHand` via a `RigidConstraint` using `RightHand.RightGripAttachment` (or position it directly each frame in `poseRig` using `r.rHand.CFrame * gripOffsetCF`).

---

## 6. Pre-Export & Post-Import Verification Checklist

- [ ] Units set to `METRIC`, `scale_length = 1.0`, dimensions converted via `1 stud = 0.28 m`
- [ ] Forward axis is `-Y` in Blender (`-Z` in Studio), up is `+Z` in Blender (`+Y` in Studio)
- [ ] Pivot placed at **bottom-center** (floor/set) or **grip-point** (handheld)
- [ ] Stylized beveled geometry (`2–3` bevel segments), no wasted `Subdivision Surface`
- [ ] Separate named material slot per surface; `*_Glass`, `*_Bulb`, `*_Screen`, `*_FoliageCards` suffixes used where needed
- [ ] Non-overlapping Box/Smart UVs with consistent texel density
- [ ] All procedural shaders baked to `1K`/`2K` image textures; 4-map PBR wired (`Albedo` `sRGB`, `Normal`/`Roughness`/`Metalness` `Non-Color`)
- [ ] Transforms applied, normals recalculated, meshes triangulated, each mesh `< 10k` tris (`< 15k` ceiling)
- [ ] Images packed (`pack_all`), ONLY `MESH` objects selected (no cameras/lights), exported as `.glb` with `export_yup=True`
- [ ] In Studio: `BaseScript`s stripped, stud scale verified, `Anchored` & `CanCollide` set cleanly, static floors lifted `>= +0.08` above `Baseplate`, `DoubleSided` set on cards, balanced `Future` lighting verified via Edit-mode `screen_capture`
