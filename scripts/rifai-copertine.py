#!/usr/bin/env python3
"""Rifà le copertine degli articoli che non hanno ancora quella al neon (1200x675).

Uso, dalla radice del repo: scripts/rifai-copertine.py [--en] [slug ...]
Con --en crea cover-en.jpg, con il titolo di index.en.md, dove manca.
Serie, numero e disegno arrivano da data/serie.yaml e data/capitoli.yaml.
"""
import importlib.util
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
POST = ROOT / "content" / "post"
spec = importlib.util.spec_from_file_location("make_cover", ROOT / "scripts" / "make-cover.py")
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)
NOMI = {v: k for k, v in mc.COLOURS.items()}
FOTO = {"anne2promod"}  # hanno una foto vera

EN = "--en" in sys.argv
SERIE = {}
for r in (ROOT / "data/serie.yaml").read_text().splitlines():
    if r.startswith("- {"):
        f = dict(re.findall(r'(\w+): "?([^",}]+?)"?(?=[,}]| })', r))
        nome = re.search(r'titolo_en: "([^"]+)"', r)[1] if EN else f["titolo"]
        SERIE[f["slug"]] = (nome, f["disegno"], NOMI[f["colore"]])
SERIE["opensase-la-serie"] = ("OpenSASE", "varco", "ciano")
CAP, s = {}, None
for r in (ROOT / "data/capitoli.yaml").read_text().splitlines():
    if r and r[0] not in " #":
        s, n = r.rstrip(":"), 0
    elif r.startswith("  - "):
        n += 1
        CAP[r[4:].strip()] = (s, n)

# Fuori dalle serie numerate il disegno segue l'argomento. Vince la prima regola che combacia.
TEMI = [("arp|spoof|poison|relay|hijack|kaminsky|rogue|evil|rebinding|hopping|slowloris|rapid-reset|tunneling|kill-chain", "amo", "rosa"),
        ("tls|cert|ssh|dane|dnssec|kerberos|pki|macsec|hsts|snmp|srtp|ntp|spf|wpa|ikev2|0rtt|rpki|hello", "chiave", "giallo"),
        ("firewall|egress|nac|8021x|segment|knocking|waf|filter|policing|tacacs|rate-limit|zero-trust|mesh-arch", "varco", "viola"),
        ("cloud|kubernetes|container|cni|serverless|edge|sase|sd-wan|naas", "nuvola", "ciano"),
        ("autom|api-driven|intent|aiops|nfv|vnf|lifecycle|future|observab|siem|zeek|suricata|netflow|wireshark|homelab|ebpf", "ingranaggi", "arancio"),
        ("sdn|openflow|onos|opendaylight|aci|nsx|quantum|slicing|bgp|route|vxlan|ospf|ddos|honeypot|threat", "rete", "viola"),
        ("", "cavo", "ciano")]


def fm(testo, campo):
    m = re.search(rf"^{campo}: *(.+)$", testo, re.M)
    return m[1].strip().strip("\"'") if m else ""


def lavoro(slug):
    t = (POST / slug / ("index.en.md" if EN else "index.md")).read_text()
    titolo = fm(t, "title").replace("—", "-")
    titolo = re.sub(r"^A Deep Dive into (the )?", "", titolo)
    m = re.match(r"(.+): An Introduction to (.+)$", titolo)
    titolo = m[2] if m else titolo
    if len(titolo) > 62 and ": " in titolo:
        titolo = titolo.split(": ")[0]
    if slug in SERIE:
        nome, art, colore = SERIE[slug]
        kicker, titolo = nome, titolo if slug == "network-security-roadmap" else ("The series" if EN else "La serie")
    elif slug in CAP:
        serie, n = CAP[slug]
        nome, art, colore = SERIE[serie]
        kicker = f"{nome} · {n:02}"
        if serie == "opensase-la-serie":
            art, colore = [("varco", "viola"), ("chiave", "giallo"), ("nuvola", "ciano"), ("ingranaggi", "arancio"), ("cavo", "verde"), ("rosone", "rosa")][n % 6]
    else:
        art, colore = next((a, c) for r, a, c in TEMI if re.search(r, slug))
        kicker = "Network Security" if "network-security-roadmap" in t else "Networking"
    return slug, titolo, kicker, art, colore


def misura(p):
    return struct.unpack(">II", p.read_bytes()[16:24]) if p.exists() else None


def fai(j):
    slug, titolo, kicker, art, colore = j
    if EN:
        with tempfile.TemporaryDirectory() as d:
            (png := pathlib.Path(d) / slug / "c.png").parent.mkdir()
            mc.cover(png, titolo, kicker, art=art, colour=colore)
            subprocess.run(["magick", str(png), "-quality", "82", str(POST / slug / "cover-en.jpg")], check=True)
        return slug
    mc.cover(POST / slug / "cover.png", titolo, kicker, art=art, colour=colore)
    p = POST / slug / "index.md"
    t = p.read_text()
    if fm(t, "image") != "cover.png":  # segnaposto grigi, o nessuna immagine
        t = re.sub(r"^image:.*\n", "", t, count=1, flags=re.M)
        p.write_text(re.sub(r"\A---\n(.*?)\n---\n", lambda m: f'---\n{m[1]}\nimage: "cover.png"\n---\n', t, count=1, flags=re.S))
    return slug


if __name__ == "__main__":
    slugs = [a for a in sys.argv[1:] if a != "--en"]
    if EN:
        slugs = slugs or sorted(p.parent.name for p in POST.glob("*/index.en.md") if p.parent.name not in FOTO
                                and re.search(r'^image: "?cover', p.read_text(), re.M) and not (p.parent / "cover-en.jpg").exists())
    slugs = slugs or [] if EN else slugs or sorted(d.name for d in POST.iterdir() if (d / "index.md").exists() and d.name not in FOTO
                                   and fm((d / "index.md").read_text(), "title") and misura(d / "cover.png") != (mc.W, mc.H))
    with ProcessPoolExecutor(6) as ex:
        print(len(list(ex.map(fai, map(lavoro, slugs)))), "copertine")
