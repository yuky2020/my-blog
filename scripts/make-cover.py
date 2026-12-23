#!/usr/bin/env python3
"""Genera le cover degli articoli nei colori Dracula del tema (SVG -> PNG 1600x900).

Serve rsvg-convert; con --art serve anche ImageMagick. Font: Fira Sans Condensed e JetBrains Mono,
con DejaVu come riserva.

Uso:
    scripts/make-cover.py OUT.png "Titolo" [--kicker "Network Security · 03"] [--glyph shield]
    scripts/make-cover.py OUT.png "Titolo" --kicker "OpenSASE · 01" --art chiave --colour giallo

--art usa un disegno di static/art al posto del glifo.
"""
import argparse
import base64
import pathlib
import subprocess
import textwrap
from xml.sax.saxutils import escape

W, H = 1600, 900
BG, BG2 = "#1e1f29", "#282a36"
FG, MUTED = "#f8f8f2", "#a9b2d0"
COLOURS = {"ciano": "#8be9fd", "viola": "#bd93f9", "verde": "#50fa7b", "giallo": "#f1fa8c",
           "arancio": "#ffb86c", "rosa": "#ff79c6"}
ART = pathlib.Path(__file__).resolve().parent.parent / "static" / "art"

GLYPHS = {
    # Contorni semplici disegnati in un box 240x240, tracciati con l'accento.
    "shield": "M120 10 L220 50 V120 C220 180 175 220 120 235 C65 220 20 180 20 120 V50 Z",
    "lock": "M60 110 H180 V220 H60 Z M85 110 V75 C85 30 155 30 155 75 V110",
    "wall": "M20 40 H220 V200 H20 Z M20 93 H220 M20 146 H220 M90 40 V93 M160 40 V93"
            " M55 93 V146 M125 93 V146 M195 93 V146 M90 146 V200 M160 146 V200",
    "eye": "M10 120 C60 40 180 40 230 120 C180 200 60 200 10 120 Z M120 85 A35 35 0 1 0 120.1 85",
    "network": "M120 30 L40 120 L120 210 L200 120 Z M120 30 V210 M40 120 H200",
    "key": "M70 120 A45 45 0 1 0 70.1 120 M115 120 H230 M190 120 V160 M220 120 V150",
    # Cubo isometrico: silhouette esterna + i tre spigoli frontali.
    "cube": "M120 30 L210 80 L210 170 L120 220 L30 170 L30 80 Z"
            " M120 30 L120 130 M120 130 L210 80 M120 130 L30 80 M120 130 L120 220",
    # Linee di strato impilate (effetto layer di stampa).
    "layers": "M50 185 H190 M60 145 H180 M70 105 H170 M80 65 H160",
    # Nuvola stilizzata: silhouette a bolle (sicurezza cloud).
    "cloud": "M60 180 A44 44 0 0 1 66 97 A58 58 0 0 1 176 94 A42 42 0 0 1 188 180 Z",
    # Click wheel: anello esterno + bottone centrale.
    "wheel": "M120 10 A110 110 0 1 0 120 230 A110 110 0 1 0 120 10"
             " M120 82 A38 38 0 1 0 120 158 A38 38 0 1 0 120 82",
    # Disco rigido: piatto + perno + braccio della testina.
    "disc": "M120 15 A105 105 0 1 0 120 225 A105 105 0 1 0 120 15"
            " M104 120 A16 16 0 1 0 136 120 A16 16 0 1 0 104 120 M196 48 L142 108",
    # Batteria: corpo + polo + una cella.
    "battery": "M28 78 H198 V182 H28 Z M198 108 H222 V152 H198 M56 104 H92 V156 H56 Z",
    # Chip / memoria a stato solido: quadrato con i piedini.
    "chip": "M70 70 H170 V170 H70 Z M90 70 V42 M120 70 V42 M150 70 V42"
            " M90 170 V198 M120 170 V198 M150 170 V198"
            " M70 90 H42 M70 120 H42 M70 150 H42 M170 90 H198 M170 120 H198 M170 150 H198",
    # Nota musicale: testa + gambo + bandiera.
    "note": "M96 188 A26 26 0 1 0 148 188 A26 26 0 1 0 96 188"
            " M148 188 V52 L198 72 V100 L148 80",
}


def dots():
    out = []
    for y in range(60, H, 48):
        for x in range(900, W, 48):
            fade = (x - 900) / (W - 900)
            out.append(f'<circle cx="{x}" cy="{y}" r="2" fill="{MUTED}" opacity="{0.08 + 0.22 * fade:.2f}"/>')
    return "\n".join(out)


def picture(glyph, art, accent):
    if not art:
        return (f'<g transform="translate(1180 330) scale(1.3)" fill="none" stroke="{accent}" stroke-width="8" '
                f'stroke-linejoin="round" stroke-linecap="round"><path d="{GLYPHS[glyph]}"/></g>')
    png = subprocess.run(["magick", str(ART / f"{art}.webp"), "-fill", accent, "-colorize", "100", "png:-"],
                         capture_output=True, check=True).stdout
    # Il cavo e il disegno grande della home escono dal bordo destro; gli altri stanno dentro.
    x, y, w, h = {"eroe": (820, 0, 1440, 900), "cavo": (920, 110, 680, 680)}.get(art, (900, 120, 660, 660))
    flip = f' transform="translate({2 * x + w} 0) scale(-1 1)"' if art == "cavo" else ""
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}"{flip} '
            f'href="data:image/png;base64,{base64.b64encode(png).decode()}"/>')


def svg(title, kicker, glyph, wrap=24, art=None, accent=COLOURS["ciano"]):
    lines = textwrap.wrap(title, wrap)[:4]
    size = 108 if len(lines) <= 3 else 92
    y0 = 480 - (len(lines) - 1) * size * 0.5
    tspans = "".join(
        f'<tspan x="120" y="{y0 + i * size * 1.08:.0f}">{escape(l)}</tspan>' for i, l in enumerate(lines)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{BG2}"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#g)"/>
{"" if art else dots()}
{picture(glyph, art, accent)}
<rect x="120" y="150" width="90" height="8" fill="{accent}"/>
<text x="120" y="215" fill="{MUTED}" font-family="JetBrains Mono, DejaVu Sans Mono, monospace" font-size="30"
      letter-spacing="4">{escape(kicker.upper())}</text>
<text fill="{FG}" font-family="Fira Sans Condensed, DejaVu Sans Condensed, sans-serif" font-weight="300" font-size="{size}">{tspans}</text>
<text x="120" y="800" fill="{MUTED}" font-family="JetBrains Mono, DejaVu Sans Mono, monospace" font-size="26">matteobianchi.eu</text>
</svg>"""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("title")
    p.add_argument("--kicker", default="Network Security")
    p.add_argument("--glyph", default="shield", choices=GLYPHS)
    p.add_argument("--art", choices=sorted(f.stem for f in ART.glob("*.webp")), help="disegno al posto del glifo")
    p.add_argument("--colour", default="ciano", choices=COLOURS)
    p.add_argument("--wrap", type=int, default=24, help="caratteri per riga; ridurre se il titolo tocca l'icona")
    a = p.parse_args()
    subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), "-o", a.out],
                   input=svg(a.title, a.kicker, a.glyph, a.wrap, a.art, COLOURS[a.colour]).encode(), check=True)


if __name__ == "__main__":
    main()
