#!/usr/bin/env python3
"""Genera gli oggetti 3D dei diagrammi (static/ico/*.webp), a colori e con sfondo trasparente.

Un oggetto è una lista di parti (distanza, colore). assets/js/diagrammi.js li abbina ai nodi.

Uso: scripts/make-icons.py CARTELLA [nome ...]      (servono numpy e Pillow)
"""
import importlib.util
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

_s = importlib.util.spec_from_file_location("art", pathlib.Path(__file__).with_name("make-art.py"))
art = importlib.util.module_from_spec(_s); _s.loader.exec_module(art)
rot, at, ball, ell, cyl, box, torus, U, L = art.rot, art.at, art.ball, art.ell, art.cyl, art.box, art.torus, art.U, art.L

BIANCO, GRIGIO, ACCIAIO, SCURO, NERO = "#f4f5fb", "#b4bad6", "#7f88b0", "#4b5073", "#262838"
CIANO, VIOLA, ROSA, VERDE, GIALLO, ARANCIO = "#5fd6f2", "#a77bf3", "#ff6fbf", "#3fdc74", "#f2dd6b", "#ffab57"


def vista(p, x=-.36, y=.55): return rot(rot(p, "x", -x), "y", y)
def su(p): return np.stack([p[0], p[2], p[1]])            # cilindri in piedi
def cv(p, r, h, e=.03): return cyl(su(p), r, h, e)
def lastra(p, d2, t, e=.04):                                # forma 2D con spessore
    q = np.stack([d2 + e, np.abs(p[2]) - t + e])
    return np.minimum(q.max(0), 0) + np.hypot(*np.maximum(q, 0)) - e
def segmento(p, a, b, r):
    a, b = np.array(a, np.float32)[:, None], np.array(b, np.float32)[:, None]
    t = np.clip(((p - a) * (b - a)).sum(0) / ((b - a) ** 2).sum(), 0, 1)
    return np.sqrt(((p - a - (b - a) * t) ** 2).sum(0)) - r
def sagoma(p, k=1.):
    x, y = np.abs(p[0]) / k, p[1] / k
    return np.maximum(y - .85, np.where(y > .15, x - .76, np.hypot(x + .55, y - .15) - 1.31)) * k * .9
def foglio(p, w=.66, h=.9): return box(p, w, h, .05, .03)
def righe(p, ys, z=-.06, x=0, w=.4): return U(*[box(at(p, x, y, z), w, .045, .02, .015) for y in ys])
def spunta(p, k=1., r=.09): return U(segmento(p, (-.38 * k, 0, 0), (-.1 * k, -.3 * k, 0), r), segmento(p, (-.1 * k, -.3 * k, 0), (.42 * k, .34 * k, 0), r))


def server(p):
    p = vista(p); o = []
    for i, y in enumerate((.66, 0, -.66)):
        q = at(p, 0, y)
        o += [(box(q, .82, .29, .62, .06), SCURO), (box(at(q, 0, 0, -.62), .74, .21, .03, .02), NERO),
              (U(*[box(at(q, x, 0, -.655), .035, .12, .02, .01) for x in (.1, .24, .38, .52)]), ACCIAIO),
              (ball(at(q, -.56, 0, -.65), .065), VERDE), (ball(at(q, -.36, 0, -.65), .065), CIANO if i else GIALLO)]
    return o
def utente(p):
    p = vista(p, -.12, .35)
    b = np.maximum(ell(at(p, 0, -1.05), .88, .98, .6), -(p[1] + 1.05))
    return [(ball(at(p, 0, .5), .48), "#f3c9a5"), (b, CIANO), (np.maximum(ball(at(p, 0, .56, .07), .52), -(p[1] - .62 + .5 * p[2])), SCURO)]
def attaccante(p):
    p = vista(p, -.12, .35)
    b = np.maximum(ell(at(p, 0, -1.05), .95, 1.05, .65), -(p[1] + 1.05))
    h = np.maximum(ell(at(p, 0, .42, .05), .6, .74, .6), -ell(at(p, 0, .36, -.55), .4, .5, .42))
    return [(U(b, h), "#565b86"), (ell(at(p, 0, .36, -.05), .42, .5, .36), NERO),
            (U(ell(at(p, -.16, .42, -.42), .1, .05, .05), ell(at(p, .16, .42, -.42), .1, .05, .05)), ROSA)]
def portatile(p):
    p = vista(p, -.42, .5); s = rot(at(p, 0, .3, .62), "x", -.2)
    return [(box(at(p, 0, -.6, 0), 1.12, .06, .76, .05), GRIGIO), (box(at(p, 0, -.535, .12), .92, .015, .36, .01), SCURO),
            (box(at(p, 0, -.535, -.5), .3, .015, .16, .01), ACCIAIO), (box(s, 1.12, .82, .05, .04), SCURO),
            (box(at(s, 0, 0, -.05), 1.0, .7, .02, .01), CIANO), (U(*[box(at(s, x, y, -.075), w, .05, .01, .005) for x, y, w in ((-.45, .4, .35), (-.2, .15, .6), (-.4, -.1, .4))]), BIANCO)]
def telefono(p):
    p = rot(vista(p, -.25, .5), "z", .1)
    return [(box(p, .62, 1.18, .1, .09), SCURO), (box(at(p, 0, .02, -.1), .54, 1.0, .02, .01), VIOLA),
            (U(*[box(at(p, x, y, -.12), .12, .12, .02, .015) for x in (-.32, 0, .32) for y in (.62, .26)]), BIANCO), (box(at(p, 0, -.75, -.12), .3, .05, .02, .01), BIANCO)]
def nuvola(p):
    p = rot(p, "y", .3); d = ball(at(p, -.05, .22), .68)
    for x, y, z, r in [(-.72, -.05, 0, .48), (.66, 0, .05, .54), (-.3, -.15, -.35, .5), (.3, -.18, -.35, .5), (1.06, -.24, 0, .32), (-1.1, -.24, 0, .3)]:
        d = art.smin(d, ball(at(p, x, y, z), r), .12)
    return [(np.maximum(d, -(p[1] + .48)), "#dfe9fb")]
def globo(p):
    p = rot(rot(p, "x", -.3), "z", .25); q = rot(p, "y", .4)
    m = U(*[torus(rot(q, "y", a), 1.0, .035) for a in (0, .79, 1.57, 2.36)], *[torus(su(at(p, 0, y)), np.sqrt(1 - y * y), .035) for y in (-.6, 0, .6)])
    return [(ball(p, .985), "#3f8fd8"), (m, BIANCO)]
def database(p):
    p = vista(p, -.42, 0)
    return [(U(*[cv(at(p, 0, y), .86, .25, .07) for y in (.62, 0, -.62)]), VIOLA), (cv(p, .8, .8), SCURO),
            (U(*[ball(at(p, .5, y, -.68), .07) for y in (.62, 0, -.62)]), VERDE)]
def chiave(p): return [(art.chiave(p), GIALLO)]
def lucchetto(p):
    p = vista(p, -.25, .45); a = at(p, 0, .3); arco = np.where(a[1] > 0, torus(a, .46, .12), np.hypot(np.hypot(np.abs(a[0]) - .46, np.maximum(-a[1] - .3, 0)), a[2]) - .12)
    return [(arco, GRIGIO), (box(at(p, 0, -.48), .8, .62, .34, .1), GIALLO), (U(ball(at(p, 0, -.38, -.34), .15), box(at(p, 0, -.62, -.34), .06, .2, .05, .02)), SCURO)]
def muro(p):
    p = vista(p, -.32, .5); o = [];
    for i, y in enumerate((-.75, -.25, .25, .75)):
        for x in ((-.72, 0, .72) if i % 2 else (-.9, -.36, .36, .9)):
            w = .34 if i % 2 or abs(x) < .5 else .16
            o.append(box(at(p, x, y), w, .225, .26, .05))
    return [(U(*o), ARANCIO), (box(p, 1.02, .94, .2, .02), GRIGIO)]
def router(p):
    p = vista(p, -.42, .5)
    return [(box(at(p, 0, -.5), 1.12, .22, .66, .08), BIANCO), (U(*[segmento(p, (x, -.3, .5), (x * 1.18, .95, .5), .07) for x in (-.8, 0, .8)]), SCURO),
            (U(*[ball(at(p, x, -.5, -.66), .06) for x in (-.7, -.45, -.2)]), VERDE), (box(at(p, .55, -.5, -.66), .3, .06, .02, .01), ACCIAIO)]
def switch(p):
    p = vista(p, -.5, .5)
    return [(box(p, 1.2, .3, .62, .06), SCURO), (U(*[box(at(p, x, .02, -.62), .105, .11, .04, .02) for x in (-.9, -.62, -.34, -.06, .22, .5)]), CIANO),
            (U(*[ball(at(p, x, .02, -.63), .06) for x in (.8, 1.0)]), VERDE)]
def documento(p):
    p = vista(p, -.2, .5)
    return [(foglio(p, .74, 1.02), BIANCO), (righe(p, (.3, .05, -.2, -.45, -.7), w=.5), ACCIAIO), (box(at(p, -.2, .65, -.06), .3, .09, .02, .015), CIANO)]
def regole(p):
    p = vista(p, -.2, .5); o = [(box(p, .8, 1.05, .08, .06), VIOLA), (box(at(p, 0, -.05, -.08), .68, .88, .03, .02), BIANCO), (box(at(p, 0, .95, -.1), .3, .12, .07, .04), ACCIAIO)]
    for y in (.45, 0, -.45): o += [(spunta(at(p, -.4, y, -.13), .4, .05), "#24b95a"), (box(at(p, .2, y, -.12), .34, .05, .02, .01), ACCIAIO)]
    return o
def certificato(p):
    p = vista(p, -.2, .45); s = at(p, .45, -.5, -.1)
    return [(box(p, 1.1, .8, .05, .03), "#fff6dd"), (righe(p, (.42,), w=.6), VIOLA), (righe(p, (.15, -.08), w=.8), GRIGIO), (righe(p, (-.32,), x=-.4, w=.4), GRIGIO),
            (cyl(s, .26, .06), ARANCIO), (cyl(at(s, z=-.05), .15, .05), GIALLO), (U(box(rot(at(s, -.12, -.36), "z", -.3), .09, .26, .03, .01), box(rot(at(s, .12, -.36), "z", .3), .09, .26, .03, .01)), ARANCIO)]
def scudo(p):
    p = vista(p, -.15, .5)
    return [(lastra(p, sagoma(p, 1.12), .15, .08), GRIGIO), (lastra(at(p, z=-.1), sagoma(p, .92), .12, .05), VERDE), (spunta(at(p, -.02, .05, -.24), 1., .09), BIANCO)]
def ingranaggi(p):
    p = vista(p, -.4, .4)
    return [(art.gear(at(p, -.38, .22), 12, .86), CIANO), (art.gear(at(p, .82, -.62), 8, .5), ARANCIO)]
def browser(p):
    p = vista(p, -.2, .45)
    return [(box(p, 1.2, .9, .08, .06), BIANCO), (box(at(p, 0, .7, -.06), 1.2, .2, .06, .04), SCURO), (ball(at(p, -1.0, .7, -.12), .065), ROSA), (ball(at(p, -.8, .7, -.12), .065), GIALLO), (ball(at(p, -.6, .7, -.12), .065), VERDE),
            (box(at(p, -.55, -.1, -.09), .45, .42, .03, .02), CIANO), (U(*[box(at(p, .55, y, -.09), .42, .05, .02, .01) for y in (.2, -.04, -.28, -.52)]), GRIGIO)]
def terminale(p):
    p = vista(p, -.2, .45)
    return [(box(p, 1.2, .9, .08, .06), NERO), (box(at(p, 0, .74, -.05), 1.2, .16, .06, .04), ACCIAIO), (U(segmento(p, (-.9, .3, -.1), (-.6, .08, -.1), .055), segmento(p, (-.6, .08, -.1), (-.9, -.14, -.1), .055)), VERDE),
            (box(at(p, -.1, -.14, -.1), .28, .05, .03, .01), VERDE), (box(at(p, -.3, -.5, -.1), .6, .05, .03, .01), VIOLA)]
def bug(p):
    p = rot(rot(p, "x", .95), "y", .5); m = p.copy(); m[0] = np.abs(m[0])
    q = rot(p, "x", 0)
    z = U(*[segmento(m, (.4, -.1, z), (1.05, -.3, z * 1.5), .06) for z in (-.45, 0, .45)], segmento(m, (.15, .1, -.95), (.4, .3, -1.35), .045))
    return [(ell(p, .68, .5, .86), ROSA), (ell(at(p, 0, -.02, -.8), .4, .32, .34), NERO), (z, NERO), (box(at(p, 0, .3, .1), .03, .24, .8, .01), NERO),
            (U(ball(at(m, .32, .36, -.25), .15), ball(at(m, .36, .32, .3), .15)), NERO)]
def posta(p):
    p = vista(p, -.2, .45); a = np.abs(p[0])
    return [(box(p, 1.12, .76, .1, .06), BIANCO), (U(*[segmento(p, (s * 1.02, .66, -.1), (0, -.1, -.13), .05) for s in (-1, 1)]), CIANO), (U(*[segmento(p, (s * 1.02, -.66, -.09), (s * .35, .1, -.1), .03) for s in (-1, 1)]), GRIGIO)]
def pacchetto(p):
    p = vista(p, -.55, .72)
    return [(box(p, .84, .74, .84, .05), "#d9a066"), (U(box(p, .16, .755, .855, .02)), "#f3d9a8"), (box(at(p, .42, -.35, -.85), .24, .17, .02, .01), BIANCO)]
def lente(p):
    p = rot(vista(p, -.2, .35), "z", .75); q = at(p, 0, .35)
    return [(torus(q, .68, .12), SCURO), (cyl(q, .66, .04), "#bdefff"), (cv(at(p, 0, -.88), .13, .46, .06), ARANCIO), (cv(at(p, 0, -.42), .09, .1), GRIGIO)]
def allarme(p):
    p = vista(p, -.25, .3); r = np.hypot(p[0], p[2]); y = p[1]
    R = .5 + .42 * np.clip(-y / .75, 0, 1) ** 2.2
    d = np.maximum(np.maximum(r - R, -(y + .72)) * .6, np.where(y > .25, ball(at(p, 0, .25), .5), -1) * .8)
    return [(d, GIALLO), (cv(at(p, 0, -.74), .95, .07, .05), ARANCIO), (ball(at(p, 0, -.92), .2), ARANCIO), (torus(at(p, 0, .88), .14, .055), ARANCIO)]
def container(p):
    p = vista(p, -.45, .62); o = []
    for (x, y, z), c in zip(((-.02, -.5, 0), (-.02, .42, 0)), (CIANO, ARANCIO)):
        q = at(p, x, y, z); c1 = np.cos(q[0] * 26) * .02
        o += [((box(q, 1.12, .42, .5, .03) + c1 * (np.abs(q[0]) < 1.05)) * .8, c), (U(*[box(at(q, sx * 1.1, 0, sz * .48), .06, .45, .06, .02) for sx in (-1, 1) for sz in (-1, 1)]), SCURO)]
    return o
def orologio(p):
    p = vista(p, -.15, .4)
    return [(cyl(p, 1.05, .16, .08), VIOLA), (cyl(at(p, z=-.1), .88, .1), BIANCO), (U(segmento(p, (0, 0, -.24), (0, .58, -.24), .055), segmento(p, (0, 0, -.24), (.4, -.2, -.24), .055)), NERO),
            (U(*[ball(at(p, .7 * np.cos(a), .7 * np.sin(a), -.2), .055) for a in np.arange(0, 6.2, np.pi / 2)]), ACCIAIO)]
def ok(p):
    p = vista(p, -.15, .4)
    return [(cyl(p, 1.02, .18, .1), VERDE), (spunta(at(p, -.02, 0, -.2), 1.35, .12), BIANCO)]
def stop(p):
    p = vista(p, -.15, .4); a = np.arctan2(p[1], p[0]); s = np.pi / 4; k = np.hypot(p[0], p[1]) * np.cos((a % s) - s / 2)
    return [(lastra(p, k - 1.0, .16, .06), BIANCO), (lastra(at(p, z=-.06), k - .88, .15, .05), ROSA), (box(at(p, z=-.22), .56, .15, .05, .03), BIANCO)]
def disco(p):
    p = vista(p, -.55, .5); q = su(at(p, 0, .16))
    return [(box(p, .86, .16, 1.1, .06), ACCIAIO), (cyl(at(q, 0, .15), .68, .03), BIANCO), (cyl(at(q, 0, .15), .2, .07), SCURO), (U(segmento(p, (.62, .26, -.85), (.2, .26, -.1), .06), cyl(at(q, .62, -.85), .16, .1)), ARANCIO)]


SCENE = {k: v for k, v in list(globals().items()) if callable(v) and v.__module__ == __name__ and v.__code__.co_argcount == 1 and k not in ("su",)}
ZOOM = dict(utente=1.35, attaccante=1.4, chiave=1.55, globo=1.2, scudo=1.25, telefono=1.35, orologio=1.25, ok=1.2, stop=1.25, database=1.3, lente=1.45)


def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def render(name, n=504):
    parti = SCENE[name]; zoom = ZOOM.get(name, 1.5)
    f = lambda p: U(*[d for d, _ in parti(p)])
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (x - n / 2) / (n / 2) * zoom; y = -(y - n / 2) / (n / 2) * zoom
    o = np.stack([x.ravel(), y.ravel(), np.full(n * n, -4, np.float32)])
    t = np.zeros(n * n, np.float32); live = np.arange(n * n); hit = np.zeros(n * n, bool)
    for _ in range(120):
        q = o[:, live].copy(); q[2] += t[live]; d = f(q).astype(np.float32); t[live] += d * .85
        done = d < .002; hit[live[done]] = True; live = live[~done & (t[live] < 8)]
        if not live.size: break
    i = np.where(hit)[0]; p = o[:, i].copy(); p[2] += t[i]; e = .005
    N = np.stack([f(at(p, *(-e * v))) - f(at(p, *(e * v))) for v in np.eye(3)]); N /= np.linalg.norm(N, axis=0) + 1e-9
    pezzi = parti(p); col = np.stack([rgb(c) for _, c in pezzi])[np.argmin(np.stack([d for d, _ in pezzi]), 0)]
    dif = np.clip((N * L[:, None]).sum(0), 0, 1); sh = np.ones(i.size, np.float32); s = np.full(i.size, .05, np.float32)
    for _ in range(26):
        d = f(p + N * .02 + L[:, None] * s); sh = np.minimum(sh, np.clip(9 * d / s, 0, 1)); s += np.clip(d, .03, .2)
    ao = np.clip(f(p + N * .16) / .16, 0, 1)
    H = L + [0, 0, -1]; H /= np.linalg.norm(H); spec = np.clip((N * H[:, None]).sum(0), 0, 1) ** 40
    bordo = np.clip(1 + N[2], 0, 1) ** 3                     # controluce freddo sui profili
    luce = (.52 + .16 * np.clip(N[1], 0, 1)) * (.45 + .55 * ao) + .72 * dif * sh
    c = col * luce[:, None] + .35 * (spec * sh)[:, None] + .16 * bordo[:, None] * rgb(CIANO)
    img = np.zeros((n * n, 4), np.float32); img[i, :3] = np.clip(c, 0, 1); img[i, 3] = 1
    return Image.fromarray((img.reshape(n, n, 4) * 255).astype(np.uint8))


def riduci(im, m):                                            # alfa premoltiplicata: niente aloni scuri
    a = np.asarray(im, np.float32) / 255; a[..., :3] *= a[..., 3:]
    k = im.size[0] // m; a = a.reshape(m, k, m, k, 4).mean((1, 3)); a[..., :3] /= np.maximum(a[..., 3:], 1e-6)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def make(job):
    name, folder = job
    riduci(render(name), 168).save(f"{folder}/{name}.webp", quality=88, method=6)
    return name


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(12) as ex:
        for n in ex.map(make, [(n, folder) for n in (sys.argv[2:] or SCENE)]): print(n, end=" ", flush=True)
