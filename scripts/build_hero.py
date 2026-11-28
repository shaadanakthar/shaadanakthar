#!/usr/bin/env python3
"""
Hero banner generator: software-rendered 3D golden particle globe (true perspective,
lit particles, Natural Earth land, orbital rings, network arcs) + typographic hero.

Outputs  assets/hero.webp (animated, high quality) and assets/hero.gif (fallback).
Needs:   numpy scipy pillow     Resources (auto-downloaded): JetBrains Mono (OFL), Natural Earth (public domain)
"""
import json, math, os, sys, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get("RES_DIR", os.path.join(HERE, "..", ".cache"))
OUT = os.environ.get("OUT_DIR", os.path.join(HERE, "..", "assets"))
os.makedirs(RES, exist_ok=True); os.makedirs(OUT, exist_ok=True)
URLS = {
 "JBM-Regular.ttf": "https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf/JetBrainsMono-Regular.ttf",
 "JBM-Bold.ttf": "https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf/JetBrainsMono-Bold.ttf",
 "land.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson"}
for n, u in URLS.items():
    p = os.path.join(RES, n)
    if not os.path.exists(p): urllib.request.urlretrieve(u, p)

# ---------------------------------------------------------------- design tokens
W, H = 1200, 500
BG = np.array([11, 16, 32.]); OBS = np.array([8, 11, 18.])
GOLD = np.array([214, 180, 92.]); HI = np.array([255, 232, 160.]); DEEP = np.array([150, 98, 28.])
SILVER = np.array([197, 202, 212.]); MUTED = (137, 149, 172); SOFT = (232, 236, 244)
GX, GY, R = 905, 250, 142           # globe centre / radius (px)
D = 3.6 * R                          # camera distance (perspective)
RX0 = 600; Wr = W - RX0; Hh = H      # animated region
N = int(os.environ.get("FRAMES", 120))
TILT = math.radians(22)
L = np.array([-0.55, 0.50, 0.67]); L /= np.linalg.norm(L)
S = 2
def font(sz, bold=False): return ImageFont.truetype(os.path.join(RES, "JBM-Bold.ttf" if bold else "JBM-Regular.ttf"), int(sz))

# ---------------------------------------------------------------- geometry helpers
def fib(n):
    i = np.arange(n) + .5; y = 1 - 2 * i / n; r = np.sqrt(1 - y * y); th = math.pi * (1 + 5 ** .5) * i
    return np.stack([r * np.sin(th), y, r * np.cos(th)], 1)      # lon = atan2(x, z): east is to the right
def ll2v(lat, lon):
    lat, lon = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)], -1)
def rot_y(p, a):
    c, s = math.cos(a), math.sin(a); return np.stack([p[:, 0] * c + p[:, 2] * s, p[:, 1], -p[:, 0] * s + p[:, 2] * c], 1)
def rot_x(p, a):
    c, s = math.cos(a), math.sin(a); return np.stack([p[:, 0], p[:, 1] * c - p[:, 2] * s, p[:, 1] * s + p[:, 2] * c], 1)
def rot_z(p, a):
    c, s = math.cos(a), math.sin(a); return np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1)
def proj(p):                                  # p in units of R
    s = D / (D - p[:, 2] * R)
    return GX + p[:, 0] * R * s - RX0, GY - p[:, 1] * R * s, s

def land_mask(size=(2048, 1024)):
    gj = json.load(open(os.path.join(RES, "land.geojson"))); img = Image.new("L", size, 0); d = ImageDraw.Draw(img)
    xy = lambda ring: [((lo + 180) / 360 * size[0], (90 - la) / 180 * size[1]) for lo, la in ring]
    for f in gj["features"]:
        g = f["geometry"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for p in polys:
            d.polygon(xy(p[0]), fill=255)
            for hole in p[1:]: d.polygon(xy(hole), fill=0)
    return np.array(img) > 0

ACC = {"i": [], "w": [[], [], []]}
def splat(buf, x, y, col, amp, sig, rad=3):
    x, y, amp, sig = (np.asarray(a, float) for a in (x, y, amp, sig)); col = np.asarray(col, float)
    ok = (x > -6) & (x < Wr + 6) & (y > -6) & (y < Hh + 6) & (amp > .004)
    x, y, col, amp, sig = x[ok], y[ok], col[ok], amp[ok], sig[ok]
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); inv = 1 / (2 * sig * sig)
    for dy in range(-rad + 1, rad + 1):
        py = y0 + dy; cy = py + .5 - y
        for dx in range(-rad + 1, rad + 1):
            px = x0 + dx; cx = px + .5 - x
            w = np.exp(-(cx * cx + cy * cy) * inv) * amp
            m = (px >= 0) & (px < Wr) & (py >= 0) & (py < Hh) & (w > .002)
            if not m.any(): continue
            ACC["i"].append(py[m] * Wr + px[m])
            for c in range(3): ACC["w"][c].append(w[m] * col[m, c])
def flush():
    idx = np.concatenate(ACC["i"]); out = np.stack([np.bincount(idx, weights=np.concatenate(ACC["w"][c]), minlength=Hh * Wr) for c in range(3)])
    ACC["i"].clear(); [l.clear() for l in ACC["w"]]; return out

# ---------------------------------------------------------------- scene data
rng = np.random.default_rng(11)
mask = land_mask()
pts = fib(26000)
lon = np.arctan2(pts[:, 0], pts[:, 2]); lat = np.arcsin(pts[:, 1])
u = ((lon + math.pi) / (2 * math.pi) * (mask.shape[1] - 1)).astype(int); v = ((math.pi / 2 - lat) / math.pi * (mask.shape[0] - 1)).astype(int)
is_land = mask[v, u]
LAND = pts[is_land]; OCEAN = pts[(~is_land)][rng.random((~is_land).sum()) < 0.10]
# graticule
grat = []
for lo in range(-180, 180, 30): grat.append(ll2v(np.linspace(-80, 80, 110), np.full(110, lo)))
for la in (-60, -30, 0, 30, 60): grat.append(ll2v(np.full(150, la), np.linspace(-180, 180, 150, endpoint=False)))
GRAT = np.concatenate(grat)
# network nodes + arcs (on land, deterministic)
cand = LAND[np.abs(LAND[:, 1]) < .9]
NODES = cand[rng.choice(len(cand), 17, replace=False)]
ang = np.arccos(np.clip(NODES @ NODES.T, -1, 1)); pairs = set()
for i in range(len(NODES)):
    for j in np.argsort(ang[i])[1:3]: pairs.add(tuple(sorted((i, int(j)))))
for _ in range(5):
    i, j = rng.choice(len(NODES), 2, replace=False); pairs.add(tuple(sorted((int(i), int(j)))))
ARCS = []
for k, (i, j) in enumerate(sorted(pairs)):
    a, b = NODES[i], NODES[j]; om = math.acos(float(np.clip(a @ b, -1, 1)))
    t = np.linspace(0, 1, 72)[:, None]
    sl = (np.sin((1 - t) * om) * a + np.sin(t * om) * b) / math.sin(om)
    ARCS.append((sl * (1 + 0.34 * np.sin(math.pi * t) * (om / math.pi) ** .8), int(rng.integers(1, 3)), float(rng.random())))
TW = rng.integers(0, len(LAND), 70); TWPH = rng.random(70)
RINGS = [dict(a=1.24, inc=14, roll=-18, m=1, n=520, ph=.4), dict(a=1.36, inc=64, roll=24, m=-1, n=600, ph=2.1), dict(a=1.50, inc=-30, roll=52, m=2, n=680, ph=4.0)]
MARK = ll2v(0., 0.)[None, :]          # abstract marker ("null island"): intentionally not a real place

# ---------------------------------------------------------------- static layer (typography, grid, atmosphere)
def build_static():
    yy, xx = np.mgrid[0:H * S, 0:W * S].astype(np.float32) / S
    d = np.clip(np.sqrt(((xx - GX) / (W * .8)) ** 2 + ((yy - GY) / (H * .95)) ** 2), 0, 1)[..., None]
    base = BG * (1 - d * .75) + OBS * (d * .75)
    g = np.zeros((H * S, W * S), np.float32)
    for k in range(0, W + 1, 40): g[:, k * S:k * S + 2] = np.maximum(g[:, k * S:k * S + 2], .10 if k % 200 == 0 else .055)
    for k in range(0, H + 1, 40): g[k * S:k * S + 2, :] = np.maximum(g[k * S:k * S + 2, :], .10 if k % 200 == 0 else .055)
    fade = .30 + .70 * np.exp(-(((xx - GX) / 430) ** 2 + ((yy - GY) / 330) ** 2))
    base = base + (g * fade)[..., None] * SILVER
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
    def T(x, y, s, f, fill, sp=0.):
        cx = x * S
        for ch in s: dr.text((cx, y * S), ch, font=f, fill=fill, anchor="ls"); cx += f.getlength(ch) + sp * S
        return cx / S
    fS = lambda sz, b=False: font(sz * S, b)
    gc = tuple(int(c) for c in GOLD); dim = (150, 125, 65)
    x0 = 72
    dr.rectangle([x0 * S, 52 * S, (x0 + 9) * S, 61 * S], fill=gc)
    T(x0 + 22, 62, "GIT PROFILE / DIGITAL IDENTITY", fS(15), gc, 3.2)
    dr.line([(470 * S, 57 * S), (640 * S, 57 * S)], fill=(60, 56, 50), width=S)
    T(x0, 142, "HELLO, WORLD. I'M", fS(24), MUTED, 5)
    # name with gold gradient
    nf = fS(64, True); mk = Image.new("L", im.size, 0); md = ImageDraw.Draw(mk); cx = x0 * S
    for ch in "SHAADAN AKTHAR": md.text((cx, 226 * S), ch, font=nf, fill=255, anchor="ls"); cx += nf.getlength(ch) + 1.0 * S
    gx = np.linspace(0, 1, im.size[0])[None, :, None]
    grad = np.concatenate([np.clip(246 - 40 * gx, 0, 255), np.clip(226 - 52 * gx, 0, 255), np.clip(168 - 78 * gx, 0, 255)], 2)
    grad = np.repeat(grad, im.size[1], 0).astype(np.uint8)
    im.paste(Image.fromarray(grad), (0, 0), mk)
    # hairline
    for i in range(0, 540 * S):
        a = max(0., 1 - i / (540 * S)); c = tuple(int(BG[k] + (GOLD[k] - BG[k]) * a * .9) for k in range(3))
        dr.line([(x0 * S + i, 252 * S), (x0 * S + i, 252 * S + 1)], fill=c)
    cx = T(x0, 302, "AI/ML STUDENT ", fS(23), SOFT, 2); cx = T(cx, 302, "| ", fS(23), gc, 2); T(cx, 302, "FULL-STACK DEVELOPER", fS(23), SOFT, 2)
    cx = x0
    for i, tk in enumerate(["PYTHON", "JAVASCRIPT", "REACT", "AI", "ML"]):
        if i: cx = T(cx, 348, " / ", fS(18), gc, 2.4)
        cx = T(cx, 348, tk, fS(18), MUTED, 2.4)
    cx = T(x0, 410, "Practical AI, built with guardrails.", fS(21), SOFT, .4)
    dr.rectangle([(cx + 6) * S, 394 * S, (cx + 18) * S, 412 * S], fill=gc)
    dr.line([(x0 * S, 440 * S), (600 * S, 440 * S)], fill=(34, 44, 72), width=S)
    dr.ellipse([x0 * S, 458 * S, (x0 + 9) * S, 467 * S], fill=gc)
    T(x0 + 22, 468, "@shaadanakthar", fS(21, True), gc, 1.2)
    T(360, 468, "NODE_00 · 00.000°N 00.000°E", fS(12), (96, 108, 134), 1.6)
    # right-hand technical annotations
    for k in range(640, 1171, 30): dr.line([(k * S, (GY - (4 if (k - 640) % 90 else 8)) * S), (k * S, (GY + (4 if (k - 640) % 90 else 8)) * S)], fill=(52, 62, 92), width=S)
    dr.line([(640 * S, GY * S), (1170 * S, GY * S)], fill=(30, 38, 62), width=1)
    for k in range(40, 470, 30): dr.line([((GX - (4 if (k - 40) % 90 else 8)) * S, k * S), ((GX + (4 if (k - 40) % 90 else 8)) * S, k * S)], fill=(52, 62, 92), width=S)
    dr.line([(GX * S, 40 * S), (GX * S, 470 * S)], fill=(30, 38, 62), width=1)
    f12 = fS(12); lab = lambda x, y, s, right=False: T(x - (sum(f12.getlength(c) + 1.6 * S for c in s) / S if right else 0), y, s, f12, (96, 108, 134), 1.6)
    lab(1166, 34, "ORBITAL ARRAY / 03 RINGS", True); lab(1166, 480, "FIG.01 — PARTICLE GLOBE", True); lab(640, 52, "TILT 22.0°")
    dr.rectangle([S * 12, S * 12, S * (W - 12), S * (H - 12)], outline=(30, 40, 68), width=S)
    for (px, py, sx_, sy_) in [(12, 12, 1, 1), (W - 12, 12, -1, 1), (12, H - 12, 1, -1), (W - 12, H - 12, -1, -1)]:
        dr.line([(px * S, py * S), ((px + 30 * sx_) * S, py * S)], fill=dim, width=2 * S); dr.line([(px * S, py * S), (px * S, (py + 30 * sy_) * S)], fill=dim, width=2 * S)
    st = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32)
    # atmosphere + glassy core (region only, 1x)
    yy2, xx2 = np.mgrid[0:H, RX0:W].astype(np.float32) + .5
    dx = (xx2 - GX) / R; dy = -(yy2 - GY) / R; r = np.sqrt(dx * dx + dy * dy); nz = np.sqrt(np.clip(1 - r * r, 0, 1))
    lam = np.clip(dx * L[0] + dy * L[1] + nz * L[2], 0, 1)
    lit_dir = np.clip((dx * L[0] + dy * L[1]) / np.maximum(r, 1e-3) * .5 + .5, 0, 1)
    inside = (r < 1)[..., None]
    core = np.array([20, 30, 60.]) * (.20 + .80 * lam ** 1.4)[..., None]
    rim = np.exp(-((r - 1.0) / .016) ** 2) * (.30 + .70 * lit_dir) * 150
    halo = np.where(r > 1, np.exp(-(r - 1) / .10), 0) * (.25 + .75 * lit_dir) * 46
    inner = np.exp(-((r - .93) / .09) ** 2) * (.25 + .75 * lit_dir) * 26
    glow = np.array([240, 205, 132.]) / 255.
    add = core * inside + ((rim + halo + inner)[..., None] * glow)
    reg = st[:, RX0:] + add
    return st, reg
STATIC_FULL, STATIC_REG = build_static()

# ---------------------------------------------------------------- frame renderer
F12 = font(12); F11 = font(11)
def facing(z, front=(.62, .38), back=.13): return np.where(z >= 0, front[0] + front[1] * z, back)
def render(f):
    t = f / N; phi = 2 * math.pi * t + 0.55
    buf = np.zeros((3, Hh * Wr), np.float64)
    def view(p): return rot_x(rot_y(p, phi), TILT)
    # --- ocean sparkle + graticule (depth cue, volume)
    for P, col, a0, sg in ((OCEAN, np.array([120, 140, 192.]) / 255, .20, .5), (GRAT, np.array([150, 165, 205.]) / 255, .13, .45)):
        q = view(P); x, y, s = proj(q); lam = np.clip(q @ L, 0, 1)
        amp = a0 * facing(q[:, 2]) * (.55 + .45 * lam)
        splat(buf, x, y, np.tile(col, (len(q), 1)), amp, np.full(len(q), sg) * s, 2)
    # --- land
    q = view(LAND); x, y, s = proj(q); lam = np.clip(q @ L, 0, 1); z = q[:, 2]
    k = (.28 + .72 * lam)[:, None]; col = (DEEP * (1 - k) + np.array([232, 178, 70.]) * k + HI * np.clip(lam - .78, 0, 1)[:, None] * .35) / 255
    amp = (.50 + .50 * lam) * facing(z, (.70, .30), .16)
    splat(buf, x, y, col, amp * .95, np.where(z >= 0, .62, .48) * s, 3)
    # --- twinkling highlights
    sel = TW; tw = (.5 + .5 * np.sin(2 * math.pi * (t * 2 + TWPH))) ** 2
    qq = q[sel]; zz = qq[:, 2]; vis = np.clip((zz + .1) / .4, 0, 1)
    splat(buf, x[sel], y[sel], np.tile(HI / 255, (len(sel), 1)), (.25 + .85 * tw) * vis * np.where(zz > 0, 1, .05), np.full(len(sel), 1.15) * s[sel], 4)
    # --- network arcs, pulses, nodes (batched)
    AX, AY, AS_, AV, PX, PY, PS, PV = [], [], [], [], [], [], [], []
    for pa, k_, off in ARCS:
        q = view(pa); x, y, s = proj(q); z = q[:, 2]; vis = facing(z, (.9, .1), .06)
        AX.append(x); AY.append(y); AS_.append(s); AV.append(vis)
        idx = ((t * k_ + off) % 1.0) * (len(q) - 1)
        for tail in range(7):
            ii = int(np.clip(idx - tail * .9, 0, len(q) - 1)); fall = (1 - tail / 7) ** 1.6
            PX.append(x[ii]); PY.append(y[ii]); PS.append(s[ii]); PV.append(fall * vis[ii])
    AX, AY, AS_, AV = map(np.concatenate, (AX, AY, AS_, AV))
    splat(buf, AX, AY, np.tile(np.array([226, 206, 150.]) / 255, (len(AX), 1)), .26 * AV, np.full(len(AX), .5) * AS_, 2)
    splat(buf, np.array(PX), np.array(PY), np.tile(HI / 255, (len(PX), 1)), 0.8 * np.array(PV), 0.95 * np.array(PS), 4)
    qn = view(NODES); x, y, s = proj(qn); vis = np.where(qn[:, 2] > -.05, 1, .08)
    tw = (.5 + .5 * np.sin(2 * math.pi * (t + np.arange(len(NODES)) / len(NODES)))) ** 2
    splat(buf, x, y, np.tile(HI / 255, (len(qn), 1)), (.6 + .6 * tw) * vis, np.full(len(qn), 1.1) * s, 4)
    # --- orbital rings, comets, satellites
    for ri, rg in enumerate(RINGS):
        tt = np.linspace(0, 2 * math.pi, rg["n"], endpoint=False)
        p = np.stack([rg["a"] * np.cos(tt), np.zeros_like(tt), rg["a"] * np.sin(tt)], 1)
        p = rot_z(rot_x(p, math.radians(rg["inc"])), math.radians(rg["roll"]))
        x, y, s = proj(p); z = p[:, 2]
        occl = (z < 0) & (np.hypot(x + RX0 - GX, y - GY) < R * s * .995)
        vis = np.where(z >= 0, .75 + .25 * z / rg["a"], .42) * np.where(occl, .22, 1)
        comet = (.5 + .5 * np.cos(2 * (tt - 2 * math.pi * rg["m"] * t - rg["ph"]))) ** 3
        col = np.tile(SILVER / 255 * .6 + GOLD / 255 * .4, (len(tt), 1))
        splat(buf, x, y, col, (.20 + .80 * comet) * vis * .46, np.full(len(tt), .55) * s, 2)
        for sat, (sp_, sz) in enumerate(((rg["m"] * 2 + (1 if rg["m"] > 0 else -1), 1.9), )):
            for tail in range(16):
                ts = 2 * math.pi * sp_ * t + rg["ph"] * 1.7 - tail * .045 * (1 if sp_ > 0 else -1)
                sp = np.array([[rg["a"] * math.cos(ts), 0, rg["a"] * math.sin(ts)]])
                sp = rot_z(rot_x(sp, math.radians(rg["inc"])), math.radians(rg["roll"])); sx_, sy_, ss = proj(sp)
                oc = (sp[0, 2] < 0) and math.hypot(sx_[0] + RX0 - GX, sy_[0] - GY) < R * ss[0]
                a = (1 - tail / 16) ** 1.8 * (.18 if oc else (1 if sp[0, 2] >= 0 else .5))
                splat(buf, sx_, sy_, (HI / 255)[None, :], np.array([a * .95]), np.array([sz * .85 * (1 - tail / 40) * ss[0]]), 5)
    # --- abstract marker: surface reticle + beam
    qm = view(MARK); mz = qm[0, 2]
    lab_pos = None
    if mz > .08:
        vis = float(np.clip((mz - .08) / .3, 0, 1)); pm = qm[0]
        e1 = np.cross([0, 1, 0], pm); e1 /= np.linalg.norm(e1); e2 = np.cross(pm, e1)
        for rr, amp, n_ in ((.065, 1.0, 44), ((.07 + .13 * ((t * 2) % 1)), .75 * (1 - (t * 2) % 1), 60)):
            th = np.linspace(0, 2 * math.pi, n_, endpoint=False)[:, None]
            cp = pm * 1.002 + (np.cos(th) * e1 + np.sin(th) * e2) * rr; cp /= np.linalg.norm(cp, axis=1, keepdims=True) / 1.002
            x, y, s = proj(cp); splat(buf, x, y, np.tile(HI / 255, (n_, 1)), np.full(n_, amp * vis), np.full(n_, .75) * s, 3)
        uu = np.linspace(0, 1, 34)[:, None]; bp = pm * (1.0 + .42 * uu); x, y, s = proj(bp)
        splat(buf, x, y, np.tile(GOLD / 255, (34, 1)), (1 - uu[:, 0] * .55) * .9 * vis, np.full(34, .6) * s, 3)
        ex, ey, es = proj((pm * 1.42)[None, :]); splat(buf, ex, ey, (HI / 255)[None, :], np.array([1.2 * vis]), np.array([1.4]), 4)
        lab_pos = (float(ex[0]), float(ey[0]), vis)
        hx = np.linspace(0, 34, 26); splat(buf, ex + 8 + hx, np.full(26, ey[0] - 10), np.tile(GOLD / 255, (26, 1)), np.full(26, .5 * vis), np.full(26, .5), 2)
    # --- bloom + tone-map, composite over static region
    lin = flush().reshape(3, Hh, Wr)
    bl = gaussian_filter(lin, (0, 2.0, 2.0)) * .55 + gaussian_filter(lin, (0, 7, 7)) * .75 + gaussian_filter(lin, (0, 20, 20)) * .55
    tot = (lin + bl) * np.array([1.0, .86, .58])[:, None, None]; add = 255 * (1 - np.exp(-tot * .80))
    out = np.clip(STATIC_REG + np.moveaxis(add, 0, 2) * 1.0, 0, 255).astype(np.uint8)
    im = Image.fromarray(out); dr = ImageDraw.Draw(im)
    az = (360 * t + math.degrees(.55)) % 360
    dr.text((640 - RX0, 34), f"AZ {az:05.1f}°", font=F12, fill=(137, 149, 172), anchor="ls")
    if lab_pos:
        a = lab_pos[2]; c = tuple(int(BG[k] + (np.array([232, 214, 160])[k] - BG[k]) * a) for k in range(3))
        dr.text((lab_pos[0] + 10, lab_pos[1] - 15), "NODE_00", font=F11, fill=c, anchor="ls")
    full = STATIC_FULL.astype(np.uint8).copy(); full[:, RX0:] = np.asarray(im)
    return Image.fromarray(full)

if __name__ == "__main__":
    print("rendering", N, "frames ..."); frames = []
    for f in range(N):
        frames.append(render(f))
        if f % 20 == 0: print(" frame", f, flush=True)
    frames[0].save(os.path.join(OUT, "hero-poster.png"))
    # animated WebP (primary) — smooth, small
    frames[0].save(os.path.join(OUT, "hero.webp"), save_all=True, append_images=frames[1:], duration=int(os.environ.get("WEBP_MS", 66)),
                   loop=0, quality=int(os.environ.get("WEBP_Q", 84)), method=5)
    # GIF fallback: every Nth frame, one global palette, only the animated region (x0..x1) re-quantised
    step = int(os.environ.get("GIF_STEP", 3)); gx0, gx1 = 636, 1176
    sub = frames[::step]
    sample = Image.new("RGB", (W, H * 4)); [sample.paste(sub[i * len(sub) // 4], (0, i * H)) for i in range(4)]
    pal = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    static_p = Image.fromarray(STATIC_FULL.astype(np.uint8)).quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG)
    gif = []
    for fr in sub:
        p = static_p.copy(); reg = fr.crop((gx0, 0, gx1, H)).quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG); p.paste(reg, (gx0, 0)); gif.append(p)
    gif[0].save(os.path.join(OUT, "hero.gif"), save_all=True, append_images=gif[1:], duration=int(os.environ.get("GIF_MS", 120)), loop=0, optimize=False, disposal=1)
    for n in ("hero.webp", "hero.gif"): print(n, round(os.path.getsize(os.path.join(OUT, n)) / 1e6, 2), "MB")
