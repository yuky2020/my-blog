#!/usr/bin/env python3
"""Genera le illustrazioni del sito: oggetti 3D resi come incisioni a linee.

Ogni immagine è una maschera (bianco con trasparenza): il colore lo mette il CSS.

Uso: scripts/make-art.py CARTELLA [nome ...]      (servono numpy e Pillow)
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

L = np.array([-0.55, 0.75, -0.6]); L = L / np.linalg.norm(L)


def rot(p, ax, a):
    c, s = np.cos(a), np.sin(a)
    x, y, z = p
    if ax == "x": return np.stack([x, c * y - s * z, s * y + c * z])
    if ax == "y": return np.stack([c * x + s * z, y, -s * x + c * z])
    return np.stack([c * x - s * y, s * x + c * y, z])


def at(p, x=0, y=0, z=0): return p - np.array([x, y, z], dtype=np.float32)[:, None]
def ball(p, r): return np.sqrt((p * p).sum(0)) - r
def ell(p, a, b, c):
    q = p / np.array([a, b, c], dtype=np.float32)[:, None]
    return (np.sqrt((q * q).sum(0)) - 1) * min(a, b, c)
def cyl(p, r, h, e=0.02):  # asse z
    d = np.stack([np.hypot(p[0], p[1]) - r + e, np.abs(p[2]) - h + e])
    return np.minimum(d.max(0), 0) + np.hypot(*np.maximum(d, 0)) - e
def box(p, a, b, c, e=0.03):
    q = np.abs(p) - np.array([a - e, b - e, c - e], dtype=np.float32)[:, None]
    return np.sqrt((np.maximum(q, 0) ** 2).sum(0)) + np.minimum(q.max(0), 0) - e
def torus(p, R, r): return np.hypot(np.hypot(p[0], p[1]) - R, p[2]) - r  # asse z
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)
def ring_of(p, n, R):  # ripete attorno all'asse z
    a = np.arctan2(p[1], p[0]); s = 2 * np.pi / n
    a = (a + s / 2) % s - s / 2; r = np.hypot(p[0], p[1])
    return np.stack([r * np.cos(a) - R, r * np.sin(a), p[2]])
def U(*d): return np.minimum.reduce(d)


def cavo(p):
    p = rot(rot(p, "x", -0.28), "y", 0.95)
    out = cyl(at(p, z=4.4), 1.0, 4.1)
    q = p.copy(); tw = 0.35 * p[2]
    q = np.stack([p[0] * np.cos(tw) - p[1] * np.sin(tw), p[0] * np.sin(tw) + p[1] * np.cos(tw), p[2]])
    armor = cyl(at(ring_of(q, 22, 0.86), z=1.2), 0.115, 1.55) * 0.8
    mid = cyl(at(p, z=1.0), 0.66, 1.95)
    ins = cyl(at(p, z=0.6), 0.46, 2.25)
    core = U(cyl(at(ring_of(q, 6, 0.24), z=0.1), 0.115, 2.75), cyl(at(p, z=0.1), 0.12, 2.8)) * 0.8
    return U(out, armor, mid, ins, core)


def varco(p):
    p = rot(rot(p, "x", -0.3), "y", 0.62)
    g = U(torus(p, 0.98, 0.2), torus(at(p, z=0.55), 0.74, 0.1), torus(at(p, z=-0.55), 0.74, 0.1))
    s = U(ball(p, 0.36), cyl(p, 0.07, 2.6))
    return U(g, s, ball(at(p, z=-1.55), 0.15), ball(at(p, z=1.55), 0.15))


def chiave(p):
    p = rot(rot(rot(p, "z", -0.72), "y", 0.45), "x", 0.2)
    bow = U(torus(at(p, y=0.92), 0.4, 0.12), torus(at(p, x=.0, y=1.28), 0.1, 0.05))
    q = np.stack([p[0], p[2], p[1]])
    sh = U(cyl(at(q, z=-0.35), 0.105, 0.95), cyl(at(q, z=0.42), 0.19, 0.06), cyl(at(q, z=0.25), 0.16, 0.05))
    t = U(box(at(p, .3, -1.1), .24, .09, .06), box(at(p, .26, -.86), .2, .07, .06), box(at(p, .32, -.64), .26, .07, .06), box(at(p, .47, -.86), .06, .3, .06))
    return U(bow, sh, t)


def gear(p, n, R):
    a = np.arctan2(p[1], p[0]); r = np.hypot(p[0], p[1])
    tooth = R + 0.09 * np.clip(2.6 * np.cos(n * a), -1, 1)
    d = np.maximum(r - tooth, np.abs(p[2]) - 0.17) * 0.6
    d = np.maximum(d, R * 0.68 - r)
    sp = np.maximum(box(ring_of(p, 5, R * 0.42), R * 0.34, 0.07, 0.1), r - R)
    return U(d, sp, np.maximum(cyl(p, R * 0.28, 0.25), 0.1 - r))


def ingranaggi(p):
    p = rot(rot(p, "x", -0.5), "y", 0.4)
    return U(gear(at(p, -.42, .3), 18, 0.82), gear(rot(at(p, .82, -.52), "z", 0.12), 12, 0.55), gear(at(p, .75, .8, .1), 8, 0.36))


def vaso(p):
    p = rot(p, "x", -0.42); y = p[1]
    a = np.arctan2(p[2], p[0]) + 1.1 * y; r = np.hypot(p[0], p[2])
    R = 0.56 + 0.24 * np.sin(1.9 * y + 0.4) + 0.05 * np.cos(9 * a) + 0.012 * np.cos(70 * y)
    w = np.maximum(r - R, 0.09 - (R - r) if False else (R - 0.1) - r)
    d = np.maximum(w, np.abs(y) - 1.08) * 0.45
    return U(d, cyl(np.stack([p[0], p[2], y + 1.14]), 0.62, 0.05))


def nuvola(p):
    p = rot(p, "y", 0.3)
    d = ball(at(p, -.05, .42), .62)
    for x, y, z, r in [(-.72, .2, 0, .44), (.62, .25, .05, .5), (-.3, .08, -.35, .46), (.3, .05, -.35, .45), (1.02, .05, 0, .3), (-1.08, .03, 0, .28)]:
        d = smin(d, ball(at(p, x, y, z), r), 0.12)
    d = np.maximum(d, -(p[1] + 0.17))
    for i, x in enumerate((-.62, 0, .62)):
        d = U(d, cyl(np.stack([p[0] - x, p[2], p[1] + .72]), .05, .5), box(at(p, x, -1.16), .22, .13, .22))
    return d


def pinguino(p):
    p = rot(at(p, 0, -.05), "y", 0.42)
    b = smin(ell(at(p, 0, -.3), .68, .92, .6), ball(at(p, 0, .72), .44), .22)
    m = p.copy(); m[0] = np.abs(m[0])
    wing = ell(rot(at(m, .7, -.15, .02), "z", .32), .13, .62, .3)
    feet = ell(at(m, .32, -1.2, -.3), .28, .1, .4)
    beak = ell(at(p, 0, .66, -.5), .17, .09, .3)
    eye = ball(at(m, .17, .86, -.36), .07)
    return U(b, wing, feet, beak, eye)


def ipod(p):
    p = rot(rot(rot(p, "z", 0.16), "y", 0.5), "x", -0.12)
    b = box(p, .78, 1.28, .15, .1)
    b = np.maximum(b, -box(at(p, 0, .62, -.17), .58, .42, .06, .02))
    q = at(p, 0, -.5, -.15)
    b = np.maximum(b, -np.maximum(torus(q, .46, .025), -1))
    b = np.maximum(b, -torus(q, .17, .025))
    return b


def robot(p):
    p = rot(rot(p, "y", 0.45), "x", -0.1)
    m = p.copy(); m[0] = np.abs(m[0])
    head = box(at(p, 0, .38), .78, .56, .52, .16)
    head = np.maximum(head, -box(at(p, 0, .4, -.55), .6, .36, .12, .08))
    eye = U(ball(at(m, .26, .46, -.46), .13), box(at(p, 0, .2, -.45), .24, .035, .05, .02))
    ant = U(cyl(np.stack([p[0], p[2], p[1] - 1.08]), .035, .2), ball(at(p, 0, 1.32), .11))
    ear = cyl(np.stack([m[2], p[1] - .38, m[0] - .84]), .2, .09)
    body = box(at(p, 0, -.78), .56, .4, .38, .12)
    arm = box(rot(at(m, .74, -.74), "z", .22), .1, .36, .12, .08)
    neck = cyl(np.stack([p[0], p[2], p[1] + .28]), .16, .14)
    return U(head, eye, ant, ear, body, arm, neck)


def chip(p):
    p = rot(rot(rot(p, "z", 0.25), "y", 0.6), "x", -0.55)
    b = box(p, .86, .86, .1, .04)
    core = box(at(p, 0, 0, -.12), .46, .46, .08, .03)
    q = p.copy(); q[:2] = np.abs(q[:2])
    pins = [box(at(q, x, 1.0, .02), .05, .2, .035, .01) for x in (.12, .36, .6)] + [box(at(q, 1.0, x, .02), .2, .05, .035, .01) for x in (.12, .36, .6)]
    return U(b, core, *pins)


def seg(p, a, b, r):
    a = np.array(a, dtype=np.float32)[:, None]; b = np.array(b, dtype=np.float32)[:, None]
    pa, ba = p - a, b - a
    h = np.clip((pa * ba).sum(0) / (ba * ba).sum(0), 0, 1)
    return np.sqrt(((pa - ba * h) ** 2).sum(0)) - r


def rete(p):
    p = rot(rot(p, "y", 0.5), "x", -0.15)
    strati = [[(-1.1, y, 0) for y in (-.7, 0, .7)], [(0, y, 0) for y in (-1.05, -.35, .35, 1.05)], [(1.1, y, 0) for y in (-.45, .45)]]
    d = [ball(at(p, *n), .2) for s in strati for n in s]
    d += [seg(p, a, b, .026) for s, t in zip(strati, strati[1:]) for a in s for b in t]
    return U(*d)


def amo(p):
    p = rot(at(p, .1, .1), "y", 0.55)
    q = at(p, 0, -.55)
    curva = np.where(q[1] < 0, torus(q, .55, .1), 9)
    capo = np.sqrt((np.abs(q[0]) - .55) ** 2 + q[1] ** 2 + q[2] ** 2) - .1
    gambo = seg(p, (.55, -.55, 0), (.55, .95, 0), .1)
    occhio = torus(at(p, .55, 1.17), .17, .065)
    punta = seg(p, (-.55, -.55, 0), (-.55, -.1, 0), .1)
    barba = seg(p, (-.55, -.02, 0), (-.27, -.38, 0), .06)
    filo = seg(p, (.55, 1.3, 0), (.2, 2.4, 0), .03)
    return U(curva, capo, gambo, occhio, punta, barba, filo)


def blocchi(p):
    p = rot(rot(p, "y", 0.65), "x", -0.42)
    d = []
    for x, y, z in ((-.5, -.75, 0), (.5, -.75, 0), (0, 0, 0)):
        d.append(box(at(p, x, y, z), .47, .33, .47, .05))
        d += [cyl(np.stack([p[0] - x - i, p[2] - z - j, p[1] - y - .38]), .13, .07) for i in (-.22, .22) for j in (-.22, .22)]
    r = rot(at(p, .3, .95, -.05), "z", -.35)
    d.append(box(r, .47, .33, .47, .05))
    d += [cyl(np.stack([r[0] - i, r[2] - j, r[1] - .38]), .13, .07) for i in (-.22, .22) for j in (-.22, .22)]
    return U(*d)


def telefono(p):
    p = rot(rot(rot(p, "z", -0.22), "y", 0.5), "x", -0.12)
    q = at(p, -.22, -.08)
    corpo = np.maximum(box(q, .5, .98, .085, .1), -box(at(q, 0, 0, -.1), .42, .86, .04, .05))
    tasto = box(at(q, 0, -.55, -.07), .24, .09, .03, .03)
    c = at(p, .12, .25)
    onde = [np.maximum(torus(c, r, .045), np.abs(np.arctan2(c[1], c[0])) * r - .62 * r) for r in (.5, .78, 1.06)]
    spunta = U(seg(q, (-.2, .22, -.09), (-.05, .06, -.09), .05), seg(q, (-.05, .06, -.09), (.22, .42, -.09), .05))
    return U(corpo, tasto, spunta, *onde)


SCENE = dict(cavo=cavo, varco=varco, chiave=chiave, ingranaggi=ingranaggi, vaso=vaso, nuvola=nuvola, pinguino=pinguino, ipod=ipod,
             robot=robot, chip=chip, rete=rete, amo=amo, blocchi=blocchi, telefono=telefono)
ZOOM = dict(cavo=1.75, varco=1.5, chiave=1.55, ingranaggi=1.5, vaso=1.45, nuvola=1.5, pinguino=1.5, ipod=1.6,
            robot=1.55, chip=1.5, rete=1.5, amo=1.6, blocchi=1.6, telefono=1.45)


def march(f, w, h, zoom):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x = (x - w / 2) / (min(w, h) / 2) * zoom; y = -(y - h / 2) / (min(w, h) / 2) * zoom
    o = np.stack([x.ravel(), y.ravel(), np.full(w * h, -4, np.float32)])
    t = np.zeros(w * h, np.float32); live = np.arange(w * h); hit = np.zeros(w * h, bool)
    for _ in range(110):
        q = o[:, live].copy(); q[2] += t[live]
        d = f(q).astype(np.float32); t[live] += d * 0.9
        done = d < 0.002; hit[live[done]] = True
        live = live[~done & (t[live] < 9)]
        if not live.size: break
    i = np.where(hit)[0]; p = o[:, i].copy(); p[2] += t[i]; e = 0.004
    n = np.stack([f(at(p, *(-e * v))) - f(at(p, *(e * v))) for v in np.eye(3)])
    n /= np.linalg.norm(n, axis=0) + 1e-9
    dif = np.clip((n * L[:, None]).sum(0), 0, 1)
    sh = np.ones(i.size, np.float32); s = np.full(i.size, 0.05, np.float32)  # ombre portate
    for _ in range(28):
        d = f(p + n * 0.02 + L[:, None] * s); sh = np.minimum(sh, np.clip(9 * d / s, 0, 1)); s += np.clip(d, 0.03, 0.2)
    ao = np.clip(f(p + n * 0.14) / 0.14, 0, 1)
    lum = np.zeros(w * h, np.float32); dep = np.full(w * h, np.nan, np.float32)
    spec = np.clip((n * ((L + [0, 0, -1]) / np.linalg.norm(L + [0, 0, -1]))[:, None]).sum(0), 0, 1) ** 30
    lum[i] = np.clip(0.1 + 0.72 * dif * (0.25 + 0.75 * sh) * (0.5 + 0.5 * ao) + 0.12 * ao + 0.25 * spec * sh, 0.05, 0.9)
    dep[i] = t[i]
    return lum.reshape(h, w), dep.reshape(h, w), hit.reshape(h, w)


def engrave(lum, dep, hit, pitch, bend):
    """Linee più larghe dove c'è luce; la profondità le incurva sul volume."""
    h, w = lum.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    ph = (y + 0.22 * x + np.nan_to_num(dep) * bend) / pitch
    tri = np.abs((ph % 1) * 2 - 1)
    g = np.gradient(ph, axis=0)
    ink = np.where(hit, tri < np.clip(lum * 1.02, 0.08, 0.97), False)
    d = np.nan_to_num(dep, nan=9.0)
    edge = (np.abs(np.diff(d, axis=0, prepend=d[:1])) + np.abs(np.diff(d, axis=1, prepend=d[:, :1]))) > 0.12
    k = max(1, int(pitch // 7))
    for _ in range(k):
        edge = edge | np.roll(edge, 1, 0) | np.roll(edge, 1, 1)
    return ink | edge


def raggi(w, h, cx, cy, hit, pitch):
    """Raggiera di fondo, interrotta attorno all'oggetto."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x -= cx; y -= cy
    r = np.hypot(x, y) + 1e-6; a = np.arctan2(y, x); n = 180
    width = 0.10 + 0.20 * (0.5 + 0.5 * np.sin(a * 12 + np.sin(r / w * 9) * 1.6))
    ray = np.abs((a / (2 * np.pi) * n) % 1 - 0.5) * 2 < width
    dash = (np.sin(r / pitch * 0.8 + np.round(a / (2 * np.pi) * n) * 2.4) > -0.55)
    near = hit.copy()
    from PIL import ImageFilter
    im = Image.fromarray((near * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(pitch * 1.6))
    return ray & dash & (np.asarray(im) < 8) & (r > 0.1 * h)


def rosone(n):
    """Guilloche da banconota: curve pure, nessun oggetto 3D."""
    img = np.zeros((n, n), np.float32); t = np.linspace(0, 2 * np.pi, 60000)
    for k in range(12):
        f = k / 12
        for base, amp, m in ((.83, .13, 36), (.55, .16, 24), (.24, .15, 12)):
            r = base + amp * np.sin(m * t + 2 * np.pi * f) * (0.72 + 0.28 * np.cos(6 * t))
            X = (n / 2 + r * n / 2 * np.cos(t)).astype(int); Y = (n / 2 + r * n / 2 * np.sin(t)).astype(int)
            for dx in (0, 1, 2):
                for dy in (0, 1, 2): img[np.clip(Y + dy, 0, n - 1), np.clip(X + dx, 0, n - 1)] = 1
    return img


def save(mask, path, size):
    a = Image.fromarray((mask * 255).astype(np.uint8)).resize(size, Image.LANCZOS)
    out = Image.new("LA", size, 255); out.putalpha(a); out.convert("RGBA").save(path, lossless=False, quality=60, alpha_quality=70, method=6)


def make(job):
    name, folder = job
    if name == "eroe":
        w, h = 2400, 1500; lum, dep, hit = march(cavo_eroe, w // 2, h // 2, 1.62)
        dep = np.where(hit, dep, 9.0)
        big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.BILINEAR))
        lum, hit, dep = big(lum), big(hit) > 0.5, big(dep)
        m = engrave(lum, dep, hit, 15, 95) | raggi(w, h, w * .62, h * .5, hit, 15)
        save(m, f"{folder}/eroe.webp", (1800, 1125))
    elif name == "rosone":
        save(rosone(1500), f"{folder}/rosone.webp", (720, 720))
    elif name == "ritratto":
        im = Image.open("assets/img/avatar.png").convert("L").crop((20, 0, 501, 481)).resize((1500, 1500), Image.LANCZOS)
        lum = np.asarray(im, np.float32) / 255; lo, hi = np.percentile(lum, (3, 97)); lum = np.clip((lum - lo) / (hi - lo), 0, 1) ** 1.05
        hit = np.ones_like(lum, bool)
        save(engrave(lum, lum * -0.35, hit, 13, 14), f"{folder}/ritratto.webp", (750, 750))
    else:
        n = 1500; lum, dep, hit = march(SCENE[name], n, n, ZOOM[name])
        save(engrave(lum, dep, hit, 15, 95), f"{folder}/{name}.webp", (720, 720))
    return name


def cavo_eroe(p): return cavo(at(p * np.array([-1, 1, 1], dtype=np.float32)[:, None], -0.12, 0.0))


if __name__ == "__main__":
    folder = sys.argv[1]; names = sys.argv[2:] or [*SCENE, "rosone", "ritratto", "eroe"]
    with ProcessPoolExecutor(5) as ex:
        for n in ex.map(make, [(n, folder) for n in names]): print(n, flush=True)
