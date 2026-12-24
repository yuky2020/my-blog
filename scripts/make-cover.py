#!/usr/bin/env python3
"""Genera le copertine degli articoli: la città al neon del sito, il titolo e un disegno (PNG 1200x675).

Serve rsvg-convert; con --art serve anche ImageMagick. Font: JetBrains Mono, con DejaVu come riserva.

Uso:
    scripts/make-cover.py OUT.png "Titolo" [--kicker "Network Security · 03"] [--glyph shield]
    scripts/make-cover.py OUT.png "Titolo" --kicker "Zero Trust · 01" --art varco --colour viola

--art usa un disegno di static/art al posto del glifo. Lo sfondo cambia da solo in base al nome del file.
"""
import argparse
import base64
import pathlib
import shutil
import subprocess
import textwrap
import zlib
from xml.sax.saxutils import escape

W, H = 1200, 675
NIGHT, FG = "#0b0c14", "#f8f8f2"
COLOURS = {"ciano": "#8be9fd", "viola": "#bd93f9", "verde": "#50fa7b", "giallo": "#f1fa8c",
           "arancio": "#ffb86c", "rosa": "#ff79c6"}
HERE = pathlib.Path(__file__).resolve().parent
ART = HERE.parent / "static" / "art"
MONO = "JetBrains Mono, DejaVu Sans Mono, monospace"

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


def uri(data, kind):
    return f"data:image/{kind};base64,{base64.b64encode(data).decode()}"


def picture(glyph, art, accent):
    if not art:
        d = GLYPHS[glyph]
        stroke = 'fill="none" stroke-linejoin="round" stroke-linecap="round"'
        return (f'<g transform="translate(850 200) scale(1.15)" {stroke}>'
                f'<path d="{d}" stroke="{NIGHT}" stroke-width="42" opacity=".75" filter="url(#ombra)"/>'
                f'<path d="{d}" stroke="{accent}" stroke-width="16" opacity=".55" filter="url(#alone)"/>'
                f'<path d="{d}" stroke="{accent}" stroke-width="8"/>'
                f'<path d="{d}" stroke="#fff" stroke-width="2.5" opacity=".8"/></g>')
    png = subprocess.run(["magick", str(ART / f"{art}.webp"), "-resize", "430x430", "-fill", accent, "-colorize", "100",
                          "png:-"], capture_output=True, check=True).stdout
    flip = ' transform="translate(1950 0) scale(-1 1)"' if art == "cavo" else ""
    img = f'<image x="760" y="130" width="430" height="430"{flip} href="{uri(png, "png")}"'
    return f'{img} filter="url(#buio)"/>{img}/>'


def svg(title, kicker, glyph, wrap=16, art=None, accent=COLOURS["ciano"], seed=0):
    lines = textwrap.wrap(title, wrap, break_long_words=False)
    size = 66
    while len(lines) > 5 or max(map(len, lines)) * size * 0.6 > 700:
        size -= 4
        lines = textwrap.wrap(title, int(700 / (size * 0.6)), break_long_words=False)
        if size < 38:
            break
    tspans = "".join(f'<tspan x="66" y="{128 + size + i * size * 1.24:.0f}">{escape(l)}</tspan>' for i, l in enumerate(lines))
    back = (HERE / "copertina" / f"citta-{seed % 5 + 1}.jpg").read_bytes()
    hue = {"ciano": 0, "viola": -20, "verde": -45, "giallo": -60, "arancio": 25, "rosa": 12}
    turn = next(hue[k] for k, v in COLOURS.items() if v == accent)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<linearGradient id="g"><stop offset=".2" stop-color="{NIGHT}"/><stop offset=".62" stop-color="{NIGHT}" stop-opacity=".72"/>
<stop offset="1" stop-color="{NIGHT}" stop-opacity=".2"/></linearGradient>
<filter id="tinta"><feColorMatrix type="hueRotate" values="{turn}"/></filter>
<filter id="alone" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="ombra" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>
<filter id="buio" x="-20%" y="-20%" width="140%" height="140%">
<feColorMatrix values="0 0 0 0 .043  0 0 0 0 .047  0 0 0 0 .078  0 0 0 1 0"/><feGaussianBlur stdDeviation="9"/>
<feComponentTransfer><feFuncA type="linear" slope="3.2"/></feComponentTransfer></filter>
</defs>
<rect width="{W}" height="{H}" fill="{NIGHT}"/>
<image width="{W}" height="{H}" href="{uri(back, "jpeg")}" filter="url(#tinta)"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
{picture(glyph, art, accent)}
<g font-family="{MONO}" font-weight="800">
<text x="70" y="94" fill="{accent}" font-size="30">{escape(kicker)}</text>
<text fill="{FG}" font-size="{size}">{tspans}</text>
<text x="70" y="{H - 54}" fill="{accent}" font-size="26">matteobianchi.eu</text>
</g></svg>"""


def cover(out, title, kicker="Network Security", glyph="shield", wrap=16, art=None, colour="ciano"):
    seed = zlib.crc32(pathlib.Path(out).resolve().parent.name.encode())
    subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), "-o", str(out)],
                   input=svg(title, kicker, glyph, wrap, art, COLOURS[colour], seed).encode(), check=True)
    if shutil.which("magick"):  # stessa immagine, un quarto del peso
        subprocess.run(["magick", str(out), "-strip", "-colors", "255", f"PNG8:{out}"], check=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("title")
    p.add_argument("--kicker", default="Network Security")
    p.add_argument("--glyph", default="shield", choices=GLYPHS)
    p.add_argument("--art", choices=sorted(f.stem for f in ART.glob("*.webp")), help="disegno al posto del glifo")
    p.add_argument("--colour", default="ciano", choices=COLOURS)
    p.add_argument("--wrap", type=int, default=16, help="caratteri per riga")
    a = p.parse_args()
    cover(a.out, a.title, a.kicker, a.glyph, a.wrap, a.art, a.colour)


if __name__ == "__main__":
    main()
