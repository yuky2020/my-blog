---
title: "Forcing a model to write valid JSON"
description: "Asking nicely works almost every time, and 'almost' breaks programs. How to take away the model's ability to misplace a comma."
slug: "agente-json-valido"
date: 2026-12-24T08:10:00+01:00
lastmod: 2026-12-24T08:10:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "JSON"
    - "Python"
keywords:
    - "structured output"
    - "constrained decoding"
    - "grammatica"
    - "JSON Schema"
image: "cover-en.jpg"
toc: true
links:
  - title: "JSON Schema"
    description: "The language for describing the shape of a JSON document."
    website: https://json-schema.org/learn/getting-started-step-by-step
---

## The problem: the extra comma

The program expects this:

```json
{"azione": "accendi", "stanza": "cucina"}
```

The model replies "Sure! Here is the JSON:" and then the JSON. Or it forgets a quote. Or it invents a room called "living room" that does not exist in the house. The prompt says "reply **only** with JSON", in bold. It is not enough, because that is a request, not a constraint.

## Where to step in

A model does not write a sentence. At every step it assigns a score to **every** possible piece of text, and then one gets picked. Between scoring and picking there is a gap, and our program can slip right in there.

```mermaid
flowchart LR
    M["ico:ingranaggi Model"] -- "a score for every piece" --> F["ico:regole Mask"]
    F -- "only allowed pieces remain" --> S["Choice"]
    S --> T["ico:documento Text"]
    T -- "what can come next?" --> F
```

After `{"azione": "`, only `accendi` or `spegni` can follow. Everything else is zeroed out before the pick. The model keeps its preferences, but it can only express them among legal moves. This is called **constrained decoding**.

Programs that run models locally usually support it: you hand them a schema or a grammar, and they build the mask.

## Lab

A fake model that knows the answer but wanders off now and then. First unrestricted, then with the mask. Save this as `vincolo.py`:

```python
import json
import random

SCHEMA = {"azione": ["accendi", "spegni"], "stanza": ["cucina", "studio"]}

# All allowed outputs: there are only a few here, so we list them.
VALIDE = [json.dumps({"azione": a, "stanza": s})
          for a in SCHEMA["azione"] for s in SCHEMA["stanza"]]
ALFABETO = sorted(set("".join(VALIDE)) | set("!?xyz\n"))

def voti(testo, rng):
    """Finto modello: preferisce il testo giusto, ma ogni tanto divaga."""
    v = {c: rng.random() for c in ALFABETO}
    for ok in VALIDE:
        if ok.startswith(testo) and len(ok) > len(testo):
            v[ok[len(testo)]] += 0.55
    return v

def ammessi(testo):
    return {ok[len(testo)] for ok in VALIDE
            if ok.startswith(testo) and len(ok) > len(testo)}

def genera(rng, vincolo):
    testo = ""
    while len(testo) < 60 and testo not in VALIDE:
        v = voti(testo, rng)
        if vincolo:
            v = {c: p for c, p in v.items() if c in ammessi(testo)}
        testo += max(v, key=v.get)
    return testo

for vincolo in (False, True):
    rng = random.Random(4)
    uscite = [genera(rng, vincolo) for _ in range(500)]
    buone = sum(u in VALIDE for u in uscite)
    print(f"vincolo={vincolo!s:5}  valide {buone}/500  es. {uscite[0]!r}")
```

Run it with `python3 vincolo.py`:

```text
vincolo=False  valide 10/500  es. '{"azione": "accendi", "stanza": "cucigeuz\nxxe}iipzpxd,{cscz\n'
vincolo=True   valide 500/500  es. '{"azione": "accendi", "stanza": "cucina"}'
```

Unrestricted, it gets **10 out of 500** right. With the mask, 500 out of 500. The model is the same: we just closed off the wrong roads. A real model makes far fewer mistakes than ours, but the logic holds. A tiny probability, multiplied across every character, stops being tiny.

Here there are only four valid answers, so we list them all. With a real schema there are infinitely many, and instead of a list there is a state machine tracking where you are in the grammar.

## What it does not guarantee

- **That it is true.** `{"stanza": "cucina"}` is valid even if you asked for the study. The shape is safe; the content still needs checking.
- **That there is an escape hatch.** If the schema has no "I didn't understand" option, the model will pick a room at random. Always add a value for uncertainty.
- **That it finishes.** If it runs out of room halfway through, the JSON comes back truncated.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Isn't it enough to check afterwards and ask again?</summary>
<p>Often yes, and it is the simplest option with an external service. It costs an extra round trip on every error, and with a small model there are plenty of errors. Locally the mask is almost free, so it pays to use it.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When a component can get something wrong, you have two choices: beg it not to, or make the mistake impossible. The second is almost always shorter.

Now the agent speaks cleanly. But the conversation grows, and sooner or later it will not fit anymore. In the [next chapter]({{< relref "post/agente-memoria" >}}), we have to choose what to forget.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
