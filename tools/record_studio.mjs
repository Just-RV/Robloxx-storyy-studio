#!/usr/bin/env node
// record_studio.mjs - screen-records the primary monitor (where Roblox Studio is maximised) at 60 fps with ffmpeg.
//   node tools/record_studio.mjs <out.mp4> [--stop-file STOP_RECORDING] [--max 180] [--fps 60] [--encoder auto|nvenc|x264]
// Stops cleanly (ffmpeg "q") when the stop file appears, on Ctrl+C, or after --max seconds.
// The capture is the whole screen: build_final_video.mjs finds the Studio viewport by the magenta marker frame
// that CameraClient shows before the film starts, so window position and size do not matter.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, unlinkSync } from "node:fs";
import { platform } from "node:os";

const args = process.argv.slice(2);
const out = args.find((a) => !a.startsWith("--") && !isValue(a)) || "raw_studio_capture.mp4";
function isValue(a) { const i = args.indexOf(a); return i > 0 && args[i - 1].startsWith("--"); }
function opt(name, dflt) { const i = args.indexOf("--" + name); return i >= 0 ? args[i + 1] : dflt; }
const stopFile = opt("stop-file", "STOP_RECORDING");
const maxSec = Number(opt("max", "300"));
const fps = Number(opt("fps", "60"));
let encoder = opt("encoder", "auto");

if (encoder === "auto") {
  const enc = spawnSync("ffmpeg", ["-hide_banner", "-encoders"], { encoding: "utf8" }).stdout || "";
  encoder = enc.includes("h264_nvenc") ? "nvenc" : "x264";
}
const venc = encoder === "nvenc"
  ? ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "18", "-b:v", "0"]
  : ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "16"];

let input;
if (platform() === "win32") input = ["-f", "gdigrab", "-framerate", String(fps), "-draw_mouse", "0", "-i", "desktop"];
else if (platform() === "darwin") input = ["-f", "avfoundation", "-framerate", String(fps), "-capture_cursor", "0", "-i", "1:none"];
else input = ["-f", "x11grab", "-framerate", String(fps), "-draw_mouse", "0", "-i", process.env.DISPLAY || ":0.0"];

if (existsSync(stopFile)) unlinkSync(stopFile);
const ff = spawn("ffmpeg", ["-hide_banner", "-loglevel", "warning", "-y", "-thread_queue_size", "512", ...input,
  ...venc, "-pix_fmt", "yuv420p", "-r", String(fps), out], { stdio: ["pipe", "inherit", "inherit"] });
console.log(`recording the screen -> ${out} (${encoder}, ${fps} fps). Stop: create ${stopFile} or Ctrl+C`);

const t0 = Date.now();
let stopping = false;
function stop(why) {
  if (stopping) return;
  stopping = true;
  console.log(`stopping (${why}) after ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  try { ff.stdin.write("q"); } catch {}
  setTimeout(() => { try { ff.kill("SIGINT"); } catch {} }, 8000);
}
const timer = setInterval(() => {
  if (existsSync(stopFile)) { try { unlinkSync(stopFile); } catch {} stop("stop file"); }
  else if ((Date.now() - t0) / 1000 > maxSec) stop("max time");
}, 200);
process.on("SIGINT", () => stop("Ctrl+C"));
ff.on("exit", (code) => { clearInterval(timer); console.log(`saved ${out} (ffmpeg exit ${code})`); process.exit(code === 0 || code === 255 ? 0 : code); });
