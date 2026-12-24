---
title: "Bread, cereal or bolts: the temperature knob"
description: "What temperature, top-p and min-p really do, seen over breakfast. And why at high temperature the bolts turn up now and then."
slug: "locale-temperatura"
date: 2026-12-24T08:41:00+01:00
lastmod: 2026-12-24T08:41:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Sampling"
    - "Python"
keywords:
    - "temperatura"
    - "top-p"
    - "min-p"
    - "sampling LLM"
image: "cover-en.jpg"
toc: true
links:
  - title: "Min-p Sampling"
    description: "The most recent of the three filters, with the evidence."
    website: https://arxiv.org/abs/2407.01082
---

## The problem: always the same or completely mad

Programs for running models locally have a row of sliders: temperature, top-p, min-p. People move them by feel.
With one set too low the model keeps repeating the same sentence. With one set too high it starts raving.

Let's see what they touch.

## A score for every word

After "Per colazione mangio..." ("For breakfast I eat...") the model gives a score to every word it knows. `pane` (bread) gets 5, `cereali` (cereal) 4.6,
`bulloni` (bolts) -2. The scores become probabilities, and one is drawn at random.

```mermaid
flowchart LR
    V["ico:ingranaggi Scores"] --> T["ico:regole Temperature<br/>flattens or sharpens"]
    T --> F["ico:stop Filter<br/>cuts the tail"]
    F --> S["Draw"]
    S --> P["ico:documento Word"]
```

- **Temperature** divides the scores before turning them into probabilities. Below 1 the favourite wins by a landslide. Above 1 the gaps shrink, and
  even the last ones get a chance.
- **Top-p** keeps the favourites until together they reach, say, 90%. The rest is excluded.
- **Min-p** keeps those with at least, say, a tenth of the probability of the first.

## Lab

Eight possible breakfasts, three of them absurd. Save it as `colazione.py`:

```python
import math
import random
from collections import Counter

# Raw scores after "Per colazione mangio..."
VOTI = {"pane": 5.0, "cereali": 4.6, "frutta": 4.2, "uova": 3.6,
        "pizza": 2.0, "sabbia": -1.0, "martedi": -1.5, "bulloni": -2.0}

def probabilita(temperatura):
    m = max(VOTI.values())
    e = {k: math.exp((v - m) / temperatura) for k, v in VOTI.items()}
    s = sum(e.values())
    return {k: x / s for k, x in e.items()}

def top_p(p, soglia):
    tieni, somma = {}, 0
    for k, x in sorted(p.items(), key=lambda t: -t[1]):
        tieni[k] = x
        somma += x
        if somma >= soglia:
            break
    return tieni

def min_p(p, quota):
    limite = quota * max(p.values())
    return {k: x for k, x in p.items() if x >= limite}

print("temperatura " + "".join(f"{k:>9}" for k in VOTI))
for t in (0.2, 1.0, 2.0, 5.0):
    print(f"{t:11} " + "".join(f"{x:9.1%}" for x in probabilita(t).values()))

ASSURDE = {"sabbia", "martedi", "bulloni"}
print("\n10000 colazioni a temperatura 2:")
p = probabilita(2.0)
for nome, q in [("nessun filtro", p), ("top-p 0.9", top_p(p, 0.9)),
                ("min-p 0.1", min_p(p, 0.1))]:
    c = Counter(random.Random(1).choices(list(q), q.values(), k=10000))
    print(f"  {nome:14} parole possibili {len(q)}, "
          f"assurde {sum(c[a] for a in ASSURDE)}")
```

Run it with `python3 colazione.py`:

```text
temperatura      pane  cereali   frutta     uova    pizza   sabbia  martedi  bulloni
        0.2     86.6%    11.7%     1.6%     0.1%     0.0%     0.0%     0.0%     0.0%
        1.0     41.3%    27.7%    18.6%    10.2%     2.1%     0.1%     0.1%     0.0%
        2.0     30.1%    24.6%    20.1%    14.9%     6.7%     1.5%     1.2%     0.9%
        5.0     20.4%    18.8%    17.4%    15.4%    11.2%     6.1%     5.6%     5.0%

10000 colazioni a temperatura 2:
  nessun filtro  parole possibili 8, assurde 379
  top-p 0.9      parole possibili 5, assurde 0
  min-p 0.1      parole possibili 5, assurde 0
```

Read the table downwards. At 0.2 bread almost always wins. At 1 there is sensible variety. At 5 the bolts reach
**5%**.

And at temperature 2, with no filters, 379 breakfasts out of 10,000 are absurd (`assurde`: sand, Tuesday, bolts). It doesn't sound like much, but a three-hundred-word text would
contain about ten of them. With either of the two filters it drops to **zero**, and five real alternatives remain.

This is the practical lesson: temperature decides how much variety you want, the filter stops the tail from ruining everything.

## Why min-p exists if there is top-p

When the model is **sure**, top-p can still drag along unlikely words to reach its share.
When it is **unsure** and a hundred words are equally good, it can cut valid ones. Min-p adjusts by itself, because it measures
everything against the first.

A reasonable starting point:

- code, data, agents: low temperature, between 0 and 0.3;
- writing and ideas: between 0.7 and 1, with min-p around 0.05;
- some models have values recommended by their creators: start from those.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> At temperature zero, is the answer always identical?</summary>
<p>Almost. The word with the highest score is always taken, so the draw disappears. But small rounding differences,
which depend on the hardware and on how many requests are processed together, sometimes flip a tie. From
there the text takes a different road.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Temperature doesn't measure creativity: it measures how much you listen to the scores. The ideas are already in the model, the draw
only decides how far to go to fish for them.

So far the model has talked to a single person. In the [next chapter]({{< relref "post/locale-dieci-persone" >}}) the whole family shows up, and the queue has to be organised.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
