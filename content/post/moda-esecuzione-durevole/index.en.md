---
title: "Restarting from the exact point where the power went out"
description: "The customer paid, then the server shut down. Redo everything and they pay twice. Durable execution keeps a journal and rereads instead of redoing."
slug: "moda-esecuzione-durevole"
date: 2026-12-24T08:39:00+01:00
lastmod: 2026-12-24T08:39:00+01:00
categories:
    - Software
tags:
    - "Distributed Systems"
    - "Reliability"
    - "Python"
keywords:
    - "durable execution"
    - "workflow"
    - "idempotenza"
    - "retry"
    - "saga"
image: "cover-en.jpg"
toc: true
links:
  - title: "Idempotence"
    description: "The concept everything else rests on."
    website: https://en.wikipedia.org/wiki/Idempotence
---

## The problem: halfway there

An order has two steps: charge the card, ship the parcel. Between the first and the second the server shuts down. On restart, what do you do?

- **Nothing**: the customer paid and receives nothing.
- **Everything again**: the customer pays twice.

Anyone who has written serious applications knows the homemade remedy: a `stato` column, a program that every minute looks for half-done orders, a queue, and many forgotten cases. Two lines of logic become a system.

## The journal of steps

**Durable execution**, found in many products today, proposes another way. You write normal code, top to bottom. Every important step, as soon as it finishes, is written to disk with its result.

If everything collapses, the program restarts **from the first line**. But when it meets a step already recorded it doesn't run it: it **rereads the result** and carries on.

```mermaid
flowchart LR
    I["ico:orologio Restart"] --> A{"Charge<br/>in the journal?"}
    A -- "yes: ricevuta-501" --> S{"Shipment<br/>in the journal?"}
    A -- "no" --> E["Run and record"]
    S -- "no" --> F["ico:pacchetto Run and record"]
    F --> O["ico:ok Done"]
```

It looks as if the program fell asleep and woke up at the same point. In reality it walked the road again quickly, on rails already laid.

## Lab

An order, a crash halfway, a second attempt. Save it as `ordine.py`:

```python
import json
from pathlib import Path
from tempfile import mkdtemp

class Crollo(Exception):
    pass

class Flusso:
    """Esegue i passi una volta sola, annotando ogni risultato su disco."""
    def __init__(self, diario):
        self.diario = diario
        self.fatti = {}
        if diario.exists():
            for r in diario.read_text().splitlines():
                nome, esito = json.loads(r)
                self.fatti[nome] = esito

    def passo(self, nome, funzione):
        if nome in self.fatti:
            print(f"   {nome}: gia' fatto, rileggo {self.fatti[nome]!r}")
            return self.fatti[nome]
        esito = funzione()
        with self.diario.open("a") as f:
            f.write(json.dumps([nome, esito]) + "\n")
        print(f"   {nome}: eseguito -> {esito!r}")
        return esito

MONDO = {"addebiti": 0, "spedizioni": 0}
corrente_ok = False

def addebita():
    MONDO["addebiti"] += 1
    return "ricevuta-501"

def spedisci():
    if not corrente_ok:
        raise Crollo("salta la corrente")
    MONDO["spedizioni"] += 1
    return "pacco-77"

def ordine(flusso):
    ricevuta = flusso.passo("addebito", addebita)
    pacco = flusso.passo("spedizione", spedisci)
    return f"{ricevuta} e {pacco}"

diario = Path(mkdtemp()) / "ordine-1.log"
for tentativo in (1, 2):
    print(f"tentativo {tentativo}")
    try:
        print("   finito:", ordine(Flusso(diario)))
    except Crollo as e:
        print("   CROLLO:", e)
        corrente_ok = True
print(MONDO)
```

Run it with `python3 ordine.py`:

```text
tentativo 1
   addebito: eseguito -> 'ricevuta-501'
   CROLLO: salta la corrente
tentativo 2
   addebito: gia' fatto, rileggo 'ricevuta-501'
   spedizione: eseguito -> 'pacco-77'
   finito: ricevuta-501 e pacco-77
{'addebiti': 1, 'spedizioni': 1}
```

The `ordine` function is three lines long, and knows nothing about crashes. On the second round the charge is **reread**: one charge, one shipment.

## The crack, and its patch

There is an exposed instant. The charge succeeds, and the power goes **before** writing to the journal. On restart the step looks as if it never happened, and the customer pays twice.

The journal alone can't close that gap. You need help from the other side: along with the request you send an **order number that is always the same**. "Charge 30 euros, operation ordine-1". If they receive it twice, the second time they
answer "already done". It is called **idempotency**, and serious payment services offer it.

The other rule: the code between one step and the next has to behave the same way every time. If it decides based on the clock or a random number, on the second round it can take another path, and the journal no longer matches. So the time too must be taken
inside a step.

## Why now

Because of agents. An agent that works for an hour makes dozens of slow, expensive calls, and each one can fail. Starting from scratch at the fortieth step means paying for everything again, and getting answers **different** from the first ones. The journal is the natural solution.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Do I need a dedicated product?</summary>
<p>For a simple case no: a table with step and result goes a long way. Products add what is boring to write: waits of several days, retries with growing pauses, a page to see where everything stopped.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A reliable system isn't one that doesn't fall. It is one that, getting back up, knows what it had already done.

The journal proves what happened. And who proves that a text was written by a machine? In the [next chapter]({{< relref "post/moda-filigrana" >}}) a signature is hidden among the words.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
