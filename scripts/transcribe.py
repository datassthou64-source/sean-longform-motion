#!/usr/bin/env python3
"""transcribe.py <video or audio> <words.json>     (transcribe.py --model only downloads the speech model)
One entry per spoken word, in the format build.py reads. Uses whisper.cpp (whisper-cli); everything runs on this computer."""
import json, shutil, subprocess, sys, tempfile, urllib.request
from pathlib import Path
NAME = "ggml-small.en.bin"; MODEL = Path.home() / ".cache/whisper-cpp" / NAME
if not shutil.which("whisper-cli"): sys.exit("STOPPED: whisper-cli is missing. Mac: brew install whisper-cpp   Linux/WSL: build it from https://github.com/ggml-org/whisper.cpp")
if not MODEL.exists():
    MODEL.parent.mkdir(parents=True, exist_ok=True); print("Downloading the speech model (about 490 MB, once)", flush=True)
    part = MODEL.with_suffix(".part"); urllib.request.urlretrieve(f"https://huggingface.co/ggerganov/whisper.cpp/resolve/main/{NAME}", part); part.rename(MODEL)
if sys.argv[1:] == ["--model"]: print("speech model:", MODEL); sys.exit()
src, out = Path(sys.argv[1]), Path(sys.argv[2])
with tempfile.TemporaryDirectory() as d:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ar", "16000", "-ac", "1", f"{d}/a.wav"], check=True)
    r = subprocess.run(["whisper-cli", "-m", str(MODEL), "-f", f"{d}/a.wav", "-oj", "-ml", "1", "-sow", "-of", f"{d}/w"], capture_output=True, text=True, errors="replace")
    if r.returncode: sys.exit("STOPPED: whisper-cli failed\n" + r.stderr[-1500:])
    W = [dict(text=x["text"], offsets=x["offsets"]) for x in json.loads(Path(f"{d}/w.json").read_text(errors="replace"))["transcription"]]
out.write_text(json.dumps({"transcription": W}, indent=1, ensure_ascii=False)); print(f"{len([w for w in W if w['text'].strip()])} words -> {out}")
print("".join(w["text"] for w in W).strip())
