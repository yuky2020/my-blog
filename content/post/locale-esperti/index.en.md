---
title: "Twenty-six billion parameters, eight at a time"
description: "Expert models take up a lot of memory and read little of it. This is why some giants run well on ordinary computers."
slug: "locale-esperti"
date: 2026-12-24T08:36:00+01:00
lastmod: 2026-12-24T08:36:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Architectures"
    - "Python"
keywords:
    - "mixture of experts"
    - "MoE"
    - "modelli sparsi"
    - "inferenza locale"
image: "cover-en.jpg"
toc: true
links:
  - title: "Mixtral of Experts"
    description: "An open model with eight experts, described in detail."
    website: https://arxiv.org/abs/2401.04088
---

## The problem: waking everyone for every word

In a traditional model every token goes through every parameter. Even to write "the". It is a hospital that, for a
cold, calls in the cardiologist, the orthopaedist and the surgeon.

We already know that speed depends on how many bytes are read for each token. So the question becomes: can you have a
big model **while reading only part of it**?

## The doorman

In an expert model, *mixture of experts*, each layer holds many small networks in parallel. In front there is a
doorman: he looks at the token, scores each expert, calls two of them and mixes their answers.

```mermaid
flowchart LR
    T["ico:no Token"] --> P["ico:regole Doorman"]
    P -- "65%" --> E4["ico:ingranaggi Expert 4"]
    P -- "35%" --> E6["ico:ingranaggi Expert 6"]
    P -.-> E1["The other six<br/>are asleep"]
    E4 --> S["Weighted sum"]
    E6 --> S
```

The name is misleading. There is no history expert and no cooking expert. Specialities emerge during training and often have
no recognisable meaning.

## Lab

Eight experts, two chosen for each token. Then the memory sums for an invented model. Save it as `esperti.py`:

```python
import math
import random
from collections import Counter

rng = random.Random(5)
ESPERTI, SCELTI, DIM = 8, 2, 16
porta = [[rng.gauss(0, 1) for _ in range(DIM)] for _ in range(ESPERTI)]

def instrada(x):
    """Il portiere da' un voto a ogni esperto e ne chiama due."""
    v = [sum(a * b for a, b in zip(r, x)) for r in porta]
    migliori = sorted(range(ESPERTI), key=lambda i: -v[i])[:SCELTI]
    e = [math.exp(v[i] - v[migliori[0]]) for i in migliori]
    return [(i, x / sum(e)) for i, x in zip(migliori, e)]

chiamate = Counter()
for n in range(10000):
    x = [rng.gauss(0, 1) for _ in range(DIM)]
    scelta = instrada(x)
    if n < 3:
        print(f"token {n}:", ", ".join(f"esperto {i} ({p:.0%})" for i, p in scelta))
    chiamate.update(i for i, _ in scelta)

print("\nlavoro per esperto:", [f"{chiamate[i] / 10000:.0%}" for i in range(ESPERTI)])

COMUNE, PER_ESPERTO = 2.0, 3.0                      # billions of parameters
tutti = COMUNE + ESPERTI * PER_ESPERTO
usati = COMUNE + SCELTI * PER_ESPERTO
gb = 0.56                                          # bytes per parameter at 4.5 bits
print(f"in memoria:      {tutti:.0f} miliardi, {tutti * gb:.1f} GB")
print(f"letti per token:  {usati:.0f} miliardi, {usati * gb:.1f} GB")
print(f"a 90 GB/s: {90 / (tutti * gb):.0f} token/s se fosse denso, "
      f"{90 / (usati * gb):.0f} con gli esperti")
```

Run it with `python3 esperti.py`:

```text
token 0: esperto 4 (65%), esperto 6 (35%)
token 1: esperto 0 (99%), esperto 7 (1%)
token 2: esperto 5 (90%), esperto 1 (10%)

lavoro per esperto: ['26%', '23%', '28%', '20%', '26%', '26%', '26%', '25%']
in memoria:      26 miliardi, 14.6 GB
letti per token:  8 miliardi, 4.5 GB
a 90 GB/s: 6 token/s se fosse denso, 20 con gli esperti
```

Here is the peculiarity in two lines. **In memory** you need 14.6 GB, because you don't know who will be called. **For each token**
4.5 are read. On the same RAM you go from a ceiling of 6 to one of 20 tokens per second.

In the names of these models you often find both numbers: total parameters and active ones. The first says whether it fits, the
second says how fast it runs.

## Who it suits

It is the ideal design for those with **lots of memory that isn't very fast**: a computer with unified memory, or a PC with plenty of RAM and
a modest card. Many programs let you keep on the card the part that is always needed, and the experts in RAM.

Those with a fast but small card are usually better off with a traditional model that fits on it entirely.

## Unbalanced work

Look at the work line: all the experts are between 20 and 28%. That is a lucky case, because our data is
random. During real training, the doorman tends to keep calling the same ones, which therefore get better and
get called even more. The others stay ignorant. Special corrections are needed to spread the work.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Is a 26 billion model with 8 active worth a 26 or an 8?</summary>
<p>Usually it falls in between: better than a traditional 8, worse than an equally well-made 26. As always, testing
it on your own tasks decides.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Big in the warehouse, small at work. Once you separate the two numbers, model catalogues become readable.

So far we have talked about how fast a word comes out. In the [next chapter]({{< relref "post/locale-temperatura" >}}) we look at **which** word comes out, and at that knob
called temperature.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
