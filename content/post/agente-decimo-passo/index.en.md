---
title: "95% accurate, wrong almost every time"
description: "An agent that gets 95 steps out of 100 right fails two out of three long tasks. The arithmetic of compounding errors, and the one thing that beats it."
slug: "agente-decimo-passo"
date: 2026-12-24T08:35:00+01:00
lastmod: 2026-12-24T08:35:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "Reliability"
    - "Python"
keywords:
    - "affidabilità agenti"
    - "errori composti"
    - "verifica"
    - "retry"
image: "cover-en.jpg"
toc: true
links:
  - title: "Let's Verify Step by Step"
    description: "A study on checking individual steps."
    website: https://arxiv.org/abs/2305.20050
---

## The problem: the demo always works

In the demo, the agent takes three steps and nails it. At home, it has to take twenty, and on the twelfth it heads down the wrong path. The remaining steps are all correct, except they build on a false premise.

It did not get worse. That is just multiplication.

## The math

If each step succeeds 95 times out of 100, two in a row succeed 0.95 × 0.95 = 90 times. Twenty in a row, 36. It is the same reason a long chain snaps more often than a short one, even when every link is identical.

There are three ways to improve this: stronger links, shorter chains, or **someone checking the links**.

```mermaid
flowchart LR
    P["ico:ingranaggi Takes a step"] --> C["ico:lente Check"]
    C -- "looks good" --> N["ico:ok Next step"]
    C -- "no: redo it" --> P
    C -. "missed error" .-> X["ico:bug Moves on, but wrong"]
    style X fill:#fde2e4,stroke:#e63946
```

The check has to come **from outside**. A test that passes or fails, a compiler, a sum that adds up. Asking the model "are you sure?" rarely helps: whoever made a mistake tends to agree with themselves.

## Lab

The same 95% agent, without checks and with a check that catches 9 out of 10 errors. At most three attempts per step. Save this as `passi.py`:

```python
import random

def compito(rng, passi, p, controllo=0.0, tentativi=3):
    """Ogni passo riesce con probabilita' p. Un controllo scopre
    una parte degli errori e fa ripetere il passo."""
    costo = 0
    for _ in range(passi):
        for _ in range(tentativi):
            costo += 1
            giusto = rng.random() < p
            if giusto or rng.random() >= controllo:
                break              # moves on, even if the error goes unseen
        if not giusto:
            return False, costo
    return True, costo

rng = random.Random(1)
N = 20000
print("passi   senza controllo   controllo 90%   passi eseguiti")
for passi in (1, 5, 10, 20, 50):
    a = sum(compito(rng, passi, 0.95)[0] for _ in range(N)) / N
    esiti = [compito(rng, passi, 0.95, 0.90) for _ in range(N)]
    b = sum(e[0] for e in esiti) / N
    c = sum(e[1] for e in esiti) / N
    print(f"{passi:5}   {a:14.0%}   {b:12.0%}   {c:13.1f}")
```

Run it with `python3 passi.py`:

```text
passi   senza controllo   controllo 90%   passi eseguiti
    1              95%           100%             1.0
    5              77%            97%             5.2
   10              60%            95%            10.2
   20              36%            90%            19.9
   50               8%            77%            46.1
```

At twenty steps you go from **36%** to **90%**, and the model did not change at all. The cost is roughly one extra step in twenty. In the fifty-step row, the number of steps drops below fifty only because failed runs stop early.

The check is not perfect, and it shows: at fifty steps it falls back to 77%. Arithmetic slows down; it does not disappear.

## What this means in practice

- **Split the task.** Four five-step jobs with a checkpoint after each beat one twenty-step job.
- **Give it a yardstick.** Before asking for code, give it the test. An agent with a way to tell if it is done is a different agent.
- **Save the good states.** A commit after every verified step lets you roll back one step instead of twenty.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Are errors really independent in practice?</summary>
<p>No, and the lab simplifies things. A hard task makes several steps fail together, and a good agent occasionally catches its own mistake. The exact numbers shift, but the shape of the curve stays the same.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When an agent disappoints, the temptation is to reach for a smarter model. Often a dumb, reliable check in the right spot pays off more.

There is one kind of check that can trap it, though: one that keeps failing the exact same way. In the [next chapter]({{< relref "post/agente-in-tondo" >}}), the agent goes in circles.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
