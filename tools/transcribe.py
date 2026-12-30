#!/usr/bin/env python3
"""transcribe.py — Voiceover audio -> 48kHz WAV + word-level timestamps JSON.

Upgraded from roblox-reel-studio/tools/transcribe_vo.py:
  - Defaults to --speed 1.0 (preserves exact voiceover delivery).
  - Automatically merges split comma-number tokens (e.g. "10" + ",000" -> "10,000").
  - Writes voiceover_synced.wav and transcript_timestamps.json to --out.

Usage:
  python tools/transcribe.py reels/<name>/01_input/voice_raw.wav --out reels/<name>/02_plan --prompt "Names, slang"
"""
import argparse
import json
import os
import subprocess
import numpy as np
import soundfile as sf

SR = 48000


def load_audio(path: str) -> np.ndarray:
    b = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(b, np.float32).copy()


_model = None


def words_of(audio: np.ndarray, prompt: str | None = None) -> list[dict]:
    global _model
    from faster_whisper import WhisperModel

    if _model is None:
        _model = WhisperModel("small.en", device="cpu", compute_type="int8")
    a16 = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-f", "f32le", "-ar", "16000", "-"],
        input=audio.astype(np.float32).tobytes(),
        capture_output=True,
        check=True,
    ).stdout
    segs, _ = _model.transcribe(
        np.frombuffer(a16, np.float32),
        word_timestamps=True,
        language="en",
        vad_filter=False,
        initial_prompt=prompt,
    )
    raw = [{"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)} for s in segs for w in s.words]
    return merge_comma_numbers(raw)


def merge_comma_numbers(words: list[dict]) -> list[dict]:
    merged = []
    i = 0
    while i < len(words):
        w = dict(words[i])
        while i + 1 < len(words) and words[i + 1]["word"].startswith(",000"):
            w["word"] = w["word"] + words[i + 1]["word"]
            w["end"] = words[i + 1]["end"]
            i += 1
        merged.append(w)
        i += 1
    return merged


def trim_pauses(audio: np.ndarray, words: list[dict], keep: float = 0.25, lead: float = 0.15) -> np.ndarray:
    if not words:
        return audio
    parts = []
    cur = max(0.0, words[0]["start"] - lead)
    for a, b in zip(words, words[1:] + [None]):
        end = a["end"]
        if b is None:
            parts.append(audio[int(cur * SR) : int(min(len(audio) / SR, end + 0.35) * SR)])
            break
        if (b["start"] - end) > keep + 0.05:
            parts.append(audio[int(cur * SR) : int((end + keep / 2) * SR)])
            cur = b["start"] - keep / 2
    return np.concatenate(parts)


def atempo(audio: np.ndarray, factor: float) -> np.ndarray:
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={factor}", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"],
        input=audio.astype(np.float32).tobytes(),
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(out, np.float32).copy()


def main() -> None:
    ap = argparse.ArgumentParser(description="Transcribe voiceover audio to 48kHz WAV + word timestamps.")
    ap.add_argument("clips", nargs="+", help="Audio clip(s) in order")
    ap.add_argument("--out", default=None, help="Output directory (defaults to clip folder)")
    ap.add_argument("--speed", default="1.0", help="Tempo factor or 'auto' (default: 1.0)")
    ap.add_argument("--gap", type=float, default=0.25, help="Silence gap between multiple clips (s)")
    ap.add_argument("--prompt", default=None, help="Vocabulary hint (names, slang)")
    args = ap.parse_args()

    out_dir = args.out or os.path.dirname(os.path.abspath(args.clips[0]))
    os.makedirs(out_dir, exist_ok=True)

    parts = []
    for c in args.clips:
        parts.append(load_audio(c))
        parts.append(np.zeros(int(args.gap * SR), np.float32))
    audio = np.concatenate(parts[:-1])

    w = words_of(audio, args.prompt)
    spoken = (w[-1]["end"] - w[0]["start"]) if w else 1.0
    wps = len(w) / max(0.1, spoken)
    pauses = sum(max(0.0, b["start"] - x["end"] - 0.25) for x, b in zip(w, w[1:]))
    print(f"measured: {len(w)} words in {spoken:.2f}s = {wps:.2f} words/s, {pauses:.2f}s long pauses")

    speed = 1.0
    if args.speed == "auto":
        if wps < 3.9 or pauses > 0.08 * spoken:
            audio = trim_pauses(audio, w)
            speed = 1.2
    else:
        speed = float(args.speed)
        if speed != 1.0:
            audio = trim_pauses(audio, w)
    if speed != 1.0:
        audio = atempo(audio, speed)

    audio = np.concatenate([np.zeros(int(0.12 * SR), np.float32), audio, np.zeros(int(0.30 * SR), np.float32)])
    peak = float(np.abs(audio).max()) or 1.0
    audio = audio / peak * 0.89

    wav_path = os.path.join(out_dir, "voiceover_synced.wav")
    sf.write(wav_path, np.stack([audio, audio], 1), SR)
    final = words_of(audio, args.prompt)
    dur = round(len(audio) / SR, 3)
    ts_path = os.path.join(out_dir, "transcript_timestamps.json")
    with open(ts_path, "w", encoding="utf-8") as f:
        json.dump({"duration": dur, "speed": speed, "words": final}, f, indent=1, ensure_ascii=False)

    fw = (final[-1]["end"] - final[0]["start"]) if final else 1.0
    print(f"tempo: {speed}x -> {len(final) / max(0.1, fw):.2f} words/s, duration {dur}s")
    print(f"-> {wav_path}")
    print(f"-> {ts_path}")


if __name__ == "__main__":
    main()
