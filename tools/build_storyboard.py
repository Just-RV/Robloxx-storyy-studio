#!/usr/bin/env python3
"""build_storyboard.py — Hybrid Visual Storyboard Approval Gate for Roblox-storyys-studio.

Supports the stage-folder layout automatically:
  reels/<name>/02_plan/shots.json
  reels/<name>/04_raw/raw_studio_capture.mp4
  -> writes reels/<name>/04_raw/capture_meta.json
  -> writes reels/<name>/05_storyboard/{storyboard.html, sheet_01.jpg.., frames/}

Also falls back to flat reel folders if shots.json sits at <reel_dir> root.
Uses a 36px bottom inset when auto-cropping to completely strip Roblox Studio's
Command Bar hint text (e.g. "use Ctrl+Up/Down for History").
"""

import argparse
import concurrent.futures
import html
import json
import os
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def resolve_paths(reel_dir: Path, raw_override: str | None):
    if (reel_dir / "02_plan" / "shots.json").exists():
        shots_path = reel_dir / "02_plan" / "shots.json"
        raw_dir = reel_dir / "04_raw"
        sb_dir = reel_dir / "05_storyboard"
        meta_path = raw_dir / "capture_meta.json"
    else:
        shots_path = reel_dir / "shots.json"
        raw_dir = reel_dir
        sb_dir = reel_dir / "storyboard"
        meta_path = reel_dir / "capture_meta.json"
    if raw_override:
        raw_path = Path(raw_override) if os.path.isabs(raw_override) else (reel_dir / raw_override)
    else:
        raw_path = raw_dir / "raw_studio_capture.mp4"
    return shots_path, raw_path, meta_path, sb_dir


def ffprobe_size(video_path: Path) -> tuple[int, int, float]:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height:format=duration",
            "-of",
            "json",
            str(video_path),
        ],
        text=True,
    )
    info = json.loads(out)
    st = info["streams"][0]
    return int(st["width"]), int(st["height"]), float(info["format"]["duration"])


def detect_start_and_crop(raw_path: Path, max_scan: float = 120.0, bottom_inset: int = 36) -> tuple[float, str, str]:
    vid_w, vid_h, vid_dur = ffprobe_size(raw_path)
    scan_s = min(max_scan, vid_dur)
    sw = 192
    sh = max(2, (round(vid_h * sw / vid_w) // 2) * 2)
    fps = 30

    buf = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-t",
            f"{scan_s:.3f}",
            "-i",
            str(raw_path),
            "-vf",
            f"fps={fps},scale={sw}:{sh}:flags=area",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    arr = np.frombuffer(buf, np.uint8).reshape(-1, sh, sw, 3)
    inner = arr[:, int(sh * 0.25) : int(sh * 0.85), int(sw * 0.05) : int(sw * 0.95), :]

    mag_idx = np.where(((inner[:, :, :, 0] > 200) & (inner[:, :, :, 2] > 200) & (inner[:, :, :, 1] < 70)).mean(axis=(1, 2)) > 0.25)[0]
    black_idx = np.where(inner.mean(axis=(1, 2, 3)) < 2.5)[0]

    marker_kind = None
    first_b = last_b = None
    if len(mag_idx) > 0:
        marker_kind = "magenta"
        mag_end = int(mag_idx[-1])
        after_mag = black_idx[black_idx > mag_end]
        if len(after_mag) > 0:
            first_b = last_b = int(after_mag[0])
            for k in after_mag[1:]:
                if int(k) <= last_b + 2:
                    last_b = int(k)
                else:
                    break
        else:
            first_b, last_b = int(mag_idx[0]), mag_end
    elif len(black_idx) > 0:
        marker_kind = "black"
        first_b = last_b = int(black_idx[0])
        for k in black_idx[1:]:
            if int(k) <= last_b + 2:
                last_b = int(k)
            else:
                break
    else:
        raise RuntimeError(f"Could not detect magenta or black sync cover in first {scan_s:.1f}s of {raw_path}.")

    film_start = round((last_b + 1) / fps, 3)
    mid_t = (first_b + last_b) / (2.0 * fps)

    full_buf = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{mid_t:.3f}",
            "-i",
            str(raw_path),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    full = np.frombuffer(full_buf, np.uint8).reshape(vid_h, vid_w, 3)
    if marker_kind == "magenta" and (full[:, :, 0].mean() > 100 and full[:, :, 1].mean() < 80):
        px_mask = (full[:, :, 0] > 180) & (full[:, :, 2] > 180) & (full[:, :, 1] < 80)
    else:
        px_mask = (full[:, :, 0] < 6) & (full[:, :, 1] < 6) & (full[:, :, 2] < 6)

    ys, xs = np.where(px_mask)
    if len(xs) == 0:
        raise RuntimeError(f"Sync frame at {mid_t:.3f}s had no matching pixels.")

    # Extra bottom_inset (default 36px) removes Roblox Studio's Command Bar hint bar
    x0 = max(0, int(xs.min()) + 6)
    x1 = min(vid_w - 1, int(xs.max()) - 6)
    y0 = max(0, int(ys.min()) + 4)
    y1 = min(vid_h - 1, int(ys.max()) - bottom_inset)
    cw = max(2, ((x1 - x0) // 2) * 2)
    ch = max(2, ((y1 - y0) // 2) * 2)
    return film_start, f"{cw}:{ch}:{x0}:{y0}", marker_kind


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/calibrib.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def sample_times_for_shot(t0: float, t1: float) -> list[tuple[str, float]]:
    dur = max(0.08, t1 - t0)
    lo = t0 + min(0.04, dur * 0.1)
    hi = t1 - min(0.04, dur * 0.1)
    if dur > 3.0:
        pts = [("Start", t0 + 0.12), ("Mid 1", t0 + 0.35 * dur), ("Mid 2", t0 + 0.68 * dur), ("End", t1 - 0.12)]
    else:
        pts = [("Start", t0 + 0.12), ("Middle", t0 + 0.50 * dur), ("End", t1 - 0.12)]
    return [(lbl, round(max(lo, min(hi, ts)), 3)) for lbl, ts in pts]


def extract_frame(raw_path: Path, abs_time: float, out_path: Path, crop_str: str, rotate: str) -> None:
    cw = int(crop_str.split(":")[0])
    ch = int(crop_str.split(":")[1])
    turn = "transpose=1" if rotate == "cw" else "transpose=2"
    vf = (
        f"crop={crop_str},delogo=x=1:y=1:w={min(195, cw-4)}:h={min(68, ch-4)},"
        f"{turn},scale=360:640:force_original_aspect_ratio=increase:flags=lanczos,crop=360:640"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", f"{abs_time:.3f}", "-i", str(raw_path), "-frames:v", "1", "-vf", vf, "-q:v", "3", str(out_path)],
        check=True,
    )


def build_contact_sheets(shot_entries: list[dict], sb_dir: Path, per_sheet: int = 5) -> list[str]:
    fw, fh, pad_x, pad_y, hdr_h, row_lbl_h = 270, 480, 14, 14, 52, 26
    sheet_w = pad_x + 4 * (fw + pad_x)
    f_title, f_sub, f_tag = load_font(22, True), load_font(16, False), load_font(15, True)
    names = []
    for s_idx in range(0, len(shot_entries), per_sheet):
        group = shot_entries[s_idx : s_idx + per_sheet]
        row_h = hdr_h + fh + row_lbl_h + pad_y
        canvas = Image.new("RGB", (sheet_w, pad_y + len(group) * row_h), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        for r, entry in enumerate(group):
            y0 = pad_y + r * row_h
            draw.rounded_rectangle([pad_x - 4, y0 - 4, sheet_w - pad_x + 4, y0 + hdr_h + fh + row_lbl_h + 2], radius=10, fill=(28, 31, 40), outline=(52, 58, 72), width=2)
            hdr = f"Shot {entry['n']:02d}  |  {entry['start']:.2f}s - {entry['end']:.2f}s ({entry['dur']:.2f}s)"
            if entry.get("sfxTag"):
                hdr += f"  |  SFX: {entry['sfxTag']}"
            line_clean = entry["line"].strip()
            if len(line_clean) > 78:
                line_clean = line_clean[:75] + "..."
            draw.text((pad_x + 8, y0 + 4), hdr, font=f_title, fill=(255, 218, 77))
            draw.text((pad_x + 8, y0 + 29), line_clean, font=f_sub, fill=(215, 222, 235))
            swatch = entry.get("speakerColor") or "#FFD84D"
            try:
                sc = tuple(int(swatch.lstrip("#")[j : j + 2], 16) for j in (0, 2, 4))
            except Exception:
                sc = (255, 216, 77)
            draw.ellipse([sheet_w - pad_x - 28, y0 + 12, sheet_w - pad_x - 10, y0 + 30], fill=sc)
            fy = y0 + hdr_h
            for fi, fr in enumerate(entry["frames"]):
                fx = pad_x + fi * (fw + pad_x)
                im = Image.open(fr["abs_path"]).convert("RGB").resize((fw, fh), Image.Resampling.LANCZOS)
                canvas.paste(im, (fx, fy))
                draw.text((fx + 6, fy + fh + 4), f"{fr['label']}  ({fr['t']:.2f}s)", font=f_tag, fill=(170, 182, 204))
        out_name = f"sheet_{(s_idx // per_sheet) + 1:02d}.jpg"
        canvas.save(sb_dir / out_name, quality=90)
        names.append(out_name)
    return names


def build_html(reel_name: str, shot_entries: list[dict], sheet_names: list[str], meta: dict, total_frames: int, sb_dir: Path) -> Path:
    cards, lb_items = [], []
    for entry in shot_entries:
        n = entry["n"]
        sc = html.escape(entry.get("speakerColor") or "#FFD84D")
        sfx = f'<span class="pill sfx">SFX: {html.escape(entry["sfxTag"])} (+{entry.get("sfxAt",0):.2f}s)</span>' if entry.get("sfxTag") else ""
        fr_html = []
        for fr in entry["frames"]:
            gi = len(lb_items)
            lb_items.append({"src": fr["rel_path"], "cap": f"Shot {n:02d} • {fr['label']} ({fr['t']:.2f}s) — {entry['line']}"})
            fr_html.append(f'<div class="frame" onclick="openLB({gi})"><img src="{html.escape(fr["rel_path"])}" loading="lazy"><div class="ftag"><span>{html.escape(fr["label"])}</span><span>{fr["t"]:.2f}s</span></div></div>')
        cols = "cols-4" if len(entry["frames"]) == 4 else "cols-3"
        cards.append(f"""
        <section class="card" id="shot-{n}" data-shot="{n}">
          <div class="card-head">
            <div class="head-left"><span class="swatch" style="background:{sc}"></span><span class="shot-num">Shot {n:02d}</span><span class="pill time">{entry['start']:.2f}s – {entry['end']:.2f}s ({entry['dur']:.2f}s)</span>{sfx}</div>
            <label class="flag-wrap"><input type="checkbox" class="flag-cb" data-shot="{n}"><span>Flag for fix</span></label>
          </div>
          <p class="line">{html.escape(entry['line'])}</p>
          <div class="frames {cols}">{''.join(fr_html)}</div>
          <input type="text" class="note" data-shot="{n}" placeholder="Optional fix note for Shot {n:02d}...">
        </section>""")
    sheets_links = " ".join(f'<a class="sheet-link" href="{html.escape(s)}" target="_blank">{html.escape(s)}</a>' for s in sheet_names)
    dur_total = shot_entries[-1]["end"] if shot_entries else 0.0
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Storyboard — {html.escape(reel_name)}</title>
<style>
:root{{--bg:#0f1117;--card:#1c202c;--border:#2e3445;--text:#eef1f7;--muted:#98a2b8;--accent:#ffd84d;--danger:#ff5c6c}}
*{{box-sizing:border-box}}body{{margin:0;font-family:"Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--text)}}
header{{position:sticky;top:0;z-index:50;background:rgba(15,17,23,.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--border);padding:12px 20px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}}
.h-title{{font-size:18px;font-weight:800}}.h-meta{{font-size:12.5px;color:var(--muted);display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
.btn{{border:1px solid var(--border);background:#262c3d;color:var(--text);padding:7px 14px;border-radius:8px;font-size:13px;font-weight:600;cursor:pointer}}
.btn-primary{{background:var(--accent);color:#111;border-color:var(--accent)}}
.sheet-link{{font-size:12px;color:#8ec5ff;text-decoration:none;padding:3px 7px;border:1px solid var(--border);border-radius:6px}}
main{{max-width:1180px;margin:18px auto 60px;padding:0 18px;display:flex;flex-direction:column;gap:16px}}
.card{{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:14px 16px}}
.card.flagged{{border-color:var(--danger);box-shadow:0 0 0 1px rgba(255,92,108,.35)}}
.card-head,.head-left{{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:space-between}}
.swatch{{width:11px;height:11px;border-radius:50%}}.shot-num{{font-weight:800;color:var(--accent)}}
.pill{{font-size:11.5px;padding:2px 8px;border-radius:999px;background:#272d3e;color:#c9d2e6;border:1px solid #353d54}}
.pill.sfx{{color:#9be7ff;border-color:#2f5168;background:#1a2d3a}}
.flag-wrap{{display:flex;align-items:center;gap:6px;font-size:12.5px;font-weight:600;cursor:pointer}}.card.flagged .flag-wrap{{color:var(--danger)}}
.line{{margin:8px 0 12px;font-size:14.5px}}.frames{{display:grid;gap:12px}}
.frames.cols-3{{grid-template-columns:repeat(3,minmax(0,1fr))}}.frames.cols-4{{grid-template-columns:repeat(4,minmax(0,1fr))}}
.frame{{background:#10131a;border:1px solid #2b3142;border-radius:9px;overflow:hidden;cursor:zoom-in}}
.frame img{{width:100%;display:block;aspect-ratio:9/16;object-fit:cover}}
.ftag{{display:flex;justify-content:space-between;padding:5px 8px;font-size:11.5px;color:var(--muted);background:#151822}}
.note{{margin-top:10px;width:100%;padding:8px 10px;border-radius:8px;border:1px solid var(--border);background:#12151e;color:var(--text)}}
#lightbox{{position:fixed;inset:0;background:rgba(7,8,12,.94);z-index:100;display:none;flex-direction:column;align-items:center;justify-content:center;gap:12px}}
#lightbox.open{{display:flex}}#lightbox img{{max-height:82vh;max-width:92vw;border-radius:10px}}
#toast{{position:fixed;bottom:20px;right:20px;background:#19c37d;color:#071b11;font-weight:700;padding:10px 16px;border-radius:9px;opacity:0;transition:.2s}}#toast.show{{opacity:1}}
</style></head><body>
<header><div><div class="h-title">Storyboard — {html.escape(reel_name)}</div>
<div class="h-meta"><span>{len(shot_entries)} shots • {total_frames} frames • {dur_total:.2f}s • start {meta['film_start']:.3f}s • crop {html.escape(meta['crop'])}</span>{sheets_links}</div></div>
<div><span id="flag-count" class="pill">0 flagged</span> <button class="btn" id="clear-btn">Clear</button> <button class="btn btn-primary" id="copy-btn">Copy Flagged Shots</button></div></header>
<main>{''.join(cards)}</main>
<div id="lightbox" onclick="if(event.target===this)closeLB()"><img id="lb-img"><div id="lb-cap"></div><div><button class="btn" onclick="stepLB(-1)">← Prev</button> <button class="btn" onclick="closeLB()">Close</button> <button class="btn" onclick="stepLB(1)">Next →</button></div></div>
<div id="toast"></div>
<script>
const ITEMS={json.dumps(lb_items,ensure_ascii=False)},KEY="sb_"+{json.dumps(reel_name)};let idx=0;
function openLB(i){{idx=(i+ITEMS.length)%ITEMS.length;lbImg.src=ITEMS[idx].src;lbCap.textContent=ITEMS[idx].cap;lightbox.classList.add("open")}}
function closeLB(){{lightbox.classList.remove("open")}}function stepLB(d){{openLB(idx+d)}}
const lbImg=document.getElementById("lb-img"),lbCap=document.getElementById("lb-cap"),lightbox=document.getElementById("lightbox");
document.addEventListener("keydown",e=>{{if(!lightbox.classList.contains("open"))return;if(e.key==="Escape")closeLB();if(e.key==="ArrowLeft")stepLB(-1);if(e.key==="ArrowRight")stepLB(1)}});
function toast(m){{const t=document.getElementById("toast");t.textContent=m;t.classList.add("show");setTimeout(()=>t.classList.remove("show"),2000)}}
function save(){{const s={{}};document.querySelectorAll(".card").forEach(c=>{{const cb=c.querySelector(".flag-cb"),nt=c.querySelector(".note");if(cb.checked||nt.value.trim())s[c.dataset.shot]={{f:cb.checked,note:nt.value}};c.classList.toggle("flagged",cb.checked)}});localStorage.setItem(KEY,JSON.stringify(s));document.getElementById("flag-count").textContent=document.querySelectorAll(".flag-cb:checked").length+" flagged"}}
(function load(){{let s={{}};try{{s=JSON.parse(localStorage.getItem(KEY)||"{{}}")}}catch{{}}document.querySelectorAll(".card").forEach(c=>{{const d=s[c.dataset.shot];if(d){{c.querySelector(".flag-cb").checked=!!d.f;c.querySelector(".note").value=d.note||"";c.classList.toggle("flagged",!!d.f)}}}});document.getElementById("flag-count").textContent=document.querySelectorAll(".flag-cb:checked").length+" flagged"}})();
document.querySelectorAll(".flag-cb,.note").forEach(e=>{{e.addEventListener("input",save);e.addEventListener("change",save)}});
document.getElementById("clear-btn").onclick=()=>{{document.querySelectorAll(".flag-cb").forEach(c=>c.checked=false);document.querySelectorAll(".note").forEach(n=>n.value="");save();toast("Cleared")}};
document.getElementById("copy-btn").onclick=async()=>{{const l=[];document.querySelectorAll(".card").forEach(c=>{{const cb=c.querySelector(".flag-cb"),nt=c.querySelector(".note").value.trim();if(cb.checked||nt)l.push(`- Shot ${{String(c.dataset.shot).padStart(2,"0")}} (${{c.querySelector(".pill.time").textContent}}): ${{nt||"Needs fix"}}`)}});const t=l.length?"Storyboard fixes for {reel_name}:\\n"+l.join("\\n"):"Storyboard approved for {reel_name} — no flagged shots!";try{{await navigator.clipboard.writeText(t);toast(l.length?`Copied ${{l.length}} flag(s)`:"Copied approval!")}}catch{{prompt("Copy:",t)}}}};
</script></body></html>"""
    out = sb_dir / "storyboard.html"
    out.write_text(page, encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Build upright 9:16 storyboard frames, JPG sheets, and HTML review page.")
    ap.add_argument("reel_dir", help="Reel directory (reels/<name>/)")
    ap.add_argument("--raw", default=None, help="Optional override raw video path")
    ap.add_argument("--start", type=float, default=None, help="Manual film start (s)")
    ap.add_argument("--crop", default=None, help="Manual crop W:H:X:Y")
    ap.add_argument("--rotate", choices=["ccw", "cw"], default="ccw")
    ap.add_argument("--bottom-inset", type=int, default=36, help="Pixels trimmed from bottom to remove Command Bar hint")
    ap.add_argument("--max-scan", type=float, default=120.0)
    args = ap.parse_args()

    reel_dir = Path(args.reel_dir).resolve()
    shots_path, raw_path, meta_path, sb_dir = resolve_paths(reel_dir, args.raw)
    if not raw_path.exists():
        raise SystemExit(f"Raw video not found: {raw_path}")
    if not shots_path.exists():
        raise SystemExit(f"shots.json not found: {shots_path}")

    shots = json.loads(shots_path.read_text(encoding="utf-8"))
    if args.start is not None and args.crop is not None:
        film_start, crop_str, marker_kind = args.start, args.crop, "manual"
    else:
        ds, dc, dk = detect_start_and_crop(raw_path, max_scan=args.max_scan, bottom_inset=args.bottom_inset)
        film_start = args.start if args.start is not None else ds
        crop_str = args.crop if args.crop is not None else dc
        marker_kind = "manual" if (args.start is not None or args.crop is not None) else dk

    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta = {"raw_file": str(raw_path), "film_start": film_start, "crop": crop_str, "rotate": args.rotate, "marker_kind": marker_kind}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"capture_meta.json -> {meta_path} (start={film_start:.3f}s, crop={crop_str})")

    frames_dir = sb_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in list(frames_dir.glob("*.jpg")) + list(sb_dir.glob("sheet_*.jpg")):
        old.unlink()

    jobs, entries = [], []
    for s in shots:
        n, t0, t1 = int(s["n"]), float(s["start"]), float(s["end"])
        fr_list = []
        for fi, (lbl, t_rel) in enumerate(sample_times_for_shot(t0, t1)):
            fname = f"shot_{n:02d}_{fi+1}.jpg"
            ap_img = frames_dir / fname
            jobs.append((raw_path, film_start + t_rel, ap_img, crop_str, args.rotate))
            fr_list.append({"label": lbl, "t": t_rel, "abs_path": ap_img, "rel_path": f"frames/{fname}"})
        entries.append({"n": n, "start": t0, "end": t1, "dur": round(t1 - t0, 3), "line": s.get("line", ""), "sfxTag": s.get("sfxTag"), "sfxAt": s.get("sfxAt", 0.0), "speakerColor": s.get("speakerColor"), "frames": fr_list})

    print(f"Extracting {len(jobs)} frames across {len(entries)} shots...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for f in [ex.submit(extract_frame, *j) for j in jobs]:
            f.result()

    sheets = build_contact_sheets(entries, sb_dir, per_sheet=5)
    out_html = build_html(reel_dir.name, entries, sheets, meta, len(jobs), sb_dir)
    print(f"Sheets ({len(sheets)}): {', '.join(sheets)}")
    print(f"HTML   -> {out_html}")


if __name__ == "__main__":
    main()
