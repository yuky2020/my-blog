---
title: "Nine knobs that adjust themselves"
description: "\"Training\" means getting it wrong, finding out whose fault it is and correcting a little. A neural network that learns, in pure Python with no libraries."
slug: "llm-imparare"
date: 2026-12-24T08:17:00+01:00
lastmod: 2026-12-24T08:17:00+01:00
categories:
    - AI
tags:
    - "Neural Networks"
    - "Python"
    - "LLM"
keywords:
    - "backpropagation"
    - "gradiente"
    - "autograd"
    - "rete neurale da zero"
image: "cover-en.jpg"
toc: true
links:
  - title: "micrograd"
    description: "The teaching project this lab is inspired by."
    website: https://github.com/karpathy/micrograd
---

## The problem: who turns the knobs

A neural network is a formula with lots of adjustable numbers, the **weights**. With the right ones it translates, with the wrong ones it produces
noise. Nobody picks them by hand: in big models there are billions.

You start from random numbers and let the error lead the way.

## Sharing out the blame

Picture a recipe gone wrong: too salty. To fix it you need to know, for each ingredient, **how much the result would
change if I added a pinch more**. That number is called the **gradient**.

```mermaid
flowchart LR
    D["Data"] --> R["ico:ingranaggi Network<br/>9 knobs"]
    R --> E["ico:lente Error"]
    E -- "whose fault is it?" --> G["Gradient<br/>for every knob"]
    G -- "a small step<br/>the opposite way" --> R
```

The clever part is the calculation. The network is a chain of simple additions and multiplications. Starting from the error and going
backwards, each operation passes its share of blame to whoever came before it. A single backward pass is enough for all the
knobs. That is **backpropagation**.

## Lab

The task is "exclusive or": answer yes only if the two inputs differ. It is famous because a network with no intermediate layers can't
manage it. Save it as `impara.py`:

```python
import math
import random

class N:
    """Un numero che ricorda da quali altri numeri e' nato."""
    def __init__(self, v, da=()):
        self.v, self.da, self.g = v, da, 0.0       # da: (number, derivative)

    def __add__(self, o):
        return N(self.v + o.v, ((self, 1), (o, 1)))

    def __mul__(self, o):
        return N(self.v * o.v, ((self, o.v), (o, self.v)))

    def tanh(self):
        t = math.tanh(self.v)
        return N(t, ((self, 1 - t * t),))

    def indietro(self):
        ordine, visti = [], set()
        def visita(n):
            if id(n) not in visti:
                visti.add(id(n))
                for p, _ in n.da:
                    visita(p)
                ordine.append(n)
        visita(self)
        self.g = 1.0
        for n in reversed(ordine):
            for p, d in n.da:
                p.g += n.g * d                     # the blame gets split

rng = random.Random(3)
P = [N(rng.uniform(-1, 1)) for _ in range(9)]      # 9 knobs in all

def rete(a, b):
    a, b = N(a), N(b)
    h1 = (a * P[0] + b * P[1] + P[2]).tanh()
    h2 = (a * P[3] + b * P[4] + P[5]).tanh()
    return (h1 * P[6] + h2 * P[7] + P[8]).tanh()

DATI = [(-1, -1, -1), (-1, 1, 1), (1, -1, 1), (1, 1, -1)]   # XOR

for giro in range(501):
    errore = N(0.0)
    for a, b, atteso in DATI:
        d = rete(a, b) + N(-atteso)
        errore = errore + d * d
    for p in P:
        p.g = 0.0
    errore.indietro()
    if giro in (0, 20, 50, 100, 500):
        print(f"giro {giro:3}  errore {errore.v:.4f}")
    for p in P:
        p.v -= 0.1 * p.g

print()
for a, b, atteso in DATI:
    print(f"{a:2} {b:2}  atteso {atteso:2}  risponde {rete(a, b).v:+.2f}")
```

Run it with `python3 impara.py`:

```text
giro   0  errore 5.8024
giro  20  errore 3.8938
giro  50  errore 0.2484
giro 100  errore 0.0374
giro 500  errore 0.0044

-1 -1  atteso -1  risponde -0.97
-1  1  atteso  1  risponde +0.96
 1 -1  atteso  1  risponde +0.96
 1  1  atteso -1  risponde -0.97
```

Nobody told the network the rule. It saw four examples five hundred times, and each time the nine knobs moved by
a hair. The error went from 5.8 to 0.004.

The `N` class is the heart of it: a number that remembers which other numbers it came from. The big libraries do the same with huge tables
instead of single numbers.

## The two things that go wrong

- **The step.** In the code it is 0.1. Too small and it takes forever, too big and you bounce from one side of the valley to the other. Try
  setting it to 2 and watch the error.
- **The examples.** The network gets good at reducing *that error* on *that data*. If the data contains a bias, it learns it just as
  diligently.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Is a language model really trained like this?</summary>
<p>Yes, this is the algorithm. The error measures how much probability the model had given to the word that was actually there. What changes is the
scale: billions of knobs, trillions of words, and a lot of engineering so nothing gets lost along the way.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Learning, for a machine, is a very long series of small corrections with the blame shared out properly. There is no moment where it
"gets it". There is an error that goes down.

But a network eats numbers, and "cat" is not a number. Or rather, code 24 says nothing about cats. In the [next chapter]({{< relref "post/llm-parole-mappa" >}}) we give words a
place on the map.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
