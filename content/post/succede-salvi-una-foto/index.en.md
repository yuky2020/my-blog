---
title: "The photo weighs a tenth, and you didn't notice"
description: "JPEG throws away almost everything in a sky and makes a mess of lettering. 64 dots are enough to see why."
slug: "succede-salvi-una-foto"
date: 2026-12-24T11:29:00+01:00
lastmod: 2026-12-24T11:29:00+01:00
categories:
    - Software
tags:
    - "Images"
    - "Compression"
    - "Python"
keywords:
    - "JPEG"
    - "compression"
    - "DCT"
    - "image format"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "Unraveling the JPEG"
    description: "An interactive article where you edit the bytes of a photo."
    website: https://parametric.press/issue-01/unraveling-the-jpeg/
---

## The problem: twelve million dots

A 12 megapixel photo, written dot by dot, takes up 36 megabytes. The file on your phone weighs three or four. Where did the rest go?

They weren't folded better. **They were thrown away**, picking the ones the eye doesn't miss.

## From dots to waves

JPEG cuts the photo into 8 by 8 squares. Each square can be described in two ways: with 64 dots, or with the sum of 64 fixed patterns, from flat grey to the tightest chequerboard.

There are still 64 numbers, so so far nothing is gained. But in a piece of sky **almost all the patterns are worth zero**.

```mermaid
flowchart LR
    F["ico:browser 64 dots"] --> O["ico:ingranaggi 64 waves"]
    O --> A["ico:stop Rounding,<br/>more on the fine waves"]
    A --> Z["ico:disco Almost all zeros:<br/>written in very little"]
```

The eye barely notices very fine detail. So those waves get rounded mercilessly, and others become zero. It is here, and only here, that something is lost. The "quality" slider sets how much.

## Lab

Two squares: a piece of shaded sky and a piece of black lettering on white. The *step* (`passo`) says how coarse the rounding is. Press **Run** below: it runs in your browser. Or save it as `quadretto.py`:

```python
import math

N = 8
def c(k): return math.sqrt((1 if k == 0 else 2) / N)
COS = [[c(k) * math.cos((2 * x + 1) * k * math.pi / 16) for x in range(N)]
       for k in range(N)]

def onde(q):
    """Da 64 punti a 64 onde: quanto di ogni disegno serve per rifare il quadretto."""
    return [[sum(q[y][x] * COS[v][y] * COS[u][x] for y in range(N) for x in range(N))
             for u in range(N)] for v in range(N)]

def punti(w):
    return [[sum(w[v][u] * COS[v][y] * COS[u][x] for v in range(N) for u in range(N))
             for x in range(N)] for y in range(N)]

def prova(nome, quadretto, passo):
    w = onde([[p - 128 for p in r] for r in quadretto])
    # The finer the wave, the coarser the rounding.
    q = [[round(w[v][u] / (passo * (1 + u + v))) for u in range(N)] for v in range(N)]
    r = punti([[q[v][u] * passo * (1 + u + v) for u in range(N)] for v in range(N)])
    tenuti = sum(x != 0 for riga in q for x in riga)
    errore = max(abs(r[y][x] + 128 - quadretto[y][x]) for y in range(N) for x in range(N))
    print(f"{nome:8} passo {passo:2}: {tenuti:2} numeri su 64, "
          f"errore massimo {errore:2.0f} su 255")
    return q

cielo = [[180 + 3 * y + x for x in range(N)] for y in range(N)]
scritta = [[20 if x in (2, 3) or y == 4 else 240 for x in range(N)] for y in range(N)]
for passo in (3, 10, 25):
    prova("scritta", scritta, passo)
for passo in (25, 10):
    resto = prova("cielo", cielo, passo)
print("\nche cosa resta del cielo:")
for riga in resto[:3]:
    print("  ", riga)
```

The result, the same as `python3 quadretto.py`:

```text
scritta  passo  3: 47 numeri su 64, errore massimo 30 su 255
scritta  passo 10: 26 numeri su 64, errore massimo 66 su 255
scritta  passo 25: 15 numeri su 64, errore massimo 95 su 255
cielo    passo 25:  2 numeri su 64, errore massimo  6 su 255
cielo    passo 10:  3 numeri su 64, errore massimo  2 su 255

che cosa resta del cielo:
   [53, -1, 0, 0, 0, 0, 0, 0]
   [-3, 0, 0, 0, 0, 0, 0, 0]
   [0, 0, 0, 0, 0, 0, 0, 0]
```

The output is in Italian: `scritta` is the lettering, `cielo` the sky, and each line gives how many numbers out of 64 survive and the maximum error out of 255. The sky fits in **three numbers** instead of 64, and no dot is off by more than 2 out of 255. Invisible.

The lettering doesn't. A sharp edge needs many waves together. With the same step it needs 26, and some dots are off by 66: that's the dirty halo around letters you have seen a thousand times.

## So, in practice

- **Photos in JPEG, screenshots in PNG.** PNG throws nothing away, and is excellent with text and flat colours.
- **Every save can round again.** A photo edited and re-saved ten times, or passed from chat to chat, degrades a bit at a time.
- **The new formats**, such as HEIC, AVIF and WebP, start from the same idea and are better at guessing what is in each square. At the same quality they weigh noticeably less.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Does lowering the quality also remove the data hidden in the photo?</summary>
<p>No. The place and time of the shot sit in a separate part of the file, and the rounding doesn't touch it. Many apps strip it when you send, others don't: if it matters to you, check first.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Compressing well isn't a matter of space. It's knowing **what nobody will notice**.

Throwing away details is easy. Throwing away a whole file, for real, is the subject of the last chapter: we get there in the [next chapter]({{< relref "post/succede-cancelli-un-file" >}}).

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
