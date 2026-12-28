#!/usr/bin/env python3
"""ink.py in.png out.png [--from x,y] [--cols 4] [--no-matte] [--bold] [--gold]
Black pen drawing on white -> light lines on a cut-out filled with the ground colour, so it hides what is behind it.
--from x,y   (0 to 1) also writes out.t.png: the order in which the lines draw themselves, starting at that point and following the ink
--bold       thicker lines, for a drawing whose lines look thin next to the others
--gold       gold lines, for the moment something lights up (same order map as the light one)
--cols n     a sheet of n poses in equal columns -> out-1.png ... out-n.png, same scale, feet on the same line
--no-matte   lines only, for scenery at the very back
Nothing is faded at the edges: a drawing that touches an edge stops the script."""
import argparse, heapq, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
a = argparse.ArgumentParser(); a.add_argument("src"); a.add_argument("out"); a.add_argument("--from", dest="frm"); a.add_argument("--cols", type=int, default=1); a.add_argument("--no-matte", action="store_true"); a.add_argument("--bold", action="store_true"); a.add_argument("--gold", action="store_true"); a = a.parse_args()
LINE, GROUND = (200, 160, 80) if a.gold else (231, 229, 221), (67, 64, 55)
im = Image.open(a.src).convert("L"); W, H = im.size
if a.bold: im = im.filter(ImageFilter.MinFilter(5))

def bake(g):
    g = np.pad(np.asarray(g), 12, constant_values=255)      # room to flow round the feet
    ink = np.clip((238 - np.asarray(g, float)) * 1.45, 0, 255) * (np.asarray(g) <= 238)
    al = ink / 255; rgb = np.zeros((*al.shape, 3)); matte = np.zeros_like(al)
    if not a.no_matte:
        shut = Image.fromarray(((ink > 60) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))    # close small gaps in the outline
        p = Image.new("L", (shut.width + 2, shut.height + 2), 0); p.paste(shut, (1, 1)); ImageDraw.floodfill(p, (0, 0), 128)
        inside = Image.fromarray(((np.asarray(p)[1:-1, 1:-1] != 128) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7)); matte = np.asarray(inside.filter(ImageFilter.GaussianBlur(.8)), float) / 255
    for k in range(3): rgb[..., k] = LINE[k] * al + GROUND[k] * (1 - al)
    A = al + matte * (1 - al); rgb = np.where(matte[..., None] > .02, rgb, np.array(LINE, float))
    o = np.dstack([rgb, A * 255]).clip(0, 255).astype(np.uint8)[12:-12, 12:-12]
    return Image.fromarray(o, "RGBA"), ink[12:-12, 12:-12]

def order(ink, fx, fy):
    k = 3; h, w = ink.shape[0] // k, ink.shape[1] // k
    on = ink[:h * k, :w * k].reshape(h, k, w, k).max((1, 3)) > 70; ys, xs = np.nonzero(on)
    j = np.argmin((xs - fx * w) ** 2 + (ys - fy * h) ** 2); D = np.full(h * w, 1e9); s = int(ys[j] * w + xs[j]); D[s] = 0; q = [(0.0, s)]; f = on.ravel().tolist(); D = D.tolist()
    while q:
        d, i = heapq.heappop(q)
        if d > D[i]: continue
        x = i % w
        for n, ok in ((i - 1, x > 0), (i + 1, x < w - 1), (i - w, i >= w), (i + w, i < (h - 1) * w)):
            if ok:
                e = d + (1.0 if f[n] else 2.2)
                if e < D[n]: D[n] = e; heapq.heappush(q, (e, n))
    D = np.array(D).reshape(h, w); r = np.interp(D, np.quantile(D[on], np.linspace(0, 1, 101)), np.linspace(0, 1, 101))    # even amount of ink per moment
    return Image.fromarray((r * 255).astype(np.uint8)).resize((ink.shape[1], ink.shape[0]), Image.BILINEAR)

def edge(m, what):
    ys, xs = np.nonzero(m)
    if min(xs.min(), ys.min()) < 2 or xs.max() > W - 3 or ys.max() > H - 3: sys.exit(f"STOPPED: {what} touches the edge of the picture, so it would end in a straight cut. Redraw it with a margin.")
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1

A = np.asarray(im)
if a.cols == 1:
    x0, y0, x1, y1 = edge(A < 200, a.src); g = im.crop((x0 - 2, y0 - 2, x1 + 2, y1 + 2)); o, ink = bake(g); o.save(a.out); print(a.out, o.size)
    if a.frm: order(ink, *map(float, a.frm.split(","))).save(a.out.replace(".png", ".t.png"))
else:
    from scipy import ndimage as nd
    A = A.copy(); on = A < 200; base = np.nonzero(on)[0].max()
    rub = np.zeros_like(on)      # rub out a floor line between the feet: long flat ink with nothing above it
    for y in range(base - 24, base + 1): rub[y] = nd.binary_opening(on[max(0, y - 1):y + 2].any(0) & ~on[y - 30:y - 5].any(0), np.ones(22))
    A[nd.binary_dilation(rub, np.ones((5, 1)))] = 255
    lab, n = nd.label(nd.binary_dilation(A < 215, iterations=2)); size = np.bincount(lab.ravel()); size[0] = 0; big = np.argsort(size)[-a.cols:]
    if size[big].min() < size[big].max() * .4: sys.exit("STOPPED: poses overlap or one is missing; redraw the sheet with clear space between figures.")
    mid = {b: np.nonzero(lab == b)[1].mean() for b in big}; big = sorted(big, key=mid.get); of = {}
    for b, sl in enumerate(nd.find_objects(lab), 1):
        if b in mid: of[b] = b; continue
        cx = (sl[1].start + sl[1].stop) / 2; of[b] = min(big, key=lambda k: abs(mid[k] - cx)) if size[b] > 40 and sl[0].start < base - 26 else 0
    owner = np.array([0] + [of[b] for b in range(1, n + 1)])[lab]; P = []
    for b in big:
        m = owner == b; x0, y0, x1, y1 = edge(m & (A < 200), f"a pose in {a.src}"); g = np.where(m, A, 255)[y0:y1, x0:x1].astype(np.uint8)
        head = np.nonzero(g[:int((y1 - y0) * .11)] < 200)[1].mean(); P.append((g, head))      # poses line up by the head
    L = int(max(h for _, h in P)) + 6; R = int(max(g.shape[1] - h for g, h in P)) + 6; T = max(g.shape[0] for g, _ in P) + 6
    for k, (g, h) in enumerate(P, 1):
        o = Image.new("L", (L + R, T), 255); o.paste(Image.fromarray(g), (int(L - h), T - 3 - g.shape[0])); f = a.out.replace(".png", f"-{k}.png"); r, ink = bake(o); r.save(f); a.frm and order(ink, *map(float, a.frm.split(","))).save(f.replace(".png", ".t.png")); print(f, r.size, "head at", round(L / (L + R), 3))
