---
title: "Ten people, one graphics card"
description: "Serving one request at a time wastes the machine, serving them in batches makes everyone wait for the slowest. The fix looks like a bus with its doors always open."
slug: "locale-dieci-persone"
date: 2026-12-24T08:46:00+01:00
lastmod: 2026-12-24T08:46:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Performance"
    - "Python"
keywords:
    - "continuous batching"
    - "vLLM"
    - "server LLM"
    - "coda"
image: "cover-en.jpg"
toc: true
links:
  - title: "PagedAttention"
    description: "The work behind one of the most widely used servers."
    website: https://arxiv.org/abs/2309.06180
---

## The problem: the queue in the kitchen

You have put the model on a home computer, and four of you use it. One asks "what's the weather tomorrow?". Another, a second
earlier, asked for a three-page story. The first waits for the story to end.

Yet the machine has capacity to spare. We know it from the chapter on memory: moving the weights is expensive, using them is cheap.
If in that trip you compute one token for eight people instead of one, the time barely changes.

So it pays to work **in batches**. The question is how to form them.

## The bus

```mermaid
flowchart TB
    subgraph G["In batches"]
        A1["Leave with 8"] --> A2["7 are done<br/>but stay seated"] --> A3["The last one gets off<br/>and the next ones board"]
    end
    subgraph C["Continuous"]
        B1["Leave with 8"] --> B2["ico:ok One finishes, gets off<br/>and the next one boards"] --> B2
    end
```

**In batches**: you load eight requests and set off. Whoever finishes early stays on board, taking up a seat, until the
slowest one is done.

**Continuous**: at every token you check who has finished. They get off, the first in the queue gets on. The trip never stops.

The second is possible because a model moves forward one token at a time: there is a stop at every step.

## Lab

Forty requests in twenty seconds. Almost all short, a few ten times as long. Save it as `autobus.py`:

```python
import random

rng = random.Random(3)
# (arrival time, tokens to generate)
RICHIESTE = sorted((rng.uniform(0, 20), rng.choice([20, 40, 60, 400]))
                   for _ in range(40))
POSTI = 8
GIRO = 0.02                       # one round makes one token for each occupied seat

def simula(continuo):
    attesa = list(RICHIESTE)
    dentro, t, fine, giri, usati = [], 0.0, [], 0, 0
    while attesa or dentro:
        if continuo or not dentro:            # who can get on, and when
            while attesa and attesa[0][0] <= t and len(dentro) < POSTI:
                a, n = attesa.pop(0)
                dentro.append([a, n])
        if not dentro:
            t = attesa[0][0]
            continue
        t += GIRO
        giri += 1
        usati += sum(r[1] > 0 for r in dentro)
        for r in dentro:
            r[1] -= 1
            if r[1] == 0:
                fine.append(t - r[0])
        if continuo:
            dentro = [r for r in dentro if r[1] > 0]
        elif all(r[1] <= 0 for r in dentro):  # the bus leaves again empty
            dentro = []
    fine.sort()
    return t, sum(fine) / len(fine), fine[int(len(fine) * .9)], usati / giri / POSTI

print("               finito in   attesa media   9 su 10 entro   posti usati")
for nome, c in (("a gruppi", False), ("continuo", True)):
    t, m, p, u = simula(c)
    print(f"{nome:12} {t:9.1f} s   {m:10.1f} s   {p:11.1f} s   {u:10.0%}")
```

Run it with `python3 autobus.py`:

```text
               finito in   attesa media   9 su 10 entro   posti usati
a gruppi          48.4 s         16.7 s          25.1 s          34%
continuo          25.9 s          4.1 s           8.5 s          64%
```

Same machine, same requests. The average wait (`attesa media`) drops from **16.7 to 4.1 seconds**. The seats used (`posti usati`) go up from 34 to 64%: in the
first case, two thirds of the bus was travelling empty, or with passengers who had already arrived.

The lab simplifies: it assumes a round takes the same time with one passenger or eight, and ignores the time to read the questions. In
reality a very long question getting on can slow everyone else down for a moment.

## Do you need it at home?

If you are on your own, sometimes yes. An agent exploring three paths at once, or summarising fifty files, makes several requests
at the same time.

But keep memory in mind: **each passenger has their own notes**. Eight conversations want eight caches. Many programs
split the total context among the seats, and as you add seats each one ends up with a shorter context. It is a common
surprise.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Does a single person go slower, if the server is built for many?</summary>
<p>Usually not: with one seat taken it goes as before. When the seats fill up, each one slows down a bit, but the total
tokens per second goes up a lot.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The best bus is not the fastest one. It is the one that doesn't wait for the last passenger to open the doors.

The system is there, it works and it can handle the family. What remains is the objection of whoever pays the electricity bill. In the [next chapter]({{< relref "post/locale-conviene" >}}) we do the sums.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
