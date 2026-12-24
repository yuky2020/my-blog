---
title: "The agent that forgot the rule"
description: "After an hour of work an agent starts ignoring the first instruction. It is not disobedience: that line is simply gone."
slug: "agente-memoria"
date: 2026-12-24T08:15:00+01:00
lastmod: 2026-12-24T08:15:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "LLM"
    - "Python"
keywords:
    - "context window"
    - "compaction"
    - "agent memory"
    - "context engineering"
image: "cover-en.jpg"
toc: true
links:
  - title: "Building effective agents"
    description: "Simple designs for agents that last."
    website: https://www.anthropic.com/engineering/building-effective-agents
---

## The problem: twenty steps later

"Tidy up the disk, but never delete the photos folder." The agent starts off fine. Twenty steps later the photos folder is gone, and it is genuinely pleased with itself.

A model has no memory of its own. It only knows what is in the text for this turn, and that text has a maximum length: the **context window**. Every file read, every error, every reply fills it up. When it overflows, something has to go.

## What gets dropped

The most obvious choice is to drop the oldest messages. It is also the worst one, because the important things are usually at the top of the conversation: the request and the prohibitions.

```mermaid
flowchart TB
    S["ico:documento Conversation too long"] --> A["Blind truncation"]
    S --> B["Summary"]
    A --> A1["ico:bug The rule is gone"]
    B --> B1["ico:regole Rules: intact"]
    B --> B2["Middle: summarized"]
    B --> B3["Recent steps: intact"]
    style A1 fill:#fde2e4,stroke:#e63946
```

The alternative is to handle three parts in three different ways:

- **the rules** stay word for word;
- **the middle** becomes a summary: what was done matters, not how;
- **the recent steps** stay intact, because the work is still happening there.

## Lab

Twenty steps, a sixty-word window, and a rule at the top. Save this as `memoria.py`:

```python
FINESTRA = 60          # how many words fit in the "context"

STORIA = ["REGOLA: non cancellare mai la cartella foto"] + [
    f"passo {n}: ho controllato il file numero {n} e non c'era niente di strano"
    for n in range(1, 21)]

def parole(righe):
    return sum(len(r.split()) for r in righe)

def taglia(storia):
    """Butta i messaggi piu' vecchi finche' ci sta."""
    s = list(storia)
    while parole(s) > FINESTRA:
        s.pop(0)
    return s

def riassumi(storia):
    """Tiene le regole, riassume il mezzo, lascia intatti gli ultimi."""
    regole = [r for r in storia if r.startswith("REGOLA")]
    resto = [r for r in storia if not r.startswith("REGOLA")]
    ultimi = resto[-3:]
    vecchi = resto[:-3]
    return regole + [f"RIASSUNTO: {len(vecchi)} file controllati, tutti a posto"] + ultimi

for nome, s in [("intera", STORIA), ("tagliata", taglia(STORIA)),
                ("riassunta", riassumi(STORIA))]:
    regola = any("non cancellare" in r for r in s)
    print(f"{nome:10} {parole(s):4} parole  ci sta: {parole(s) <= FINESTRA!s:5}  "
          f"ricorda la regola: {regola}")
print()
print("\n".join(riassumi(STORIA)))
```

Run it with `python3 memoria.py`:

```text
intera      287 parole  ci sta: False  ricorda la regola: True
tagliata     56 parole  ci sta: True   ricorda la regola: False
riassunta    56 parole  ci sta: True   ricorda la regola: True

REGOLA: non cancellare mai la cartella foto
RIASSUNTO: 17 file controllati, tutti a posto
passo 18: ho controllato il file numero 18 e non c'era niente di strano
passo 19: ho controllato il file numero 19 e non c'era niente di strano
passo 20: ho controllato il file numero 20 e non c'era niente di strano
```

Both shortened versions take up **the same 56 words**. One remembers the rule, the other does not. Space was not the problem: the selection was.

In the lab, rules are recognized because they start with `REGOLA`. That is a trick, but the principle holds outside it too: a permanent instruction belongs in its own place, not scattered inside the chat.

## What you still lose

- **Details from the middle.** If step 7 had a useful version number, the summary may have dropped it. Anything worth keeping should be written to a file, and a file can always be read again.
- **Mistakes already made.** An overly optimistic summary erases failed attempts, so the agent repeats them.
- **Trust in the summary.** If a model writes it, it can contain errors. From that point on, those errors become "facts".

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Doesn't the problem disappear with huge context windows?</summary>
<p>It moves. A larger window costs memory and time on every turn. And a single piece of information buried in a hundred thousand words can still be missed even when it is technically there. Keeping the text short remains a good habit.</p>
</details>
{{< /rawhtml >}}

## Conclusion

If a rule must not be forgotten, it cannot live only in a conversation. Better yet, make it a hard limit in the program instead of a rule: an agent without permission to delete the photos can safely forget the prohibition.

Among the things to remember are your own documents, which will never all fit in the window. In the [next chapter]({{< relref "post/agente-cercare-appunti" >}}) the agent learns how to search them.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
