---
title: "Two hundred steps without getting up from the bus seat"
description: "Counting jolts seems obvious, and it is off by a factor of two even when you really are walking. Better to look for something that repeats."
slug: "succede-conta-i-passi"
date: 2026-12-24T11:26:00+01:00
lastmod: 2026-12-24T11:26:00+01:00
categories:
    - Software
tags:
    - "Sensors"
    - "Algorithms"
    - "Python"
keywords:
    - "step counter"
    - "accelerometer"
    - "autocorrelation"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "Autocorrelation"
    description: "What it means to compare a signal with itself."
    website: https://en.wikipedia.org/wiki/Autocorrelation
---

## The problem: there are no feet inside the phone

Inside the phone there is an **accelerometer**: a speck of silicon with a moving part, which feels pushes. Lying still on the table it reads 9.8, because it feels gravity. In your pocket, while you walk, it goes up and down.

The sensor doesn't know what a step is. It gives fifty numbers a second, and someone has to decide.

## Two ways to decide

The first is what everyone thinks of: **every strong jolt is a step**. The second asks a different question: does this signal **look like itself** a moment earlier? A person walking is regular. Potholes aren't.

```mermaid
flowchart TB
    A["ico:telefono Accelerometer"] --> S["ico:allarme Above the limit?"]
    A --> R["ico:orologio Does it repeat?"]
    S --> C["Count the hits"]
    R --> D["Count the cycles"]
```

To measure it you take a piece of signal, shift it by half a second and compare it with the original. If they match, something repeats every half second. It's called **autocorrelation**.

## Lab

Three simulated situations: two hundred real steps, then 105 seconds on a bus, then the phone on the table. Press **Run** below: it runs in your browser. Or save it as `passi.py`:

```python
import math
import random

HZ = 50                                            # readings per second

def cammino(passi, caso, ritmo=1.9):
    """Ogni passo e' un colpo, piu' un piccolo rimbalzo. La gravita' vale 9,8."""
    n = int(passi / ritmo * HZ)
    return [9.8 + 2.6 * math.sin(2 * math.pi * ritmo * t / HZ)
            + 1.5 * math.sin(4 * math.pi * ritmo * t / HZ + 1) + caso.gauss(0, .5)
            for t in range(n)]

def autobus(secondi, caso):
    """Buche a caso: colpi forti, ma senza ritmo."""
    s, colpo = [], 0.0
    for _ in range(secondi * HZ):
        if caso.random() < .04:
            colpo = caso.uniform(3, 7)
        s.append(9.8 + colpo * caso.choice((1, -1)) + caso.gauss(0, .4))
        colpo *= .7
    return s

def soglia(s, limite=11.5):
    """Primo tentativo: un passo ogni volta che si supera il limite."""
    return sum(a <= limite < b for a, b in zip(s, s[1:]))

def ritmo(s):
    """Somiglia a se stesso, spostato di un passo? Allora qualcuno cammina."""
    passi = 0.0
    for i in range(0, len(s) - 4 * HZ + 1, 2 * HZ):
        f = s[i:i + 4 * HZ]
        m = sum(f) / len(f)
        f = [x - m for x in f]
        def simile(r):
            a, b = f[:-r], f[r:]
            return sum(x * y for x, y in zip(a, b)) / math.sqrt(
                sum(x * x for x in a) * sum(y * y for y in b))
        r = max(range(HZ // 3, HZ), key=simile)    # from one to three steps a second
        if simile(r) > .6:
            passi += 2 * HZ / r
    return round(passi)

caso = random.Random(7)
prove = [("200 passi", cammino(200, caso)), ("105 s in autobus", autobus(105, caso)),
         ("telefono fermo", [9.8 + caso.gauss(0, .3) for _ in range(105 * HZ)])]
print(f"{'':18}{'soglia':>8}{'ritmo':>8}")
for nome, s in prove:
    print(f"{nome:18}{soglia(s):8}{ritmo(s):8}")
```

The result, the same as `python3 passi.py`:

```text
                    soglia   ritmo
200 passi              413     196
105 s in autobus       224       0
telefono fermo           0       0
```

The output is in Italian: `soglia` is the threshold method, `ritmo` the rhythm one, and the rows are the steps, the bus and the phone at rest. The first method is wrong twice. On the bus it hands **224 steps** to someone sitting down. And while walking it counts 413 instead of 200, because at every step the signal crosses the limit more than once: the hit, the bounce, a tremor.

The second counts 196 and zero. It doesn't measure how strong the hit is, but **how often it comes back**.

## Why your phone gets it wrong too

- **Four steps in the kitchen** are too few to have a rhythm. Many step counters wait for ten or so steps before trusting it, then add them all at once.
- **The pushchair.** With your hands still, the watch on your wrist feels little or nothing.
- **Brushing your teeth** has a splendid rhythm. That isn't always enough to tell it apart from a walk.

The real ones combine more clues and run on a dedicated chip that uses very little power: that's why they count even with the screen off.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So does ten thousand steps a day make any sense?</summary>
<p>The number comes from the name of a Japanese pedometer of the sixties, not from a study. And with errors like these, there is no difference between 9,700 and 10,000. Look at the trend, not the figure.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When a signal is messy, the question "how strong is it?" is often misleading. "Does it repeat?" misleads far less.

From sensors to words. In the [next chapter]({{< relref "post/succede-mandi-un-messaggio" >}}) we send a message that not even whoever delivers it can read.

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
