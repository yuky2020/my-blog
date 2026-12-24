---
title: "Teaching a trade by changing 1% of the numbers"
description: "Adapting a whole model takes huge machines. LoRA leaves it untouched and puts two narrow tables next to it, which learn only the difference."
slug: "llm-lora"
date: 2026-12-24T08:42:00+01:00
lastmod: 2026-12-24T08:42:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Training"
    - "Python"
keywords:
    - "LoRA"
    - "fine-tuning"
    - "adattatori"
    - "basso rango"
image: "cover-en.jpg"
toc: true
links:
  - title: "LoRA"
    description: "The original paper."
    website: https://arxiv.org/abs/2106.09685
---

## The problem: reprinting an encyclopedia

You want a model that answers in your company's tone. Retraining it means holding in memory all the weights, their corrections and other
notes: several times the space needed to use it. It won't fit on a home graphics card. And at the end you will have a **second full copy**, only
very slightly different from the first.

It is like reprinting the encyclopedia to fix three entries. A slip of corrections is better.

## The slip of paper

LoRA freezes the model. Next to each big table it puts two small ones, one narrow and one wide, which multiplied together give a **correction** to
add on.

```mermaid
flowchart LR
    X["Input"] --> W["ico:lucchetto Original table<br/>4096 x 4096, frozen"]
    X --> A["A: 4096 → 16"]
    A --> B["B: 16 → 4096"]
    W --> S["Sum"]
    B --> S
    S --> Y["Corrected output"]
```

Why should two narrow tables be enough? Because learning a tone or a format doesn't require changing every connection independently. Usually
the correction has few important directions. How many we allow it is the **rank**: 8, 16, 32.

## Lab

A 16×16 table to correct, with a difference that really does have rank 2. We train only the two narrow ones. Save it as `lora.py`:

```python
import random

rng = random.Random(4)
D, RANGO = 16, 2

def matrice(r, c, scala=1.0):
    return [[rng.gauss(0, scala) for _ in range(c)] for _ in range(r)]

def per(M, x):
    return [sum(a * b for a, b in zip(r, x)) for r in M]

base = matrice(D, D, 0.3)                 # the original model: frozen
u, v = matrice(D, RANGO, 0.5), matrice(RANGO, D, 0.5)
nuovo = [[base[i][j] + sum(u[i][k] * v[k][j] for k in range(RANGO))
          for j in range(D)] for i in range(D)]          # what it should become

A = matrice(RANGO, D, 0.1)                # only these two get trained
B = [[0.0] * RANGO for _ in range(D)]     # B starts at zero: at first nothing changes

def risposta(x):
    return [b + s for b, s in zip(per(base, x), per(B, per(A, x)))]

def errore(n=200):
    r = random.Random(99)
    e = 0
    for _ in range(n):
        x = [r.gauss(0, 1) for _ in range(D)]
        e += sum((a - b) ** 2 for a, b in zip(risposta(x), per(nuovo, x))) / D
    return e / n

print(f"parametri del modello: {D * D}, da allenare: {2 * D * RANGO}")
for passo in range(401):
    if passo in (0, 50, 150, 400):
        print(f"passo {passo:5}  errore {errore():.5f}")
    x = [rng.gauss(0, 1) for _ in range(D)]
    ax = per(A, x)
    d = [a - b for a, b in zip(risposta(x), per(nuovo, x))]
    gA = [sum(d[i] * B[i][k] for i in range(D)) for k in range(RANGO)]
    for i in range(D):
        for k in range(RANGO):
            B[i][k] -= 0.02 * d[i] * ax[k]
    for k in range(RANGO):
        for j in range(D):
            A[k][j] -= 0.02 * gA[k] * x[j]

d, r = 4096, 16
print(f"\nmatrice vera {d}x{d}, rango {r}: {2 * d * r} parametri "
      f"invece di {d * d} ({2 * r / d:.1%})")
```

Run it with `python3 lora.py`:

```text
parametri del modello: 256, da allenare: 64
passo     0  errore 2.21190
passo    50  errore 0.39227
passo   150  errore 0.00518
passo   400  errore 0.00001

matrice vera 4096x4096, rango 16: 131072 parametri invece di 16777216 (0.8%)
```

The error goes to almost zero by training 64 numbers instead of 256. At this small size the saving is modest. In a real table it is 131 thousand numbers instead of
almost 17 million: **0.8%**.

One elegant detail: `B` starts at zero. At the first step the correction is nothing, and the model behaves exactly as before. You start from
something that works.

The lab is kind to us: we picked a rank 2 difference ourselves. With a task very far from the original one, two narrow tables might not be
enough.

## Why it is handy

- **The file is small.** Megabytes instead of gigabytes.
- **You swap on the fly.** A single model in memory, and one slip for the formal tone, one for the labels, one for code.
- **You can go back.** Just remove the slip.

## When you don't need it

Before training anything it is worth trying cheaper routes. To **teach facts**, like the price list, searching documents is usually better:
facts change, and a trained slip doesn't update itself. For **form**, like tone, format and one label out of ten, LoRA is
excellent, with a few hundred carefully picked examples.

And the examples matter more than anything. A hundred good ones beat ten thousand collected at random.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> And QLoRA?</summary>
<p>It is the same idea with the frozen model kept at 4 bits. The slip stays precise, the rest takes a quarter of the space. It is what brought
training to home graphics cards.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When the difference is small, save the difference. Git knows it, incremental backups know it, and now models do too.

That is how you adapt a model to a task. But if the big model is too big, can you pour its skill into a small one? That is the question of the [next chapter]({{< relref "post/llm-distillazione" >}}).

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
