---
title: "It isn't the GPU that is slow, it's the memory"
description: "One division predicts how many tokens per second a model will do on your computer. And it explains why compute power matters less than the adverts say."
slug: "locale-velocita-memoria"
date: 2026-12-24T08:16:00+01:00
lastmod: 2026-12-24T08:16:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Hardware"
    - "Python"
keywords:
    - "token al secondo"
    - "banda di memoria"
    - "memory bandwidth"
    - "inferenza locale"
image: "cover-en.jpg"
toc: true
links:
  - title: "Fast Inference via Speculative Decoding"
    description: "A method born precisely from this bottleneck."
    website: https://arxiv.org/abs/2211.17192
---

## The problem: the processor is bored

You have twelve cores, the model writes three words a second, and the fan is screaming. Instinct: you need a more powerful processor.
It is almost always the wrong instinct.

To write **one** token, a model has to use almost **all** its weights. If it weighs 4 GB, that is 4 GB to move from
memory to the processor. For the next token, another 4. The computation on each number is tiny: one multiplication and one
addition.

It is a kitchen with ten cooks and a single narrow door for the ingredients.

## The division

```mermaid
flowchart LR
    M["ico:disco Memory<br/>all the weights"] -- "the narrow door:<br/>GB per second" --> C["ico:ingranaggi Compute"]
    C -- "one token" --> T["ico:documento Text"]
    T -- "and start again" --> M
```

> tokens per second, at most = memory bandwidth ÷ model size

With 90 GB/s and a 4 GB model you get to 22 a second. It is not an estimate of the real speed: it is the **ceiling**. You can be
under it, not over.

## Lab

The program measures your computer's memory with a single core, then applies the division to some typical cases. The
values in the other rows are orders of magnitude: look up those for your machine. Save it as `banda.py`:

```python
import time

def banda(mib=512, giri=6):
    a = bytearray(mib * 2**20)
    b = memoryview(bytearray(mib * 2**20))
    meglio = 1e9
    for _ in range(giri):
        t = time.perf_counter()
        b[:] = a
        meglio = min(meglio, time.perf_counter() - t)
    # a copy reads and writes: two passes over memory
    return 2 * mib * 2**20 / meglio / 1e9

mia = banda()
print(f"Questa macchina, un solo core: circa {mia:.0f} GB/s\n")

POSTI = {"questa RAM (un core)": mia, "RAM DDR5 a due canali": 90,
         "memoria unificata": 270, "scheda video media": 450,
         "scheda video top": 1800}
MODELLI = {"4 GB": 4, "18 GB": 18, "40 GB": 40}

print(f"{'token al secondo, al massimo':30}" + "".join(f"{m:>8}" for m in MODELLI))
for nome, gb in POSTI.items():
    print(f"{nome:30}" + "".join(f"{gb / m:8.1f}" for m in MODELLI.values()))
```

Run it with `python3 banda.py`:

```text
Questa macchina, un solo core: circa 13 GB/s

token al secondo, al massimo      4 GB   18 GB   40 GB
questa RAM (un core)               3.2     0.7     0.3
RAM DDR5 a due canali             22.5     5.0     2.2
memoria unificata                 67.5    15.0     6.8
scheda video media               112.5    25.0    11.2
scheda video top                 450.0   100.0    45.0
```

The rows are, top to bottom: this machine's RAM, dual-channel DDR5, unified memory, a mid-range graphics card and a top one. The first row is pessimistic: it is a single core, with Python in the way. But the comparison between rows is fair. A graphics card
wins mostly because its **memory** is many times wider.

And now you understand the second gift of quantization. A 4-bit model weighs less than a third, so at every token less
than a third of the data travels. It goes faster even though the computation hasn't changed.

## What follows from this

- **When buying a computer** for this use, look at memory bandwidth before cores.
- **Two sticks of RAM are better than one.** They use two channels, and the door doubles.
- **Half a model on the card doesn't go at half speed.** The slow part sets the pace. If 20% of the weights stay in RAM,
  more than half the time is spent there (with 90 and 450 GB/s, about 56%).

## The exception: reading

When it reads your question, the model can work on many words together. It brings the weights once and uses them for all of them.
There computation counts again. That is why a computer with lots of bandwidth and little power writes well, but takes forever to
read a long document.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> How many tokens per second do you need?</summary>
<p>A silent reader goes at about five words per second, that is roughly eight tokens. Above fifteen the chat
feels fluid. An agent, on the other hand, reads and writes without you: there, the more the better.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Before buying anything, one division. If the ceiling is already low, no setting will raise it.

The sum assumes that the minimum work is done for each token. Without one trick it would be a hundred times as much. In the
[next chapter]({{< relref "post/locale-cache-kv" >}}) we see which.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
