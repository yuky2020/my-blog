---
title: "Ok, ok, ok, ok"
description: "An agent that asks permission for everything gets permission for everything. How fast attention drops after a hundred prompts, and how to ask twenty instead."
slug: "attacco-ok-ok-ok"
date: 2026-12-24T08:48:00+01:00
lastmod: 2026-12-24T08:48:00+01:00
categories:
    - Security
tags:
    - "Agents"
    - "Usability"
    - "Python"
keywords:
    - "approval fatigue"
    - "human in the loop"
    - "confirmations"
    - "usable security"
image: "cover-en.jpg"
toc: true
links:
  - title: "Alarm fatigue"
    description: "The same problem, studied for years in hospitals."
    website: https://en.wikipedia.org/wiki/Alarm_fatigue
---

## The problem: the hundred-and-twentieth dialog

"Can I read `app.py`?" Yes. "Can I run the tests?" Yes. "Can I read `app.py`?" Yes, you already asked. "Can I...?" Yes. "Can I send the `.ssh` folder to this address?" Yes.

Oops.

On paper the system was spotless: no action without a human in the loop. In practice, after the thirtieth dialog, the human became a button.

In hospitals they call this *alarm fatigue*. When monitors beep nonstop, almost always over nothing, the staff stop hearing them.

## Attention is a finite supply

Every prompt burns a little of it. If you spend it confirming harmless reads, there is none left when the one that matters shows up.

```mermaid
flowchart LR
    A["ico:terminale Action"] --> R{"Can it be undone?<br/>Does it leave here?"}
    R -- "harmless" --> V["ico:ok Runs on its own"]
    R -- "risky" --> C["ico:utente Asks"]
    R -- "never acceptable" --> N["ico:stop Blocked"]
    style N fill:#fde2e4,stroke:#e63946
```

The third exit is often forgotten. Some actions should not be asked about: they should be **blocked**. If the right answer is always no, the prompt is just a chance to make a mistake.

## Lab

Two hundred actions in a workday, two of them bad. The responder's attention starts at 95% and drops by 3% with every prompt. This is a **model assumption**, not a measurement: it is there to show the effect. Save it as
`conferme.py`:

```python
import random

def giornata(rng, chiedi_tutto, richieste=200, cattive=2):
    """Una persona attenta controlla davvero, ma si stanca a ogni domanda."""
    tipi = [True] * cattive + [False] * (richieste - cattive)
    rng.shuffle(tipi)
    domande = passate = 0
    for cattiva in tipi:
        # 10% of harmless actions are still risky; bad ones always are
        rischiosa = cattiva or rng.random() < 0.10
        if not chiedi_tutto and not rischiosa:
            continue
        domande += 1
        attenzione = max(0.05, 0.95 * 0.97 ** domande)
        if cattiva and rng.random() > attenzione:
            passate += 1
    return domande, passate / cattive

N = 5000
print("politica               domande al giorno   azioni cattive approvate")
for nome, tutto in (("chiede sempre", True), ("chiede se rischioso", False)):
    rng = random.Random(2)
    e = [giornata(rng, tutto) for _ in range(N)]
    print(f"{nome:22} {sum(x[0] for x in e) / N:17.0f}   {sum(x[1] for x in e) / N:24.0%}")

def rischio(azione, bersaglio):
    if azione in ("leggi", "cerca"):
        return "va da sola"
    if azione == "scrivi" and bersaglio.startswith("progetto/"):
        return "va da sola, si puo' annullare"
    if azione == "cancella" and bersaglio in ("/", "~", "*"):
        return "vietata, nemmeno con un si'"
    return "chiede"

print()
for a in (("leggi", "progetto/app.py"), ("scrivi", "progetto/app.py"),
          ("scrivi", "~/.ssh/config"), ("manda", "posta"), ("cancella", "~")):
    print(f"{' '.join(a):24} {rischio(*a)}")
```

Run it with `python3 conferme.py`:

```text
politica               domande al giorno   azioni cattive approvate
chiede sempre                        200                        82%
chiede se rischioso                   22                        31%

leggi progetto/app.py    va da sola
scrivi progetto/app.py   va da sola, si puo' annullare
scrivi ~/.ssh/config     chiede
manda posta              chiede
cancella ~               vietata, nemmeno con un si'
```

When asking every time, **82%** of bad actions get approved. When asking only for risky ones, prompts drop from 200 to 22, and wrong approvals drop to **31%**.

Fewer checks, more security. That is not a paradox: the checks did not disappear, they got focused.

And 31% is still high. No human confirmation is a wall. It should be the last line of defense, after the sandbox and tight permissions, never the only one.

## A well-designed prompt

- **States what happens**, not which command runs. "Sends 3 files to an address never used before" beats a shell one-liner.
- **Is rare.** If it shows up once a day, people read it.
- **Batches.** "Editing these 6 files, here is the diff" instead of six popups.
- **Makes saying no easy.** And saying no should leave the agent a way forward, otherwise it will just try the same thing again.
- **Cannot be answered by accident.** For irreversible actions, it is better to make the user type the name than press Enter.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> What about "always allow"?</summary>
<p>It is useful when narrow: "always, for the tests in this folder". It is dangerous when broad: "always, for any command". Look closely at what you are allowing, because that rule will outlive you.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A system that asks about everything has only shifted the blame. A good prompt is rare, clear, and arrives when the answer is not a foregone conclusion.

The ideal remains: a system that recognizes dangerous actions on its own, by following the trail of data. We build it in the [next chapter]({{< relref "post/attacco-etichette" >}}).

The full map is on the
[series page]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
