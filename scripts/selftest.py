#!/usr/bin/env python3
"""selftest.py [--render]
Builds the three demos, the extra term/callouts cards and every recipe, and runs HyperFrames' own check on the demos.
--render also renders each demo and proves that nothing moves when it should be still.
Independent parts run side by side, sized to this computer."""
import json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; T = R / "templates"; O = R / ".selftest"; HF = ["npx", "--yes", "hyperframes@0.10.80"]; bad = []
shutil.rmtree(O, ignore_errors=True); O.mkdir(); CPU = os.cpu_count() or 2; AT_ONCE = 3 if CPU >= 8 else 1

def run(name, cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True); ok = r.returncode == 0 and "WARNING card" not in r.stdout
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "\n" + (r.stdout + r.stderr)[-3000:]), flush=True)
    if not ok: bad.append(name)
    return ok

def build(name, cards, out): return run(name, [sys.executable, R / "scripts/build.py", cards, out])

def recipe(f):      # each recipe, alone, inside the demo it came from
    r = json.loads(f.read_text()); climb = "climb" in r; geo = r.get("type") in ("geo", "marks"); d = T / ("demo-climb" if climb else "demo-geometry" if geo else "demo")
    spec = {**json.loads((d / "cards.json").read_text()), **({k: r[k] for k in ("climb", "cards")} if climb else {"cards": [r]})}
    tmp = d / f".selftest-{f.name}"; tmp.write_text(json.dumps(spec))
    try: build(f"recipe {f.stem}", tmp, O / f"recipe-{f.stem}")
    finally: tmp.unlink()

def demo(d):
    if not build(f"build {d}", T / d / "cards.json", O / d): return
    run(f"check {d}", HF + ["check"], O / d)
    if "--render" not in sys.argv: return
    mp4 = O / d / "renders" / f"{d}.mp4"
    if run(f"render {d}", HF + ["render", "-q", "delivery", "--fps", "24000/1001", "--workers", max(1, min(4, CPU // (2 * AT_ONCE))), "-o", mp4], O / d):
        run(f"stillness {d}", [sys.executable, R / "scripts/still_check.py", O / d, mp4])
        if run(f"premiere cuts {d}", ["node", R / "scripts/markers-csv-to-fcpxml.mjs", O / d]): run(f"verify cuts {d}", ["node", R / "scripts/verify-cuts.mjs", O / d])

with ThreadPoolExecutor(max(2, min(8, CPU // 2))) as p:
    list(p.map(recipe, sorted((T / "recipes").glob("*.json")))); build("build term and callouts", T / "demo/cards-term-callouts.json", O / "extra")
subprocess.run(HF + ["--version"], capture_output=True)      # download HyperFrames once, before several copies need it
with ThreadPoolExecutor(AT_ONCE) as p: list(p.map(demo, ["demo", "demo-geometry", "demo-climb"]))
print("\nFAILED: " + ", ".join(bad) if bad else "\nALL PASS"); sys.exit(1 if bad else 0)
