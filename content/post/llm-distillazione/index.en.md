---
title: "The teacher who says \"59% cat\""
description: "A small model learns better from a big model's doubts than from its flat answers. Distillation, tried on four animals."
slug: "llm-distillazione"
date: 2026-12-24T08:47:00+01:00
lastmod: 2026-12-24T08:47:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Training"
    - "Python"
keywords:
    - "distillazione"
    - "knowledge distillation"
    - "soft labels"
    - "modelli piccoli"
image: "cover-en.jpg"
toc: true
links:
  - title: "Distilling the Knowledge in a Neural Network"
    description: "The paper that gave the method its name."
    website: https://arxiv.org/abs/1503.02531
---

## The problem: the grade without the explanation

You show a student a photo of a big feline and say: "cat". They have learned one word.

Instead you say: "cat, but only just. It looks a lot like a tiger. It has nothing to do with a dog". From the same photo they have learned **the map** of the
animals.

Data labels are the first kind. A big model's answers are the second.

## Doubts carry information

A model doesn't answer "cat": it answers 59% cat, 40% tiger, almost nothing for the rest. Usually we keep only the first and throw everything else away. **Distillation** does
the opposite: it trains the small model to copy the percentages, doubts included.

```mermaid
flowchart LR
    X["ico:documento Example"] --> G["ico:server Teacher<br/>big model"]
    X --> P["ico:telefono Student<br/>small model"]
    G -- "59% cat, 40% tiger" --> C["ico:lente Comparison"]
    P -- "80% cat, 5% tiger" --> C
    C -- "correct" --> P
```

## Lab

The teacher judges the animals on two features, how domestic they are and how feline they are. Two identical students see the same examples: one gets the
flat answer, the other gets the percentages. Average of thirty runs. Save it as `maestro.py`:

```python
import math
import random

ANIMALI = ["gatto", "tigre", "cane", "lupo"]

def softmax(v, t=1.0):
    m = max(v)
    e = [math.exp((x - m) / t) for x in v]
    return [x / sum(e) for x in e]

def maestro(x):
    """Il modello grande. x = (domestico, felino), da -1 a 1."""
    dom, fel = x
    return [3 * fel + 2 * dom, 3 * fel - 2 * dom, -3 * fel + 2 * dom, -3 * fel - 2 * dom]

def allena(esempi, giri=300, passo=0.1):
    W = [[0.0] * 3 for _ in ANIMALI]
    for _ in range(giri):
        for x, meta in esempi:
            z = (*x, 1.0)
            p = softmax([sum(a * b for a, b in zip(r, z)) for r in W])
            for i, r in enumerate(W):
                for j in range(3):
                    r[j] -= passo * (p[i] - meta[i]) * z[j]
    return lambda x: [sum(a * b for a, b in zip(r, (*x, 1.0))) for r in W]

def bravura(allievo, rng, n=2000):
    ok = 0
    for _ in range(n):
        x = rng.uniform(-1, 1), rng.uniform(-1, 1)
        a, b = allievo(x), maestro(x)
        ok += a.index(max(a)) == b.index(max(b))
    return ok / n

x = (0.1, 0.8)
p = softmax(maestro(x))
print("un felino mezzo selvatico, secondo il maestro:")
print("  risposta secca:", ANIMALI[p.index(max(p))])
print("  sfumata:       ", ", ".join(f"{a} {q:.0%}" for a, q in zip(ANIMALI, p)))

print("\nesempi   impara dalla risposta secca   dalla risposta sfumata")
for n in (4, 8, 16, 64):
    s = [0, 0]
    for prova in range(30):
        rng = random.Random(prova)
        X = [(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(n)]
        for k in (0, 1):
            es = []
            for q in X:
                m = softmax(maestro(q))
                es.append((q, m if k else [float(v == max(m)) for v in m]))
            s[k] += bravura(allena(es, 60), random.Random(1000), 300) / 30
    print(f"{n:6}   {s[0]:27.1%}   {s[1]:22.1%}")
```

Run it with `python3 maestro.py`:

```text
un felino mezzo selvatico, secondo il maestro:
  risposta secca: gatto
  sfumata:        gatto 59%, tigre 40%, cane 0%, lupo 0%

esempi   impara dalla risposta secca   dalla risposta sfumata
     4                         56.9%                    61.0%
     8                         72.8%                    83.2%
    16                         81.9%                    94.8%
    64                         93.6%                    99.8%
```

With sixteen examples, the one that gets the shades reaches **95%**, the other 82%. The flat-answer student, with **four times** the examples, still stays
below.

It didn't get any smarter. Each example brought it more information.

This case is favourable: the student has the same shape as the teacher, so it can copy it almost perfectly. A student that really is smaller will fall behind on
something.

## Where you meet it

Many small models that run on a phone or at home were born this way. Often, instead of the percentages, people use the **texts** written by the big model
directly, maybe with the reasoning steps. It is less rich, but all you need is to be able to read the answers.

Hence two warnings:

- **Flaws get copied too.** If the teacher is confidently wrong, the student learns the confidence.
- **Licences.** Several providers forbid using their models' answers to train competing ones. Read the terms before you do it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not train the small model directly on the same data as the big one?</summary>
<p>You can, but it usually learns less. Real data is noisy and full of ambiguous cases. The teacher has already digested it, and returns a cleaner, richer
signal.</p>
</details>
{{< /rawhtml >}}

## Conclusion

"I'm not sure, it could also be that other one" sounds like a weaker answer. For a learner it is the most valuable one.

The trouble is that models, when they talk to us, usually don't show those doubts. They make things up with the same face they use to tell the truth. In the [next chapter]({{< relref "post/llm-inventa" >}}) we see
why, and who taught them to do it.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
