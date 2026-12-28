#!/usr/bin/env python3
"""build.py cards.json <out-project-dir>   ->  HyperFrames project for Sean's long-form graphics.

Paths inside cards.json (audio, words, img) are relative to cards.json.
Every time field takes seconds OR a phrase Sean says; a phrase is looked up in the whisper word file
and the build stops if he does not say it. Nothing animates except on one of those times.
"""
import base64, json, re, shutil, subprocess, sys, html
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
W, H, SAFE = 1920, 1080, 870          # graphics stay above SAFE: Sean's captions sit below it
RISE, STAG = 0.42, 0.06               # Sean's fixed word animation
SOIL, BONE, GOLD = "#413E35", "#E7E5DD", "#C8A050"
HOLD = 2.0
VERSION = "0.10.80"

src = Path(sys.argv[1]).resolve(); out = Path(sys.argv[2]).resolve()
spec = json.loads(src.read_text()); base = src.parent
esc = lambda s: html.escape(str(s), quote=True)
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

def die(m): sys.exit("BUILD STOPPED: " + m)

# ---------- spoken words ----------
words = []
if spec.get("words"):
    for x in json.loads((base / spec["words"]).read_text())["transcription"]:
        n = norm(x["text"])
        if n: words.append((n, x["offsets"]["from"] / 1000, x["offsets"]["to"] / 1000))

def find(phrase, after):
    p = [norm(w) for w in phrase.split() if norm(w)]
    for i in range(len(words) - len(p) + 1):
        if words[i][1] >= after - 0.05 and [w[0] for w in words[i:i + len(p)]] == p:
            return words[i][1], words[i + len(p) - 1][2]
    die(f'"{phrase}" is not spoken after {after:.2f}s. Copy the words exactly as whisper wrote them, or give seconds.')

def at(v, after):
    if isinstance(v, str) and re.fullmatch(r"\+\d+(\.\d+)?", v): return cur["start"] + float(v)      # "+1.2" = seconds after the card starts
    return float(v) if isinstance(v, (int, float)) else find(v, after)[0]

# ---------- collectors ----------
anims, events, credits = [], [], []
cur = {}
def anim(kind, sel, t, dur, n=1, stag=0.0, **k):
    if kind in ("show", "hide"): t, dur = round(t * 24000 / 1001) * 1001 / 24000 - 0.002, 0.001      # swaps land exactly on a frame, never half-way
    end = t + dur + stag * max(0, n - 1)
    if end > cur["end"] - 0.15:
        die(f'{cur["id"]} ({cur["type"]}): an animation at {t:.2f}s is still running at the cut ({cur["end"]:.2f}s). End the card later.')
    anims.append(dict(kind=kind, sel=sel, t=round(t, 3), d=dur, s=stag, **k)); events.append([round(t, 3), round(end, 3)])

seq = 0
def uid():
    global seq; seq += 1; return f"e{seq}"

def wordspans(text): return " ".join(f'<span class="w">{esc(w)}</span>' for w in str(text).split())

def text(txt, t, cls, style=""):
    i = uid(); n = len(str(txt).split())
    anim("words", f"#{i} .w", t, RISE, n, STAG)
    return f'<div id="{i}" class="{cls}" style="{style}">{wordspans(txt)}</div>'

def picture(img, box, t=None, radius=14, ink=False, pos="50% 50%", cap=None, cls=""):
    """t=None: on screen from the cut."""
    x, y, w, h = box; f = base / img
    if not f.exists(): die(f"image not found: {f}")
    shutil.copy(f, out / "assets/img" / f.name); u = f"assets/img/{f.name}"; i = uid()
    if t is not None: anim("rise", f"#{i}", t, 0.5, y=28)
    st = f"left:{x}px;top:{y}px;width:{w}px;height:{h}px;"
    if ink: inner = f'<div class="ink" style="-webkit-mask-image:url({u});mask-image:url({u});"></div>'
    else: inner = f'<img src="{u}" alt="" style="border-radius:{radius}px;object-position:{pos};">'
    c = f'<div class="cap" style="top:{h + 18}px;">{esc(cap)}</div>' if cap else ""
    return f'<div id="{i}" class="pic {cls}" style="{st}">{inner}{c}</div>'

# ---------- card types ----------
def c_term(c, s):
    """A word and what it means, one line per spoken phrase."""
    o = ['<div class="mid">', text(c["title"], at(c.get("at", s), s), "hl", f'font-size:{c.get("size", 128)}px;')]
    a = s
    for k, l in enumerate(c.get("lines", [])):
        t = a = at(l["at"], a)
        if k == 0:
            r = uid(); anim("drawx", f"#{r}", t, 0.45); o.append(f'<div id="{r}" class="rule"></div>')
        o.append(text(l["text"], t, "sub"))
    return "".join(o) + "</div>"

def c_list(c, s):
    """Title, then numbered points, each on its spoken words."""
    o = ['<div class="listbox">', text(c["title"], at(c.get("at", s), s), "hl", f'font-size:{c.get("size", 84)}px;text-align:left;margin-bottom:54px;')]
    a = s
    if len(c["items"]) > 5: die("a list holds 5 points at most; split it into two cards")
    for k, l in enumerate(c["items"], 1):
        t = a = at(l["at"], a); n = uid(); anim("fade", f"#{n}", t, 0.3)
        o.append(f'<div class="li"><div id="{n}" class="num">{k}</div>{text(l["text"], t, "itm")}</div>')
    return "".join(o) + "</div>"

def c_facts(c, s):
    """Picture on the left, name and facts on the right. If the picture arrives after the first text,
    the text starts centred and makes room for it once."""
    ti = c.get("image_at"); t = None if ti is None else at(ti, s)
    w, h = c.get("box", [560, 700]); box = (230, (SAFE + 60 - h) // 2, w, h)
    move = c.get("move", True) and ti is None; m = uid()
    if move:
        t0 = at(c.get("at", s), s); anim("land", f"#{m} .pic", s, 0.45); anim("slide", f"#{m}", max(s + 0.3, t0 - 0.48), 0.65, x=960 - (230 + w / 2))
    look = c.get("look", "photo")          # photo; book = square corners and a shadow; cutout = transparent PNG with a shadow
    if look not in ("photo", "book", "cutout"): die("look must be photo, book or cutout")
    o = [picture(c["img"], box, t, radius=dict(photo=14, book=4, cutout=0)[look], cap=c.get("caption"), pos=c.get("pos", "50% 50%"), ink=c.get("ink", False), cls="" if look == "photo" else look)]
    i = uid(); a = s
    rows = [text(c["title"], at(c.get("at", s), s), "hl", f'font-size:{c.get("size", 88)}px;text-align:left;margin-bottom:30px;')]
    for l in c.get("lines", []):
        a = at(l["at"], a); rows.append(text(l["text"], a, "fact" + (" strong" if l.get("strong") else "")))
    if t is not None: anim("make-room", f"#{i}", max(s, t - 0.1), 0.6)
    x = 230 + w + 100
    o.append(f'<div class="factcol" style="left:{x}px;width:{W - x - 130}px;"><div id="{i}" class="factin">{"".join(rows)}</div></div>')
    if move: o = o[1:] + [f'<div id="{m}" class="mover">{o[0]}</div>']      # the object passes over the words, so it uncovers them
    return "".join(o)

def c_callouts(c, s):
    """Lines from exact spots on a picture to labels. fit "full" = picture fills the frame;
    "panel" = picture on the left, labels in a column on the right."""
    full = False; o = []; a = s
    if c.get("fit", "panel") == "full": die("full-screen pictures are not allowed: keep the picture on the soil ground, fit \"panel\"")
    from PIL import Image
    iw, ih = Image.open(base / c["img"]).size
    if full:
        k = max(W / iw, H / ih); px, py = [float(v) / 100 for v in c.get("pos", "50 50").split()]
        ox, oy = (W - iw * k) * px, (H - ih * k) * py
        o.append(picture(c["img"], (0, 0, W, H), None, 0, pos=f"{px * 100}% {py * 100}%")); o.append('<div class="scrim"></div>')
    else:
        bw, bh = c.get("box", [900, 700]); k = min(bw / iw, bh / ih); w, h = iw * k, ih * k
        ox, oy = 130, (SAFE + 50 - h) / 2
        o.append(picture(c["img"], (round(ox), round(oy), round(w), round(h)), None, 6, ink=c.get("ink", False)))
        lx = ox + w + 130
    if c.get("title"):
        o.append(text(c["title"], at(c.get("at", s), s), "hl", f'position:absolute;left:{lx if not full else 120:.0f}px;top:{oy if not full else 90:.0f}px;width:{W - lx - 90 if not full else 900:.0f}px;font-size:{c.get("size", 60)}px;text-align:left;'))
    for p in c["points"]:
        t = a = at(p["at"], a)
        x, y = ox + p["point"][0] * iw * k, oy + p["point"][1] * ih * k
        if full: X, Y = p["label"][0] * W, p["label"][1] * H
        else: X, Y = lx, p["label_y"] * H
        if not (0 < x < W and 0 < y < H): die(f'point for "{p["text"]}" is outside the frame')
        if Y > SAFE: die(f'label "{p["text"]}" sits in the caption zone')
        d, l, b = uid(), uid(), uid(); L = ((X - x) ** 2 + (Y - y) ** 2) ** .5
        anim("pop", f"#{d}", t, 0.25); anim("draw", f"#{l}", t + 0.1, 0.4, len=round(L, 1)); anim("fade", f"#{b}", t + 0.35, 0.35)
        left = full and X < x
        o.append(f'<svg class="lines" viewBox="0 0 {W} {H}"><line id="{l}" x1="{x:.1f}" y1="{y:.1f}" x2="{X:.1f}" y2="{Y:.1f}" stroke="{GOLD}" stroke-width="3" stroke-dasharray="{L:.1f} {L + 20:.1f}"/><circle id="{d}" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{GOLD}"/></svg>')
        side = f"right:{W - X:.0f}px;" if left else f"left:{X:.0f}px;"
        o.append(f'<div class="lab {"plate" if full else ""} {"flip" if left else ""}" style="{side}top:{Y:.0f}px;"><div id="{b}"><div class="lt">{esc(p["text"])}</div>' + (f'<div class="ls">{esc(p["sub"])}</div>' if p.get("sub") else "") + "</div></div>")
    return "".join(o)

def c_compare(c, s):
    """2 to 5 pictures side by side, each on its spoken name."""
    n = len(c["items"]); 
    if not 2 <= n <= 5: die("compare takes 2 to 5 pictures")
    gap = 36; w = min(c.get("w", 480), (W - 260 - gap * (n - 1)) // n); h = min(int(w * 1.25), 600)
    x0 = (W - (w * n + gap * (n - 1))) // 2; top = 230 if c.get("title") else (SAFE - h - 50) // 2; a = s; o = []
    if c.get("title"): o.append(text(c["title"], at(c.get("at", s), s), "hl", f'position:absolute;left:100px;right:100px;top:96px;font-size:{c.get("size", 64)}px;'))
    for k, i in enumerate(c["items"]):
        t = None if i.get("at") is None else at(i["at"], a); a = t or a
        o.append(picture(i["img"], (x0 + k * (w + gap), top, w, h), t, cap=i["text"], pos=i.get("pos", "50% 50%"), ink=i.get("ink", False)))
    return "".join(o)

def c_quote(c, s):
    """Quoted words, phrase by phrase, then who or what is being quoted."""
    a = s; sp = []
    for p in c["parts"]:
        a = at(p["at"], a); i = uid(); anim("words", f"#{i} .w", a, RISE, len(p["text"].split()), STAG); sp.append(f'<span id="{i}">{wordspans(p["text"])}</span>')
    o = f'<div class="mid"><div class="hl q" style="font-size:{c.get("size", 92)}px;">{" ".join(sp)}</div>'
    if c.get("source"): o += text(c["source"], at(c.get("source_at", s), s), "src")
    return o + "</div>"

def c_growth(c, s):
    """How many, over time: each stage lands on its spoken words. unit "book" or "dot"."""
    o = []; a = s; n = len(c["stages"]); base_y = 660; i = uid()
    if c.get("title"): o.append(text(c["title"], at(c.get("at", s), s), "hl", f'position:absolute;left:100px;right:100px;top:110px;font-size:{c.get("size", 72)}px;'))
    anim("drawx", f"#{i}", s, 0.6); o.append(f'<div id="{i}" class="axis" style="top:{base_y}px;"></div>')
    unit = c.get("unit", "book"); pw, ph = c.get("cover", [160, 256])      # stages with "imgs" show the real things instead of drawn bars
    step = lambda g: round(pw * 0.83) if g["n"] <= 3 else c.get("overlap", 40)
    wt = [max(pw + step(g) * (g["n"] - 1), 330) if g.get("imgs") else max(g["n"] * 39 if unit == "book" else 340, 330) for g in c["stages"]]
    gap = (W - 2 * 170 - sum(wt)) / (n + 1)
    if gap < 20: die("too many units to fit; use unit \"dot\" or fewer stages")
    x = 170 + gap
    for g, wg in zip(c["stages"], wt):
        cw = wg; cx = x + cw / 2; x += cw + gap; t = a = at(g["at"], a); gid = uid(); col = "gold" if g.get("accent") else ""
        if g.get("imgs"):
            if len(g["imgs"]) != g["n"]: die(f'"{g["text"]}" needs {g["n"]} pictures, got {len(g["imgs"])}')
            tot = pw + step(g) * (g["n"] - 1); st = 0.05; b = ""
            for k, f in enumerate(g["imgs"]):
                if not (base / f).exists(): die(f"image not found: {base / f}")
                shutil.copy(base / f, out / "assets/img" / Path(f).name)
                b += f'<i class="cover" style="left:{cx - tot / 2 + k * step(g):.0f}px;top:{base_y - ph - 2}px;width:{pw}px;height:{ph}px;background-image:url(assets/img/{Path(f).name});"></i>'
        elif unit == "book":
            bw, gp = 30, 9; tot = g["n"] * (bw + gp) - gp
            if tot > cw: die(f'{g["n"]} books do not fit; use unit "dot"')
            b = "".join(f'<i class="bar {col}" style="left:{cx - tot / 2 + k * (bw + gp):.0f}px;top:{base_y - 230}px;"></i>' for k in range(g["n"])); st = 0.05
        else:
            import random; r = random.Random(g["n"]); R = min(cw * .4, 170)
            b = "".join(f'<i class="dot {col}" style="left:{cx + r.uniform(-R, R):.0f}px;top:{base_y - 20 - r.uniform(0, 1) * min(330, 40 + g["n"] * 1.2):.0f}px;"></i>' for _ in range(g["n"])); st = min(0.05, 0.9 / g["n"])
        anim("up", f"#{gid} i", t, 0.35, g["n"], st)
        o.append(f'<div id="{gid}">{b}</div>' + text(g["text"], t, "gl", f"left:{cx - cw / 2:.0f}px;width:{cw:.0f}px;top:{base_y + 30}px;"))
        if g.get("sub"): o.append(text(g["sub"], at(g.get("sub_at", t), t), "gs", f"left:{cx - cw / 2:.0f}px;width:{cw:.0f}px;top:{base_y + 92}px;"))
    return "".join(o)

def data_url(f):
    if not (base / f).exists(): die(f"image not found: {base / f}")
    return "data:image/png;base64," + base64.b64encode((base / f).read_bytes()).decode()

def layer(l, s):
    """One cut-out piece of a drawing (made with ink.py). box = [centre x, bottom y, height].
    draw: its lines draw themselves. poses: each replaces the last. move: it travels, easing in and out."""
    from PIL import Image
    fs = [p["img"] for p in l["poses"]] if l.get("poses") else [l["img"]]
    cx, by, h = l["box"]; iw, ih = Image.open(base / fs[0]).size; w = h * iw / ih; i = uid(); a = s; o = []
    st = f"left:{cx - w / 2:.1f}px;top:{by - h:.1f}px;width:{w:.1f}px;height:{h}px;"
    if l.get("draw"):
        d = l["draw"]; f = fs[0]; anim("ink", f"#{i}c", at(d["at"], s), d.get("dur", 1.3), src=data_url(f), order=data_url(f.replace(".png", ".t.png")), w=round(w), h=round(h))
        o.append(f'<canvas id="{i}c" width="{round(w)}" height="{round(h)}"></canvas>')
    else:
        for k, f in enumerate(fs):
            shutil.copy(base / f, out / "assets/img" / Path(f).name); n = uid(); t = a = at(l["poses"][k].get("at", s), a) if l.get("poses") else s
            if t > s + 0.02: anim("show", f"#{n}", t, 0.01)
            if k + 1 < len(fs): anim("hide", f"#{n}", at(l["poses"][k + 1]["at"], a), 0.01)
            o.append(f'<img id="{n}" src="assets/img/{Path(f).name}" alt="">')
    if l.get("at") is not None: anim("show", f"#{i}", at(l["at"], s), 0.01)
    if l.get("until") is not None: anim("hide", f"#{i}", at(l["until"], s), 0.01)
    if l.get("dim"): anim("dim", f"#{i}", at(l["dim"]["at"], s), 0.6, to=l["dim"].get("to", 0.4))      # scenery steps back when someone enters
    if l.get("opacity"): st += f'opacity:{l["opacity"]};'
    if l.get("move"): m = l["move"]; anim("slide", f"#{i}", at(m["at"], s), m["dur"], x=m["from"], ease=m.get("ease", "sine.inOut"))
    return f'<div id="{i}" class="layer" style="{st}">{"".join(o)}</div>'

def c_scene(c, s):
    """A pen drawing of what he is saying, in pieces that draw themselves and move. With a title, the drawing
    starts in the centre and eases left as the words arrive."""
    g = uid(); o = f'<div id="{g}" class="mover">{"".join(layer(l, s) for l in c["layers"])}</div>'
    if not c.get("title"): return o
    t = at(c.get("at", s), s); anim("slide", f"#{g}", max(s, t - 0.48), 0.65, x=960 - c["centre"]); a = s
    r = [text(c["title"], t, "hl", f'font-size:{c.get("size", 84)}px;text-align:left;margin-bottom:30px;')]
    for l in c.get("lines", []): a = at(l["at"], a); r.append(text(l["text"], a, "fact"))
    return f'<div class="factcol" style="left:1200px;width:640px;"><div class="factin">{"".join(r)}</div></div>' + o

def c_place(c, s):
    """A wide map zooms slowly into the country, marks the place, then eases left while a drawing of what is there
    appears on the right, with pointers. grain: stalks grow out of the drawing's upper edge."""
    from PIL import Image
    import numpy as np
    m = c["map"]; M = json.loads((base / m["data"]).read_text()); x0, y0, x1, y1 = M["box"]; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; ch = y1 - y0
    px, py = m["point"][0] * M["cos"], -m["point"][1]; sv, d = uid(), uid(); v = c["visual"]; tv = at(v["at"], s)
    k = ch / 620      # map units per pixel when the country stands 620 px high
    wide = [mx, my + 3, m.get("wide", 100) / W]; near = [mx, my - 20 * k, k]; k2 = ch / 440; side = [mx + (960 - 330) * k2, my + 10 * k2, k2]
    anim("zoom", f"#{sv}", s + 0.1, m.get("dur", 2.3), a=wide, b=near, dot=f"#{d}", p=[px, py]); anim("zoom", f"#{sv}", tv - 0.45, 0.8, a=near, b=side, dot=f"#{d}", p=[px, py], ease="power2.inOut")
    anim("dim", f"#{sv} .rest", tv - 0.45, 0.6, to=0); anim("up", f"#{d}>div", at(m["at"], s), 0.4)
    o = [f'<svg id="{sv}" class="lines map" viewBox="0 0 10 10"><g class="rest"><path d="{M["rest"]}"/></g><path class="land" d="{M["country"]}"/><path class="river" d="{M["rivers"]}"/></svg>',
         f'<div id="{d}" class="spot"><div><i></i><span class="lt">{esc(m["text"])}</span></div></div>',
         text(c["title"], at(c.get("at", s), s), "hl", f'position:absolute;left:130px;top:96px;width:1200px;font-size:{c.get("size", 64)}px;text-align:left;')]
    iw, ih = Image.open(base / v["img"]).size; vx, vy, vw = v.get("box", [650, 290, 780]); vh = vw * ih / iw; lx = vx + vw + 40; a = tv
    o.append(layer(dict(img=v["img"], box=[vx + vw / 2, vy + vh, round(vh)], draw=dict(at=tv, dur=v.get("dur", 1.2))), s))
    if v.get("grain"):      # stalks: x range (fraction of the drawing), count, and the height they all reach
        g = v["grain"]; al = np.asarray(Image.open(base / v["img"]).convert("RGBA"))[..., 3] > 120; b = []; gi = uid()
        for f in np.linspace(*g["x"], g["count"]):
            col = np.nonzero(al[int(g["below"] * ih):, int(f * iw)])[0]; X, y = vx + f * vw, vy + (g["below"] * ih + col[0]) / ih * vh; top = vy + g["top"] * vh
            b.append(f'<g class="stalk"><path d="M{X:.1f} {y:.1f}V{top + 26:.1f}"/><path class="ear" d="M{X:.1f} {top + 30:.1f}q-9 -15 0 -34q9 19 0 34z"/></g>')
        anim("grow", f"#{gi} .stalk", at(g["at"], tv), 0.6, g["count"], g.get("stagger", 0.05)); o.append(f'<svg id="{gi}" class="lines" viewBox="0 0 {W} {H}">{"".join(b)}</svg>')
    for p in c.get("points", []):
        t = a = at(p["at"], a); x, y, Y = vx + p["point"][0] * vw, vy + p["point"][1] * vh, p["label_y"] * H
        if Y > SAFE: die(f'label "{p["text"]}" sits in the caption zone')
        n, l, b = uid(), uid(), uid(); L = ((lx - x) ** 2 + (Y - y) ** 2) ** .5
        anim("pop", f"#{n}", t, 0.25); anim("draw", f"#{l}", t + 0.1, 0.4, len=round(L, 1)); anim("fade", f"#{b}", t + 0.35, 0.35)
        o.append(f'<svg class="lines" viewBox="0 0 {W} {H}"><line id="{l}" x1="{x:.1f}" y1="{y:.1f}" x2="{lx:.1f}" y2="{Y:.1f}" stroke="{GOLD}" stroke-width="3" stroke-dasharray="{L:.1f} {L + 20:.1f}"/><circle id="{n}" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{GOLD}"/></svg><div class="lab" style="left:{lx:.0f}px;top:{Y:.0f}px;"><div id="{b}"><div class="lt">{esc(p["text"])}</div>' + (f'<div class="ls">{esc(p["sub"])}</div>' if p.get("sub") else "") + '</div></div>')
    return "".join(o)

GEO0 = dict(el=26, az=-25, k=112, cx=960, cy=560, tx=0, ty=0, tz=0, hx=4, hy=3, sheet=0, grid=1, sheet2=0, h2=0, lit=0, world=0,
            sq=0, qx=-2.3, qy=-.4, qz=0, qs=1.5, eye=0, sph=0, sphO=1, sx=1.7, sy=.1, sz=-1.6, sr=1.25, sight=0, look=0, lift=0, cone=0,
            cube=0, cs=1.6, cz=1.4, rays=0, psq=0, pray=0, pline=0, pray2=0, ppt=0, panel=0, line=0, beam=0, bx=960, b0=60, b1=600, bh=120, bf=456, px=1255, py=400)      # what each value does: references/geometry.md

def c_geo(c, s):
    """Real geometry in the pen look. set: starting values; moves: [value, to, when, seconds, ease]; texts sit on the soil."""
    v = {**GEO0, **c.get("set", {})}; i = uid(); now = dict(v); o = [f'<svg id="{i}" class="lines" viewBox="0 0 1920 1080" data-s="{esc(json.dumps(v))}"></svg>']
    for p, to, t, d, *e in c["moves"]:
        if p not in now: die(f"unknown value {p}")
        anim("param", f"#{i}", at(t, s), d, p=p, frm=now[p], to=to, ease=(e or ["power2.inOut"])[0]); now[p] = to
    for l in c.get("layers", []): o.append(layer(l, s))
    return "".join(o) + texts(c, s)

def texts(c, s):
    o = []
    for t in c.get("texts", []):
        w = uid(); x, y, wd = t["box"]
        if y > SAFE: die(f'"{t["text"]}" sits in the caption zone')
        b = text(t["text"], at(t["at"], s), t.get("cls", "hl"), f'font-size:{t.get("size", 84)}px;text-align:{t.get("align", "left")};' + t.get("style", ""))
        if t.get("out") is not None: anim("dim", f"#{w}", at(t["out"], s), 0.3, to=0)
        o.append(f'<div id="{w}" style="position:absolute;left:{x}px;top:{y}px;width:{wd}px;">{b}</div>')
    return "".join(o)

def strokes(paths, t, dur, stag, col=BONE, w=6):
    """Pen strokes that draw themselves one after another."""
    i = uid(); anim("pens", f"#{i} path", t, dur, len(paths), stag)
    return f'<svg id="{i}" class="lines pens" viewBox="0 0 1920 1080">' + "".join(f'<path pathLength="1" d="{p}" style="stroke:{col};stroke-width:{w}"/>' for p in paths) + "</svg>"

def arrow(x, y, dx, dy):
    import math
    L = math.hypot(dx, dy); u, v = dx / L, dy / L; h = min(26, L * .22); X, Y = x + dx, y + dy
    return f"M{x} {y}L{X:.1f} {Y:.1f}M{X - h * (u * .8 - v * .6):.1f} {Y - h * (v * .8 + u * .6):.1f}L{X:.1f} {Y:.1f}L{X - h * (u * .8 + v * .6):.1f} {Y - h * (v * .8 - u * .6):.1f}"

def coil(x, y, r=30, turns=2.6):
    import math
    n = 60; return "M" + "L".join(f"{x + r * (1 - .8 * k / n) * math.cos(-math.pi / 2 + turns * 2 * math.pi * k / n):.1f} {y + r * (1 - .8 * k / n) * math.sin(-math.pi / 2 + turns * 2 * math.pi * k / n):.1f}" for k in range(n + 1))

def c_marks(c, s):
    """Counting: big numerals with the counted things under them. marks: arrows [x, y, dx, dy], coils [x, y, radius] or svg paths, one per thing."""
    o = []
    for m in c["marks"]:
        t = at(m["at"], s); ps = [arrow(*a) for a in m.get("arrows", [])] + [coil(*a) for a in m.get("coils", [])] + m.get("paths", [])
        o.append(strokes(ps, t, m.get("dur", .45), m.get("stagger", .2), GOLD if m.get("gold") else BONE, m.get("w", 6)))
    for l in c.get("layers", []): o.append(layer(l, s))
    return "".join(o) + texts(c, s)

CUES = "point pull line first forward backward widen flat tilt depth time past present future string bar fifth tree choice".split()
def climb_keys():
    """Every movement of the climb, from the words he says. value: [start, [time, seconds, to, ease], ...]"""
    q = spec["climb"]["cues"]; bad = set(q) - set(CUES)
    if bad: die(f"unknown climb cue {', '.join(bad)}; use {', '.join(CUES)}")
    have = [i for i, n in enumerate(CUES) if n in q]; T = {}; a = cur["start"]
    for i, n in enumerate(CUES):      # a cue before the first one given has already happened; one after the last never does
        if n in q: T[n] = a = at(q[n], a)
        elif i < have[0]: T[n] = -1000 + i * 10
        elif i > have[-1]: T[n] = 1e6 + i * 10
        else: die(f'climb cue "{n}" is missing between "{CUES[have[0]]}" and "{CUES[have[-1]]}"')
    k = lambda v0, *m: [v0] + [[round(T[c] + o, 3), d, to, e] for c, o, d, to, e in m]
    R = dict(manink=[0, [cur["start"], min(1.2, max(.4, T["point"] - .3 - cur["start"])), 1, "sine"]], man0=k(1, ("point", -.08, 1.0, 0, "io")), dot=k(0, ("point", .62, .35, 1, "out"), ("widen", .04, .5, 0, "out")),
      line=k(0, ("pull", 0, 1.05, 1, "io")), walkink=k(0, ("first", -.29, .95, 1, "sine"), ("widen", -.74, .6, 0, "sine")), walkx=k(0, ("forward", -.02, .62, 231, "lin"), ("backward", -.1, .55, 0, "lin")),
      cy=k(620, ("widen", 0, 1.0, 490, "io"), ("tilt", -.13, 1.35, 700, "io"), ("time", -.25, 1.0, 650, "io")), wide=k(0, ("widen", 0, 1.0, 2.15, "io"), ("tilt", -.13, 1.35, 2.3, "io"), ("time", -.25, 1.0, 1.0, "io")), flatink=k(0, ("flat", -.08, 1.1, 1, "sine")),
      el=k(90, ("tilt", -.13, 1.35, 24, "io")), az=k(0, ("tilt", -.13, 1.35, -28, "io")), k=k(150, ("tilt", -.13, 1.35, 104, "io"), ("time", -.25, 1.0, 84, "io")), hx=k(4, ("tilt", -.13, 1.35, 2.3, "io"), ("time", -.25, 1.0, 1.0, "io")),
      depth=k(0, ("depth", -.18, 1.1, 5.1, "io")), stand=k(0, ("depth", -.18, 1.1, 1, "io")),
      past1=k(0, ("past", 0, .7, 1, "io")), past2=k(0, ("past", .08, .8, 1, "io")), now=k(0, ("present", 0, .45, 1, "out")), fut1=k(0, ("future", 0, .7, 1, "io")), fut2=k(0, ("future", .08, .8, 1, "io")),
      string=k(0, ("string", -.08, 1.1, 1, "io")), boxes=k(1, ("string", -.08, .9, 0, "io")), play=k(0, ("bar", -.02, .85, 1, "io")),
      leave=k(0, ("fifth", -.68, .5, 1, "out")), turn=k(0, ("fifth", -.53, .9, 1, "io")), trunk=k(0, ("fifth", .42, .6, 1, "io")), tree=k(0, ("tree", 0, 1.8, 1, "sine")), path=k(0, ("choice", -.17, .85, 1, "io")),
      rail=k(0, ("line", -.3, .6, 1, "io"), ("flat", -.28, .6, 2, "io"), ("depth", -.27, .6, 3, "io"), ("time", -.25, .6, 4, "io"), ("fifth", -.28, .6, 5, "io")),
      lp=k(0, ("past", 0, .42, 1, "out")), ln=k(0, ("present", 0, .42, 1, "out")), lf=k(0, ("future", 0, .42, 1, "out")))
    for n, (c, w) in enumerate([("point",) * 2, ("line",) * 2, ("flat",) * 2, ("depth",) * 2, ("time",) * 2, ("fifth", "choice")]):
        o = -.03 if n == 1 else 0; R[f"r{n}"] = k(0, (c, o, .42, 1, "out")); R[f"w{n}"] = k(0, (w, o, .42, 1, "out"))
    return R

climb = {}
def c_climb(c, s):
    """The climb from 0D to 5D. Cut into as many cards as he has lines: the shot runs straight through every cut."""
    if not spec.get("climb"): die('a climb card needs "climb": {"cues": {...}} at the top level of cards.json')
    if not climb:
        climb.update(K=climb_keys(), WORDS=spec["climb"].get("names", ["Point", "Line", "Flat surface", "Depth", "Time", "Choice"]), walkhead={f"walk{i}": (.459, .489)[(i - 1) % 2] for i in range(1, 9)})
        if len(climb["WORDS"]) != 6: die("climb names: one word for each step, 0D to 5D")
        for f in ["man-1", "man-1.t", "walk-1.t"] + [f"walk-{i}" for i in range(1, 9)] + [f"ages-{i}" for i in range(1, 5)]:      # the approved drawings, unless this video has its own
            o = base / "img" / f"{f}.png"; shutil.copy(o if o.exists() else HERE / "templates/demo-climb/img" / f"{f}.png", out / "assets/img" / f"{f}.png")
    a, b = cur["start"], cur["end"]
    for m in climb["K"].values():
        for t, d, *_ in m[1:]:
            if t < b and t + d > a: events.append([round(max(a, t), 3), round(min(b, t + d), 3)])
            if b >= dur - .01 and t < b < t + d + .15: die(f"a climb movement at {t:.2f}s is still running when the video ends")
    return f'<canvas class="climb layer" data-a="{a}" data-b="{b}" width="1920" height="1080" style="left:0;top:0;width:1920px;height:1080px"></canvas>'

TYPES = dict(climb=c_climb, geo=c_geo, marks=c_marks, scene=c_scene, place=c_place, term=c_term, list=c_list, facts=c_facts, callouts=c_callouts, compare=c_compare, quote=c_quote, growth=c_growth)

# ---------- build ----------
if (out / "assets").exists(): shutil.rmtree(out / "assets")
(out / "assets/img").mkdir(parents=True); (out / "renders").mkdir(exist_ok=True)
shutil.copytree(HERE / "assets/fonts", out / "assets/fonts");
head = sorted((HERE / "assets/fonts").glob("Headline.*"))      # your own headline font, if you have one; otherwise Outfit
HEAD = head[0].name if head else "Outfit-Variable.ttf"
shutil.copytree(HERE / "assets/vendor", out / "assets/vendor"); shutil.copy(HERE / "assets/grain.png", out / "assets/grain.png")
dur = float(spec["duration"]); cards = spec["cards"]; prev = 0.0
for c in cards:
    c["_s"] = prev = at(c["start"], prev)
for k, c in enumerate(cards):
    nxt = cards[k + 1]["_s"] if k + 1 < len(cards) else dur; e = c.get("end")
    c["_e"] = nxt if e is None else float(e) if isinstance(e, (int, float)) else min(find(e, c["_s"])[1] + HOLD, nxt)
    if c["_e"] > nxt + 1e-6: die(f"card {k + 1} runs into the next one")
hosts = []; table = []
for k, c in enumerate(cards, 1):
    s, e = round(c["_s"], 3), round(c["_e"], 3); cur.update(id=f"card-{k}", type=c["type"], start=s, end=e)
    if c["type"] not in TYPES: die(f'unknown type {c["type"]}; use one of {", ".join(TYPES)}')
    g = "full" if c.get("fit") == "full" else c.get("ground", "soil")
    if g not in ("soil", "bone", "full"): die("ground must be soil or bone")
    np_ = len(anims); body = TYPES[c["type"]](c, s); deco = ""
    if g == "soil": deco = '<svg class="geo" viewBox="0 0 1920 1080"><g stroke="#B9B4A2" fill="none" stroke-width="1"><circle cx="960" cy="540" r="480" opacity=".16"/><circle cx="960" cy="540" r="340" opacity=".11"/><circle cx="960" cy="540" r="200" opacity=".08"/></g></svg>'
    if g == "bone": deco = '<div class="frame"></div>'
    # No source line on screen. Credits only go to CREDITS.txt, for the description.
    if c.get("credit"): credits.append(c["credit"])
    hosts.append(f'<section id="card-{k}" class="clip card {g if g != "full" else "soil"}" data-start="{s}" data-duration="{e - s:.3f}" data-track-index="1">{deco}{"" if g == "full" else "<div class=grain></div>"}{body}</section>')
    first = min([a for a, _ in events if a >= s - .01], default=s)
    if c["type"] not in ("callouts", "scene", "place", "geo", "marks", "climb") and not (c["type"] == "facts" and c.get("image_at") is None) and first - s > 0.8:
        print(f"WARNING card {k}: empty ground for {first - s:.1f}s after the cut. Start the card later, on its first shown words.")
    table.append((k, c["type"], g, s, e, c.get("title") or " ".join(p["text"] for p in c.get("parts", c.get("points", c.get("items", []))))))
audio = ""
if spec.get("audio"):
    a = base / spec["audio"]; shutil.copy(a, out / "assets" / a.name); audio = f'<audio id="narration" src="assets/{a.name}" data-start="0" data-duration="{dur}" data-track-index="10" data-volume="1"></audio>'
tpl = (HERE / "assets/page.html").read_text().replace("__GEO__", (HERE / "assets/geo.js").read_text() + (HERE / "assets/climb.js").read_text().replace("__CLIMB__", json.dumps(climb or None)))
for a, b in (("__HEADFONT__", HEAD), ("__DUR__", f"{dur}"), ("__CARDS__", "\n".join(hosts)), ("__AUDIO__", audio), ("__ANIMS__", json.dumps(anims))): tpl = tpl.replace(a, b)
(out / "index.html").write_text(tpl)
n = re.sub(r"[^a-z0-9]+", "-", out.name.lower()).strip("-")
(out / "package.json").write_text(json.dumps(dict(name=n, private=True, scripts={k: f"npx --yes hyperframes@{VERSION} {v}" for k, v in dict(dev="preview", check="check", render="render").items()}), indent=2))
(out / "hyperframes.json").write_text(json.dumps({"name": n}, indent=2)); (out / "meta.json").write_text(json.dumps({"id": n, "name": out.name}, indent=2))
(out / "events.json").write_text(json.dumps(dict(cards=[[t[3], t[4]] for t in table], events=events)))
(out / "CREDITS.txt").write_text("\n".join(dict.fromkeys(credits)) + "\n")
fps = 24000 / 1001; tc = lambda x: (lambda f: f"{f // 86400:02d}:{f // 1440 % 60:02d}:{f // 24 % 60:02d}:{f % 24:02d}")(-int(-x * fps // 1))
(out / "premiere-markers.csv").write_text("Marker Name,Description,In,Out,Duration,Marker Type\n" + "".join(f'{t[0]:03d} {t[1]},"{t[5].replace(chr(34), chr(34) * 2)}",{tc(t[3])},{tc(t[4])},{tc(t[4] - t[3])},Comment\n' for t in table))
for t in table: print(f"{t[0]:3d}  {t[1]:9s} {t[2]:5s} {t[3]:7.2f} -> {t[4]:7.2f}  {t[5][:70]}")
print(f"{len(events)} animations -> {out}")
