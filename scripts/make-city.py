#!/usr/bin/env python3
"""Disegna la città della homepage: static/art/citta.webp (colore) e citta-z.webp (profondità).

Uso: scripts/make-city.py CARTELLA [larghezza]      (servono numpy e Pillow)
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
H = W * 9 // 16
CX, CY, F = 0.665 * W, 0.60 * H, 0.62 * W
CAM = np.array([0, 1.75, 0], np.float32)
hexc = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32) ** 2.2
CIANO, ROSA, VIOLA, VERDE, GIALLO, ARANCIO = map(hexc, ("5fe3ff", "ff4fb4", "a970ff", "50fa7b", "f1fa8c", "ffb86c"))
NEBBIA = hexc("4b3b8f") * 0.16 + hexc("1d6f8f") * 0.16
rng = np.random.default_rng(443)

# Palazzi: x0 x1 y1 z0 z1 seme
CASE = []
for lato in (-1, 1):
    z = 1.5 if lato < 0 else 3.0
    while z < 130:
        d = rng.uniform(5, 11); g = rng.uniform(4.1, 5.6); h = rng.uniform(9, 26) + z * 0.22
        a, b = sorted((lato * g, lato * (g + 14)))
        CASE.append((a, b, h, z, z + d - rng.choice([0, 0, 0.9]), rng.integers(1 << 30)))
        if rng.random() < .6:  # corpo arretrato più alto
            a, b = sorted((lato * (g + 2.5), lato * (g + 15)))
            CASE.append((a, b, h + rng.uniform(5, 16), z + 1, z + d - 1, rng.integers(1 << 30)))
        z += d
CASE += [(-9, -1.5, 44, 136, 150, 7), (1.2, 10, 58, 142, 156, 8), (-3, 2.5, 30, 160, 170, 9)]


def insegna(testo, verticale, px=120):
    f = ImageFont.truetype(FONT, px)
    if verticale:
        im = Image.new("L", (int(px * 1.0), int(px * 1.02 * len(testo) + px * .35)))
        d = ImageDraw.Draw(im)
        for i, c in enumerate(testo):
            d.text((im.width / 2, px * .68 + i * px * 1.02), c, 255, f, anchor="mm")
    else:
        im = Image.new("L", (int(f.getlength(testo) + px * .5), int(px * 1.4)))
        ImageDraw.Draw(im).text((im.width / 2, im.height / 2), testo, 255, f, anchor="mm")
    ImageDraw.Draw(im).rounded_rectangle((4, 4, im.width - 5, im.height - 5), 12, outline=255, width=6)
    return np.asarray(im, np.float32) / 255


import subprocess
FONT = subprocess.run(["fc-match", "-f", "%{file}", "JetBrains Mono:bold"], capture_output=True, text=True).stdout
# Insegne rivolte alla strada: testo verticale? xc yc z altezza colore
SEGNI = [("OPENSASE", 1, 3.75, 7.0, 15, 6.4, ROSA), ("443", 0, -3.5, 4.9, 13, 1.0, CIANO), ("WIREGUARD", 1, -3.9, 9.4, 22, 8.0, CIANO),
         ("ZERO TRUST", 1, 3.7, 12.5, 32, 11, VIOLA), ("SSH", 0, 3.2, 4.0, 24, 1.3, VERDE), ("ROOT", 1, -3.2, 9.5, 36, 5.6, ROSA),
         ("DNS", 0, -2.9, 4.6, 27, 1.3, GIALLO), ("TLS 1.3", 0, 2.1, 9.6, 46, 1.9, CIANO), ("BGP", 1, -3.2, 13, 52, 6.5, VIOLA),
         ("EDGE", 0, -1.6, 8.6, 60, 2.3, ROSA), ("IPSEC", 1, 3.3, 16, 64, 9, ARANCIO), ("NOISE", 1, -3.4, 18, 84, 11, CIANO)]
TEX = [insegna(t, v) for t, v, *_ in SEGNI]


def sfoca(a, r):
    fy, fx = np.fft.fftfreq(a.shape[0])[:, None], np.fft.rfftfreq(a.shape[1])[None]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * r) ** 2 * (fx * fx + fy * fy)), a.shape).astype(np.float32)


def h2(a, b, s):
    v = np.sin(a * 127.1 + b * 311.7 + (s % 997) * 7.13) * 43758.5453
    return v - np.floor(v)


def colora(o, d):
    """Colore e distanza lungo i raggi o + t d (forme N,3)."""
    n = len(d); t = np.full(n, 1e9, np.float32); chi = np.full(n, -1); asse = np.zeros(n, np.int8)
    inv = 1 / np.where(np.abs(d) < 1e-6, 1e-6, d)
    for i, (x0, x1, y1, z0, z1, _) in enumerate(CASE):
        a = (np.array([x0, -50, z0], np.float32) - o) * inv; b = (np.array([x1, y1, z1], np.float32) - o) * inv
        lo = np.minimum(a, b); hi = np.maximum(a, b); tn = lo.max(1); ok = (tn < hi.min(1)) & (tn > .01) & (tn < t)
        t[ok] = tn[ok]; chi[ok] = i; asse[ok] = lo[ok].argmax(1)
    p = o + d * np.minimum(t, 400)[:, None]
    col = np.zeros((n, 3), np.float32); emi = np.zeros((n, 3), np.float32)
    for i, (x0, x1, y1, z0, z1, s) in enumerate(CASE):
        m = chi == i
        if not m.any(): continue
        q = p[m]; ax = asse[m]; u = np.where(ax == 0, q[:, 2], q[:, 0]); v = q[:, 1]
        passo, piano = .78 + (s % 5) * .11, 1.25 + (s % 3) * .16
        cu, cv = np.floor(u / passo), np.floor(v / piano); fu, fv = u / passo - cu, v / piano - cv
        vetro = (fu > .16) & (fu < .84) & (fv > .24) & (fv < .8) & (v > 3.1) & (ax != 1)
        r = h2(cu, cv, s); r2 = h2(cu + 31, cv - 7, s); acceso = vetro & (r < .26)
        fascia = h2(cv * 0 + 3, cv, s) < .07
        base = np.array([.007, .008, .015], np.float32) * (1 + .5 * h2(np.floor(u * 7), np.floor(v * 5), s))[:, None]
        base = base * np.where((fv < .08) | (fu < .05), .4, 1)[:, None]
        base[vetro] = [.006, .010, .020]
        tinta = np.where((r2 < .55)[:, None], hexc("8fd8ff"), np.where((r2 < .82)[:, None], hexc("ffc98a"), hexc("c79bff")))
        e = np.zeros_like(base); e[acceso] = (tinta * (.03 + .5 * r2[:, None] ** 3) * (.55 + .45 * fv[:, None]))[acceso]
        e[vetro & fascia] = (hexc("8be9fd") * .28)
        neg = (v < 2.7) & (v > .35) & (ax == 0) & (h2(np.floor(u / 3.2), cv * 0, s) < .45) & ((u / 3.2) % 1 > .12) & ((u / 3.2) % 1 < .9)
        serr = .45 + .55 * ((v * 9) % 1 > .3)
        cn = np.stack([CIANO, ROSA, VIOLA, ARANCIO])[(h2(np.floor(u / 3.2), cv * 0 + 9, s) * 4).astype(int)]
        e[neg] = (cn * (.15 * serr * np.clip((q[:, 2] - 5) / 14, .10, 1))[:, None])[neg]
        filo = (np.abs(v - y1 + .12) < .07 + q[:, 2] * .0015) & (s % 3 == 0); e[filo] = [CIANO, ROSA, VIOLA][(s // 3) % 3] * 1.3
        col[m] = base; emi[m] = e
        N = np.zeros_like(q); N[np.arange(len(q)), ax] = -np.sign(d[m][np.arange(len(q)), ax]); luce = np.zeros_like(q)
        for (_, _, xc, yc, zc, hh, c) in SEGNI:
            L = np.array([xc * .82, yc, zc - .6], np.float32) - q; r2_ = (L * L).sum(1) + 1.2
            luce += np.maximum((L * N).sum(1), 0)[:, None] / (r2_ ** 1.5)[:, None] * c * hh * .5
        col[m] = base * (1 + 26 * luce) + luce * .012
    col += emi
    for (_, _, xc, yc, zc, hh, c), tx in zip(SEGNI, TEX):
        th, tw = tx.shape; ww = hh * tw / th; tt = (zc - o[:, 2]) * inv[:, 2]
        u = (o[:, 0] + d[:, 0] * tt - xc) / ww + .5; v = .5 - (o[:, 1] + d[:, 1] * tt - yc) / hh
        ok = (tt > .01) & (tt < t) & (u > 0) & (u < 1) & (v > 0) & (v < 1)
        a = tx[(v[ok] * th).astype(int), (u[ok] * tw).astype(int)][:, None]
        col[ok] = c * .035 + a * (c * 2.1 + .22); t[ok] = tt[ok]
    cielo = t > 1e8; y = np.clip(d[:, 1], 0, 1)[:, None]
    col[cielo] = (NEBBIA * np.exp(-y * 3.4) + hexc("12101f") * .3)[cielo]
    f = np.exp(-np.maximum(np.minimum(t, 400) - 6, 0) / 62)[:, None]
    f = np.where(cielo[:, None], 1, f)
    return col * f + NEBBIA * np.exp(-y * 3.4) * (1 - f), t


def persona(p):
    """Figura incappucciata, vista di spalle, un po' più avanti di noi."""
    q = p - np.array([.18, 0, 5.4], np.float32); x, y, z = q.T
    def ell(c, r):
        k = np.stack([x, y, z], 1) - np.array(c, np.float32); r = np.array(r, np.float32); m = np.linalg.norm(k / r, axis=1); return (m - 1) * r.min()
    def cap(a, b, r0, r1):
        a, b = np.array(a, np.float32), np.array(b, np.float32); k = np.stack([x, y, z], 1) - a; ba = b - a
        h = np.clip((k @ ba) / (ba @ ba), 0, 1); return np.linalg.norm(k - h[:, None] * ba, axis=1) - (r0 + (r1 - r0) * h)
    def su(a, b, k):
        h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
    ang = np.arctan2(x, z); basso = np.clip((1.25 - y) / .9, 0, 1)
    corpo = cap((0, 1.30, 0), (.01, .50, .02), .165, .235) + (.014 * np.sin(ang * 9 + y * 1.5) + .008 * np.sin(ang * 17 + 2)) * basso
    corpo = np.maximum(corpo, .36 + .03 * np.sin(ang * 3) - y)
    corpo = su(corpo, cap((-.17, 1.435, 0), (.17, 1.435, 0), .085, .085), .1)
    testa = su(ell((.01, 1.70, .01), (.112, .145, .135)), ell((.005, 1.56, -.015), (.125, .09, .12)), .07)
    corpo = su(corpo, testa, .05)
    for s in (-1, 1):
        corpo = su(corpo, cap((s * .215, 1.42, 0), (s * .275, 1.12, -.03), .068, .058), .035)
        corpo = su(corpo, cap((s * .275, 1.12, -.03), (s * .225, .90, .07), .058, .05), .02)
        corpo = np.minimum(corpo, cap((s * .085, .5, 0), (s * .11, .08, -.05 * s), .07, .052))
        corpo = np.minimum(corpo, ell((s * .115, .045, -.05 * s + .02), (.058, .05, .13)))
    return corpo * .7


def figura(o, d, t):
    s = np.full(len(d), 4.2, np.float32) / np.maximum(d[:, 2], .1); viva = np.ones(len(d), bool); preso = ~viva
    for _ in range(90):
        i = np.flatnonzero(viva)
        if not len(i): break
        k = persona(o[i] + d[i] * s[i, None]); s[i] += k; preso[i[k < .002]] = True; viva[i[(k < .002) | (s[i] * d[i, 2] > 6.8)]] = False
    return preso & (s < t), s


def riga(blocco):
    y0, y1 = blocco; ys, xs = np.mgrid[y0:y1, 0:W]; xs = xs.ravel() + .5; ys = ys.ravel() + .5
    d = np.stack([(xs - CX) / F, (CY - ys) / F, np.ones_like(xs)], 1).astype(np.float32); d /= np.linalg.norm(d, axis=1)[:, None]
    o = np.broadcast_to(CAM, d.shape).astype(np.float32); col, t = colora(o, d)
    giu = d[:, 1] < -1e-4; ts = np.where(giu, -CAM[1] / np.where(giu, d[:, 1], -1), 1e9); g = ts < t
    if g.any():
        p = o[g] + d[g] * ts[g, None]; X, Z = p[:, 0], p[:, 2]
        on = lambda a, b, f: np.sin(X * a + Z * b + f) 
        poz = np.clip(.5 + .5 * (on(1.1, .37, 0) + on(-.6, .9, 2) + on(2.3, -.5, 4)) / 1.7, 0, 1); poz = np.clip((poz - .32) * 3.4, .22, 1)
        N = np.stack([(.022 * on(9, 5, 1) + .02 * on(-13, 21, 0) + (h2(np.floor(X * 60), np.floor(Z * 30), 5) - .5) * .11 * (1.05 - poz)), np.ones_like(X), (.05 * on(4, 27, 3) + .04 * on(17, 11, 5)) * .6], 1).astype(np.float32)
        N /= np.linalg.norm(N, axis=1)[:, None]; dg = d[g]; r = dg - 2 * (dg * N).sum(1)[:, None] * N; r[:, 1] = np.maximum(r[:, 1], .002)
        cr, _ = colora(p + N * .01, r); pf, _ = figura(p, r, np.full(len(p), 1e9, np.float32)); cr[pf] *= .06
        fr = .30 + .62 * (1 - np.abs(dg[:, 1])) ** 5; c = cr * (fr * poz)[:, None] + np.array([.007, .008, .015])
        marc = (np.abs(np.abs(X) - 3.55) < .06); c[marc] *= .35
        f = np.exp(-np.maximum(ts[g] - 6, 0) / 62)[:, None]; col[g] = c * f + NEBBIA * (1 - f); t = np.where(g, ts, t)
    ok, s = figura(o, d, t)
    if ok.any():
        p = o[ok] + d[ok] * s[ok, None]; e = .004
        N = np.stack([persona(p + np.eye(3, dtype=np.float32)[k] * e) - persona(p - np.eye(3, dtype=np.float32)[k] * e) for k in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        bordo = np.clip(1 + (N * d[ok]).sum(1), 0, 1) ** 3.2; dx = np.clip(N[:, 0], 0, 1); sx = np.clip(-N[:, 0], 0, 1); su_ = np.clip(N[:, 1], 0, 1)
        col[ok] = np.array([.004, .004, .008]) + (bordo * dx * 1.5)[:, None] * ROSA + (bordo * sx * 1.3)[:, None] * CIANO + (bordo * su_ * .5)[:, None] * VIOLA + (dx ** 3 * .02)[:, None] * ROSA + (sx ** 3 * .015)[:, None] * CIANO
        t = np.where(ok, s, t)
    return col.reshape(-1, W, 3), t.reshape(-1, W)


if __name__ == "__main__":
    n = 30; tagli = [(H * i // n, H * (i + 1) // n) for i in range(n)]
    with ProcessPoolExecutor(10) as ex: r = list(ex.map(riga, tagli))
    col = np.concatenate([a for a, _ in r]); t = np.concatenate([b for _, b in r])
    # Cavi tra i palazzi
    im = Image.new("L", (W, H)); dr = ImageDraw.Draw(im)
    for z, ya, yb, giu in ((9, 6.6, 7.2, .9), (12, 9.6, 8.4, 1.1), (19, 9, 10.5, 1.4), (28, 14, 12, 1.6)):
        pt = [(CX + (-4.6 + 9.2 * k) / z * F, CY - (ya + (yb - ya) * k - giu * 4 * k * (1 - k) - 1.75) / z * F) for k in np.linspace(0, 1, 60)]
        dr.line(pt, 255, max(1, int(W / 1920 * 26 / z)))
    m = (np.asarray(im, np.float32) / 255)[:, :, None]; col = col * (1 - m * .85)
    # Alone delle luci
    for r_, k in ((W / 420, .28), (W / 110, .16), (W / 26, .10)):
        b = np.stack([sfoca(np.minimum(col[:, :, c], 4), r_) for c in range(3)], 2); col = col + b * k
    x = col * 1.7; x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14); x = np.clip(x, 0, 1) ** (1 / 2.2)
    Image.fromarray((x * 255 + rng.uniform(0, 1, x.shape)).clip(0, 255).astype(np.uint8)).save(sys.argv[1] + "/citta.webp", quality=84, method=6)
    z = np.clip(1 - np.log(np.clip(t, 2, 160) / 2) / np.log(80), 0, 1)
    Image.fromarray((z * 255).astype(np.uint8)).resize((W // 4, H // 4), 4).filter(ImageFilter.GaussianBlur(1.5)).save(sys.argv[1] + "/citta-z.webp", quality=70)
