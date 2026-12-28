#!/usr/bin/env python3
"""still_check.py <project-dir> <render.mp4>
Fails if anything on screen moves outside an animation listed in events.json, or if a listed animation shows nothing."""
import json, subprocess, sys
import numpy as np
p, v = sys.argv[1:3]; ev = json.load(open(p + "/events.json")); w, h = 480, 270
num, den = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip().strip(",").split("/")
fps = int(num) / int(den)
pr = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-an", "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
prev = None; d = [0.0]
while len(b := pr.stdout.read(w * h)) == w * h:
    f = np.frombuffer(b, np.uint8).reshape(h, w).astype(np.int16)
    if prev is not None:
        x = np.abs(f - prev); d.append(float(np.mean(x > 6)) * 100)       # % of the picture that visibly changed
    prev = f
d = np.array(d); t = np.arange(len(d)) / fps; busy = np.zeros(len(d), bool)
for a, b in ev["events"]: busy |= (t >= a - 1.5 / fps) & (t <= b + 2.5 / fps)
for a, b in ev["cards"]:
    for c in (a, b): busy |= np.abs(t - c) <= 1.6 / fps
# An encoder keyframe redraws faint edge noise for a frame or two without anything moving; real drift shows on many frames.
keys = [float(x.strip(",")) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey", "-show_entries", "frame=pts_time", "-of", "csv=p=0", v], capture_output=True, text=True).stdout.split()]
refresh = np.zeros(len(d), bool)
for k in keys: refresh |= (t >= k - 0.5 / fps) & (t <= k + 1.5 / fps)
bad = np.where(~busy & (d > np.where(refresh, 0.3, 0.02)))[0]; dead = [a for a, b in ev["events"] if d[(t >= a - 1 / fps) & (t <= b + 2 / fps)].max(initial=0) < 0.005]
print(f"{len(d)} frames, still {100 * (~busy).mean():.0f}% of the time; biggest change while still: {d[~busy].max():.3f}% of the picture")
if len(bad): print("MOVES WHILE IT SHOULD BE STILL at", ", ".join(f"{t[i]:.2f}s ({d[i]:.2f}%)" for i in bad[:20]))
if dead: print("ANIMATION NOT VISIBLE at", ", ".join(f"{a:.2f}s" for a in dead))
sys.exit(1 if len(bad) or dead else print("PASS") or 0)
