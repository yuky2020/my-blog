---
title: "How to grade an agent"
description: "Trying it ten times and seeing it do better means almost nothing. How many trials it takes to tell whether an agent actually improved."
slug: "agente-voto"
date: 2026-12-24T08:50:00+01:00
lastmod: 2026-12-24T08:50:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "Statistics"
    - "Python"
keywords:
    - "agent evaluation"
    - "evals"
    - "confidence interval"
    - "Wilson"
image: "cover-en.jpg"
toc: true
links:
  - title: "Wilson score interval"
    description: "The formula used in the lab, explained."
    website: https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval
---

## The problem: "it feels better"

You change a sentence in the prompt. You try it five times, four work. Before, three worked. Better?

With five trials you do not know. An agent does not always give the same answer, so each trial is a bit like flipping a biased coin. Four heads out of five can easily happen with yesterday's coin too.

## What you need to measure

```mermaid
flowchart LR
    C["ico:documento Real tasks<br/>with a known outcome"] --> A["ico:ingranaggi Agent A"]
    C --> B["ico:ingranaggi Agent B"]
    A --> V["ico:lente Automated check"]
    B --> V
    V --> R["Percentage<br/>and margin of error"]
```

- **Real tasks.** Twenty requests taken from your own usage are worth more than a famous leaderboard.
- **An automated check.** Does the file exist? Does the test pass? Is the total right? If you have to read the output by hand, you will stop doing it after a week.
- **A margin.** Not "78%", but "between 76 and 87". The margin tells you how much to trust the number.

## Lab

Two agents whose true success rates we know: A succeeds 70% of the time, B succeeds 78%. Let's see when the trials manage to tell them apart. Save this as `voto.py`:

```python
import math
import random

def wilson(ok, n, z=1.96):
    p = ok / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    d = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - d, c + d

rng = random.Random(7)
VERO = {"A": 0.70, "B": 0.78}        # in reality we do not know them

print("prove    A            B            intervalli separati")
for n in (10, 50, 200, 1000):
    r = {k: wilson(sum(rng.random() < p for _ in range(n)), n)
         for k, p in VERO.items()}
    a, b = r["A"], r["B"]
    print(f"{n:5}  {a[0]:4.0%}-{a[1]:4.0%}    {b[0]:4.0%}-{b[1]:4.0%}    {a[1] < b[0]}")

def vince_il_peggiore(n, giri=20000):
    k = 0
    for _ in range(giri):
        a = sum(rng.random() < VERO["A"] for _ in range(n))
        b = sum(rng.random() < VERO["B"] for _ in range(n))
        k += a > b
    return k / giri

print(f"\nCon 10 prove il peggiore arriva primo nel {vince_il_peggiore(10):.0%} dei casi.")
print(f"Un compito che riesce al 78%, ripetuto 5 volte di fila: {0.78 ** 5:.0%}.")
```

Run it with `python3 voto.py`:

```text
prove    A            B            intervalli separati
   10   72%-100%     49%- 94%    False
   50   63%- 86%     63%- 86%    False
  200   63%- 75%     76%- 87%    True
 1000   67%- 73%     75%- 80%    True

Con 10 prove il peggiore arriva primo nel 25% dei casi.
Un compito che riesce al 78%, ripetuto 5 volte di fila: 29%.
```

With ten trials, A looks **better** than B. With fifty, they look identical. Only at two hundred do the intervals separate. And with ten trials each, the worse agent comes out ahead one time in four.

The gap between the two is eight percentage points, which is not small. For smaller differences you need many more trials.

## The last line

An agent that succeeds 78% of the time sounds good. But if you use it every day, a different question matters: **does it succeed every time?** Five times in a row, only 29%. For a job you want to leave unattended, that is the number that counts.

Two traps to wrap up:

- **Teaching to the test.** If you tweak the prompt until it passes those twenty tasks, you have only fit those twenty. Keep a few aside that you never look at.
- **Letting another model grade it.** You can do that, but first check it against your own judgment on fifty or so cases.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Two hundred trials for every change is a lot. Is there a trick?</summary>
<p>Run the exact same tasks on A and B, and look only at the ones where the outcome changes. That removes the noise between easy and hard tasks, and cuts down the number of trials you need. Running locally, tests can also run overnight and only cost electricity.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Measuring is the boring part, and it is what separates an experiment from a hunch. Twenty tasks in a text file are already a better start than any leaderboard.

With that, the series is complete: a loop, clear tools, selective memory, a cage, checks, and a grade. The only piece left is the model itself. To run it on your own computer, see the series [A model on your PC]({{< relref "post/modello-in-locale-la-serie" >}}).

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
