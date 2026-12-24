---
title: "A coffee-stained QR code still reads fine"
description: "A code torn at one corner still works, because the missing letters get recalculated. All it takes is running a curve through a few points."
slug: "succede-inquadri-un-qr"
date: 2026-12-24T11:22:00+01:00
lastmod: 2026-12-24T11:22:00+01:00
categories:
    - Software
tags:
    - "QR code"
    - "Error Correction"
    - "Python"
keywords:
    - "QR code"
    - "Reed-Solomon"
    - "error correction"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "QR Code: error correction"
    description: "The explanation from DENSO WAVE, which invented the QR code."
    website: https://www.qrcode.com/en/about/error_correction.html
---

## The problem: paper gets dirty

A QR code lives in hard places: greasy menus, scratched parcels, posters in the rain. And yet it almost always reads. Some even have a logo printed in the middle, covering a real piece of the code.

It isn't the camera being clever. It's that there is **more in there than needed**.

## One curve through four points

The simplest idea would be to write everything twice. But if the two copies disagree, which one is right?

You can do better. Through two points there is only one straight line, through four only one curve of a certain kind. So you turn the letters into points, find the curve and write **other points of the same curve too**.

```mermaid
flowchart LR
    L["ico:documento 4 letters"] --> C["ico:ingranaggi One single curve"]
    C --> P["ico:pacchetto 8 printed points"]
    P -- "stain" --> R["ico:bug 6 good, 2 wrong"]
    R --> T["ico:lente The curve touching 6"]
    T --> F["ico:ok 4 letters again"]
```

A ruined point is recognised because **it isn't on the others' curve**.

## Lab

Four letters, four extra points, bigger and bigger stains. To find the curve again we try every combination: with eight points you can. Press **Run** below: it runs in your browser. Or save it as `macchia.py`:

```python
from itertools import combinations

P = 257                      # counting "in a circle": after 256 you restart from 0

def valore(punti, x):
    """Il valore in x dell'unica curva che passa per i punti dati (Lagrange)."""
    totale = 0
    for i, (xi, yi) in enumerate(punti):
        sopra = sotto = 1
        for j, (xj, _) in enumerate(punti):
            if i != j:
                sopra, sotto = sopra * (x - xj) % P, sotto * (xi - xj) % P
        totale += yi * sopra * pow(sotto, -1, P)
    return totale % P

def codifica(testo, extra):
    dati = list(enumerate(testo.encode()))
    return dati + [(x, valore(dati, x)) for x in range(len(dati), len(dati) + extra)]

def ripara(punti, k):
    """Cerca la curva su cui sta d'accordo la maggioranza dei punti."""
    n = len(punti)
    for scelta in combinations(punti, k):
        d_accordo = sum(valore(scelta, x) == y for x, y in punti)
        if d_accordo >= n - (n - k) // 2:
            lettere = [valore(scelta, x) for x in range(k)]
            return bytes(v % 256 for v in lettere).decode("latin-1"), n - d_accordo
    return None, None

codice = codifica("CIAO", extra=4)
print("simboli scritti:", [y for _, y in codice])
for rovinati in ([], [1], [1, 6], [0, 1, 6]):
    sporco = [(x, (y + 91) % P if x in rovinati else y) for x, y in codice]
    testo, errori = ripara(sporco, 4)
    esito = f"letto {testo!r}, {errori} simboli corretti" if testo else "illeggibile"
    print(f"macchia su {str(rovinati):10} -> {esito}")
```

The result, the same as `python3 macchia.py`:

```text
simboli scritti: [67, 73, 65, 79, 151, 60, 99, 47]
macchia su []         -> letto 'CIAO', 0 simboli corretti
macchia su [1]        -> letto 'CIAO', 1 simboli corretti
macchia su [1, 6]     -> letto 'CIAO', 2 simboli corretti
macchia su [0, 1, 6]  -> illeggibile
```

The output is in Italian: it lists the symbols written, then for each stain how many symbols were corrected, or `illeggibile` (unreadable). With four spare symbols you can repair two, without knowing in advance which ones are ruined. At the third the program **admits it can't do it**. A well made code would rather stay silent than make things up.

## In a real QR code

- **Same family, smarter maths.** It is called a Reed-Solomon code. Readers don't try combinations: they solve a system, in an instant.
- **Four levels.** Whoever creates the code chooses how much spare to add, from about 7% to 30%. More spare means denser little squares.
- **The three big squares** in the corners are there to find the code and straighten it. If those get ruined, the spare often isn't enough.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Can a QR code contain a virus?</summary>
<p>It contains text, almost always an address. The danger is the site it takes you to, and a sticker pasted over the original is enough to change it. Read the address before opening it, especially on parking meters.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The same codes keep scratched CDs and space probe transmissions alive. They don't prevent errors: they plan for them.

The next signal also comes from far away and very faint. In the [next chapter]({{< relref "post/succede-il-telefono-sa-dove-sei" >}}) the phone finds out where it is, just by listening.

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
