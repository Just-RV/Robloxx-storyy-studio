#!/usr/bin/env python3
"""assemble_short.py — Build final 1080x1920 60fps Short with word captions, SFX & -14 LUFS mastering.

Reads from reels/<name>/:
  02_plan/voiceover_synced.wav, transcript_timestamps.json, shots.json
  04_raw/capture_meta.json, raw_studio_capture.mp4
Writes to reels/<name>/06_final/:
  captions.ass, final_short_1080x1920.mp4, qa_sheet.jpg

Usage:
  python tools/assemble_short.py reels/<name> [--bed ambience|wind|night|none]
         [--music FILE --music-db -18] [--words-per-line 3] [--lufs -14] [--no-captions]
"""

import argparse
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = ROOT / "assets" / "sfx"
W, H, FPS = 1080, 1920, 60


def fmt_ass_time(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int((t // 60) % 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def hex_to_ass(hex_col: str | None) -> str:
    if not hex_col:
        return "&H004DD8FF&"
    h = hex_col.strip().lstrip("#").upper()
    if len(h) != 6:
        return "&H004DD8FF&"
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&"


def color_for_time(t: float, shots: list[dict]) -> str:
    if not shots:
        return "&H004DD8FF&"
    for s in shots:
        if (float(s["start"]) - 0.05) <= t < (float(s["end"]) + 0.05):
            return hex_to_ass(s.get("speakerColor"))
    best = min(shots, key=lambda s: abs(t - ((float(s["start"]) + float(s["end"])) / 2)))
    return hex_to_ass(best.get("speakerColor"))


def write_captions_ass(words: list[dict], shots: list[dict], out_path: Path, per_line: int = 3) -> int:
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = (
            nxt is None
            or len(cur) >= per_line
            or w["word"].endswith((".", ",", "!", "?", ";", ":"))
            or (float(nxt["start"]) - float(w["end"])) > 0.35
        )
        if brk:
            chunks.append(cur)
            cur = []

    ass = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {W}",
        f"PlayResY: {H}",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Cap,Arial Black,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,7,3,2,70,70,420,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for ci, ch in enumerate(chunks):
        nxt_ch = chunks[ci + 1] if ci + 1 < len(chunks) else None
        end = min(float(ch[-1]["end"]) + 0.12, float(nxt_ch[0]["start"]) if nxt_ch else float("inf"))
        for j, w in enumerate(ch):
            t0 = float(w["start"])
            t1 = float(ch[j + 1]["start"]) if j + 1 < len(ch) else end
            col = color_for_time(t0, shots)
            parts = []
            for k, x in enumerate(ch):
                txt = x["word"].replace("{", "").replace("}", "").replace("\\", "").upper()
                if k == j:
                    parts.append(f"{{\\c{col}\\fscx112\\fscy112}}{txt}{{\\r}}")
                else:
                    parts.append(txt)
            ass.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},Cap,,0,0,0,,{{\\fad(40,0)}}{' '.join(parts)}")
    out_path.write_text("\n".join(ass) + "\n", encoding="utf-8")
    return len(chunks)


def build_qa_sheet(video_path: Path, dur: float, out_path: Path, count: int = 9) -> None:
    tmp = out_path.parent / "_qa_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    inputs = []
    for i in range(count):
        ts = max(0.2, min(dur - 0.3, (i + 0.5) * dur / count))
        img = tmp / f"q_{i}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.3f}", "-i", str(video_path), "-frames:v", "1", "-vf", "scale=270:480", str(img)], check=True)
        inputs += ["-i", str(img)]
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", f"hstack=inputs={count}", str(out_path)], check=True)
    for f in tmp.glob("*.jpg"):
        f.unlink()
    tmp.rmdir()


def main() -> None:
    ap = argparse.ArgumentParser(description="Assemble final 1080x1920 60fps Short with captions, SFX, and -14 LUFS mastering.")
    ap.add_argument("reel_dir", help="Reel directory (reels/<name>/)")
    ap.add_argument("--bed", default="ambience", help="Ambient bed tag (ambience|wind|night|none)")
    ap.add_argument("--bed-db", type=float, default=-24.0)
    ap.add_argument("--sfx-db", type=float, default=0.0)
    ap.add_argument("--music", default=None, help="Optional licensed music file")
    ap.add_argument("--music-db", type=float, default=-18.0)
    ap.add_argument("--words-per-line", type=int, default=3)
    ap.add_argument("--lufs", type=float, default=-14.0, help="Target integrated loudness in LUFS (default: -14)")
    ap.add_argument("--no-captions", action="store_true")
    args = ap.parse_args()

    reel_dir = Path(args.reel_dir).resolve()
    plan_dir = reel_dir / "02_plan"
    raw_dir = reel_dir / "04_raw"
    final_dir = reel_dir / "06_final"
    final_dir.mkdir(parents=True, exist_ok=True)

    meta = json.loads((raw_dir / "capture_meta.json").read_text(encoding="utf-8"))
    ts_data = json.loads((plan_dir / "transcript_timestamps.json").read_text(encoding="utf-8"))
    shots = json.loads((plan_dir / "shots.json").read_text(encoding="utf-8"))
    manifest = json.loads((SFX_DIR / "sfx_manifest.json").read_text(encoding="utf-8"))

    raw_video = Path(meta["raw_file"])
    vo_path = plan_dir / "voiceover_synced.wav"
    words = ts_data.get("words", [])
    dur = float(ts_data.get("duration") or shots[-1]["end"])
    crop_str = meta["crop"]
    cw = int(crop_str.split(":")[0])
    ch = int(crop_str.split(":")[1])
    turn = "transpose=1" if meta.get("rotate") == "cw" else "transpose=2"

    ass_path = final_dir / "captions.ass"
    n_lines = write_captions_ass(words, shots, ass_path, per_line=args.words_per_line)
    print(f"captions.ass: {len(words)} words in {n_lines} lines")

    # Audio filter graph
    inputs = ["-i", str(vo_path)]
    parts = ["[1:a]aresample=48000,aformat=channel_layouts=stereo[vo]"]
    mix = ["[vo]"]
    idx = 2

    if args.bed != "none" and args.bed in manifest["tags"]:
        bed_file = SFX_DIR / manifest["tags"][args.bed]["files"][0]
        inputs += ["-stream_loop", "-1", "-i", str(bed_file)]
        parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur},volume={args.bed_db}dB,afade=t=in:d=1,afade=t=out:st={max(0.0, dur-1.5)}:d=1.5[bed]")
        mix.append("[bed]")
        idx += 1

    if args.music:
        inputs += ["-i", str(Path(args.music).resolve())]
        parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur},volume={args.music_db}dB,afade=t=out:st={max(0.0, dur-2.0)}:d=2[mus]")
        mix.append("[mus]")
        idx += 1

    cues = 0
    for s in shots:
        tag = s.get("sfxTag") and manifest["tags"].get(s["sfxTag"])
        if not tag:
            continue
        at_ms = int(round(max(0.0, float(s["start"]) + float(s.get("sfxAt", 0.0))) * 1000))
        gain = float(tag.get("gain_db", -10)) + args.sfx_db
        inputs += ["-i", str(SFX_DIR / tag["files"][0])]
        parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB,adelay={at_ms}|{at_ms}[s{idx}]")
        mix.append(f"[s{idx}]")
        idx += 1
        cues += 1

    # Mix + loudnorm to target LUFS (default -14 LUFS for Shorts/Reels)
    parts.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,loudnorm=I={args.lufs}:TP=-1.0:LRA=11[a]")

    cap_vf = "" if args.no_captions else ",subtitles=captions.ass"
    vf = (
        f"[0:v]crop={crop_str},delogo=x=1:y=1:w={min(195, cw-4)}:h={min(68, ch-4)},"
        f"{turn},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={W}:{H},fps={FPS},unsharp=5:5:0.45,eq=contrast=1.04:saturation=1.05{cap_vf}[v]"
    )

    out_mp4 = final_dir / "final_short_1080x1920.mp4"
    cmd = (
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{float(meta['film_start']):.3f}", "-t", f"{dur:.3f}", "-i", str(raw_video)]
        + inputs
        + ["-filter_complex", vf + ";" + ";".join(parts), "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", "-movflags", "+faststart", str(out_mp4)]
    )
    print(f"Rendering {out_mp4.name} ({dur:.2f}s, {cues} SFX cues, target {args.lufs} LUFS)...", flush=True)
    subprocess.run(cmd, cwd=str(final_dir), check=True)

    qa_sheet = final_dir / "qa_sheet.jpg"
    build_qa_sheet(out_mp4, dur, qa_sheet, count=9)
    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,codec_name:format=duration,size", "-of", "default=noprint_wrappers=1", str(out_mp4)],
        text=True,
    ).strip()
    vol = subprocess.run(["ffmpeg", "-v", "info", "-i", str(out_mp4), "-af", "volumedetect", "-f", "null", "NUL" if os.name == "nt" else "/dev/null"], capture_output=True, text=True)
    vol_lines = [ln.strip() for ln in vol.stderr.splitlines() if "mean_volume" in ln or "max_volume" in ln]
    print("=== QA SUMMARY ===")
    print(probe)
    for ln in vol_lines:
        print(ln)
    print(f"QA Sheet -> {qa_sheet}")
    print(f"FINAL    -> {out_mp4}")


if __name__ == "__main__":
    main()
