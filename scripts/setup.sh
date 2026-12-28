#!/usr/bin/env bash
# One-time setup: checks Node, ffmpeg and whisper.cpp, then makes a private Python environment in .venv and downloads the speech model and the render browser. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/.."
bad=0
need() { command -v "$1" >/dev/null 2>&1 || { echo "MISSING $1  ->  $2"; bad=1; }; }
need node "install Node 22.19 or newer: https://nodejs.org (Mac: brew install node)"
need npx "comes with Node"
need ffmpeg "Mac: brew install ffmpeg   Ubuntu/WSL: sudo apt install ffmpeg"
need ffprobe "comes with ffmpeg"
need whisper-cli "Mac: brew install whisper-cpp   Linux/WSL: build it from https://github.com/ggml-org/whisper.cpp and put whisper-cli on your PATH"
need python3 "install Python 3.10 or newer: https://python.org"
[ $bad = 0 ] || { echo "Install the above, then run this again."; exit 1; }
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if (a<22||(a===22&&b<19)) { console.error("Node "+process.version+" is too old: HyperFrames needs 22.19 or newer"); process.exit(1) }'
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else "Python 3.10 or newer is needed, this is " + sys.version.split()[0])'
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
.venv/bin/python -c 'import numpy, PIL, scipy'
.venv/bin/python scripts/transcribe.py --model
echo "Browser for rendering (downloaded once by HyperFrames):"
npx --yes hyperframes@0.10.80 browser ensure
echo "READY. Test it: .venv/bin/python scripts/selftest.py"
