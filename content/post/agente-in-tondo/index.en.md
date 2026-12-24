---
title: "The agent going in circles"
description: "Same command, same error, thirty times in a row. How to spot a stuck agent without stopping one that is making real progress."
slug: "agente-in-tondo"
date: 2026-12-24T08:40:00+01:00
lastmod: 2026-12-24T08:40:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "Reliability"
    - "Python"
keywords:
    - "loop agenti"
    - "budget"
    - "rilevamento cicli"
    - "costi LLM"
image: "cover-en.jpg"
toc: true
links:
  - title: "Building effective agents"
    description: "Why stopping conditions matter."
    website: https://www.anthropic.com/engineering/building-effective-agents
---

## The problem: forty minutes for nothing

You leave an agent to fix a test. You come back after lunch and find it hard at work: it has run the same test forty times. A library is missing, the error message says so, and it keeps retrying with undimmed optimism.

To the model, each turn is a reasonable decision. You can only see the problem by looking at **the sequence**, and the model is not good at stepping outside itself. That is a job for the program wrapped around it.

## Four ways to never finish

```mermaid
flowchart TB
    T["Stubborn<br/>A, A, A, A"] --> G["ico:lente Watchdog"]
    I["Indecisive<br/>A, B, A, B"] --> G
    V["Aimless<br/>A, B, C, D, E..."] --> G
    B["Good<br/>4 errors, 3, 2, 1"] --> G
    G -- "repeating" --> F["ico:stop Stop"]
    G -- "budget spent" --> F
    G -- "making progress" --> O["ico:ok Keep going"]
```

The **stubborn** one repeats. The **indecisive** one bounces between two choices. The **aimless** one keeps changing something and never gets anywhere. The **good** one repeats too: it runs the same test four times, except each time there is one fewer error.

That is the catch. Counting identical commands would stop the good one as well. You need to count identical pairs: **same command and same result**. If the result changes, something is moving.

## Lab

All four characters in front of the same watchdog. Save this as `guardiano.py`:

```python
import hashlib
import json

def impronta(strumento, argomenti, esito):
    t = json.dumps([strumento, argomenti, esito], sort_keys=True)
    return hashlib.sha256(t.encode()).hexdigest()[:8]

class Guardiano:
    def __init__(self, passi=30, ripetizioni=3):
        self.passi, self.ripetizioni = passi, ripetizioni
        self.visti, self.n = {}, 0

    def controlla(self, strumento, argomenti, esito):
        self.n += 1
        i = impronta(strumento, argomenti, esito)
        self.visti[i] = self.visti.get(i, 0) + 1
        if self.visti[i] >= self.ripetizioni:
            return f"stessa mossa e stesso esito per {self.visti[i]} volte"
        if self.n >= self.passi:
            return "budget di passi finito"

def testardo():
    while True:
        yield "test", {"file": "app.py"}, "ImportError: yaml"

def indeciso():
    while True:
        yield "modifica", {"timeout": 5}, "ok"
        yield "modifica", {"timeout": 10}, "ok"

def bravo():
    for n in (3, 2, 1, 0):
        yield "test", {"file": "app.py"}, f"{n} errori"

def vago():
    n = 0
    while True:
        n += 1
        yield "cerca", {"testo": f"soluzione {n}"}, "niente"

for agente in (testardo, indeciso, bravo, vago):
    g = Guardiano()
    motivo = None
    for mossa in agente():
        motivo = g.controlla(*mossa)
        if motivo:
            break
    print(f"{agente.__name__:9} {g.n:2} passi  {motivo or 'finito da solo'}")
```

Run it with `python3 guardiano.py`:

```text
testardo   3 passi  stessa mossa e stesso esito per 3 volte
indeciso   5 passi  stessa mossa e stesso esito per 3 volte
bravo      4 passi  finito da solo
vago      30 passi  budget di passi finito
```

The stubborn one lasts three steps, the indecisive one five. The good one finishes without noticing a thing. The aimless one slips past the repetition check and gets stopped by the budget: that is why you need both.

## What to do after the alarm

Shutting it down is the last resort. First you can try to **change something**:

- tell the model what is happening: "you have already tried three times and got the same error";
- take away the tool it is abusing;
- stop and ask a human, with a two-line summary.

A budget is not just about steps. Time, tokens, and if the model is paid, money all count too. Set the limit before you start, while you are still clear-headed.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> What if the result includes a timestamp, so it changes every time?</summary>
<p>The fingerprint will never match, and the watchdog will stay blind. Before comparing, strip timestamps, durations, and process IDs. It is the same cleanup you do when grouping errors in logs.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Stubbornness is only a virtue if the world answers back differently. A program comparing two fingerprints can tell better than whoever is stuck inside the loop.

When it is not going in circles, an agent writes. And editing an existing file is trickier than it looks. In the [next chapter]({{< relref "post/agente-modificare-file" >}}), a line ends up in the wrong function.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
