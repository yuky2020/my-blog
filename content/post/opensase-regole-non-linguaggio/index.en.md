---
title: "The rule with the typo"
description: "One misspelled field and the firewall lets everything through, without saying so. Why OpenSASE rules are data and not a language, and why they reject what they don't know."
slug: "opensase-regole-non-linguaggio"
date: 2026-12-23T20:00:00+01:00
lastmod: 2026-12-23T20:00:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Policy
    - JSON
    - Firewall
keywords:
    - "policy as code"
    - "validazione JSON"
    - "JSON Schema"
    - "firewall"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0005"
    description: "The rule language."
    website: https://yuky2020.github.io/opensase/adr/0005-policy-language/
---

## The problem: the rule that does nothing

An administrator wants to block a site. They write the rule, save it, the system answers "ok". The site
keeps opening.

The rule said `azzione` instead of `azione`. The program read the
fields it knew, ignored the odd one and used the default: allow. No error, no warning.

In a recipe app it's an annoyance. In a firewall it's an open door that everyone believes is shut.

## The temptation: a language

OpenSASE rules decide on every connection and every DNS name. To write them, one could have taken three
routes more powerful than a simple list:

- a **generic policy engine**, with a logic language of its own;
- an **expression language**, smaller and with bounded execution;
- a **language invented for the purpose**.

All of them let you express almost anything. And that's where the bill comes from. The same rules run in
three places: on the phone, on the Edge and on the Control Plane. An interpreter would have to be carried into
all three, including the Android app, where space and memory matter. And a language that allows loops can
take an unpredictable time, right on the path of every packet.

Then there's a less technical reason. The portal shows rules in a form with checkboxes and menus. Turning a
form into code is easy. Turning arbitrary code into a form is not.

## The choice: data, not programs

Rules are a JSON document with fixed fields. A single evaluator, written in Go, is compiled into all the
components: they can't interpret the same rule in two ways.

```mermaid
flowchart LR
    A["ico:utente Administrator<br/>form or command line"] --> C{"Compilation<br/>fields, networks, references"}
    C -- "error with the name<br/>of the field" --> A
    C -- "valid" --> F["ico:documento Signed rules"]
    F --> T["ico:telefono Client"]
    F --> E["ico:server Edge"]
    style C fill:#fde2e4,stroke:#e63946
```

Before being saved, the rule is **compiled**. The Control Plane checks that the networks exist, that the
ports are within limits, that references point to something. If it finds a problem it answers with the exact
path, for example `web.rules[0].domains`.

And above all it **rejects the fields it doesn't know**. In Go it's one line, `DisallowUnknownFields`, but
it's not the default behaviour: you have to ask for it.

## Strict on write, tolerant on read

Here there's a subtlety. The Control Plane rejects unknown fields, but an older Client **ignores** them. It
looks like a contradiction, but these are two different situations.

Whoever writes has a person in front of them who can fix things. Whoever reads receives a document already
checked and signed: if it doesn't know a field, it's because the field is newer than it is.

A rule for developers follows: every new field must be defined so that ignoring it is **safe**. If that's
not possible, the Control Plane has to hold it back until all the Edges understand it.

## What it doesn't cover

- **Sensible mistakes.** If you block `giochi.example` but the site is `gioco.example`, the rule is valid and
  useless. No compiler knows your intentions.
- **Complicated logic.** "Allow only if the ticket is open and it's the night shift" can't be written. If one
  day it were needed, the decision provides for a translator on the Control Plane, not an interpreter on the
  Edge.
- **The cost for developers.** Every new capability requires touching the code, the schema and the checks.

## Lab

Two readers of the same broken rule. Save it as `regola.py`:

```python
import json

CAMPI = {"id", "domini", "azione"}


def indulgente(testo):
    """Legge i campi che conosce e ignora gli altri."""
    r = json.loads(testo)
    return {"domini": r.get("domini", []), "azione": r.get("azione", "consenti")}


def severo(testo):
    """Un campo sconosciuto è un errore, con il suo nome."""
    r = json.loads(testo)
    for campo in r:
        if campo not in CAMPI:
            raise ValueError(f"rules[0].{campo}: campo sconosciuto")
    if r.get("azione") not in ("consenti", "blocca"):
        raise ValueError("rules[0].azione: valore mancante o non valido")
    return {"domini": r.get("domini", []), "azione": r["azione"]}


def decide(regola, host):
    if host in regola["domini"]:
        return regola["azione"]
    return "consenti"


# The administrator wanted to block a site, but typed "azzione"
regola = '{"id": "no-giochi", "domini": ["giochi.example"], "azzione": "blocca"}'

print("indulgente:", decide(indulgente(regola), "giochi.example"))
try:
    severo(regola)
except ValueError as errore:
    print("severo:     rifiutata,", errore)

giusta = regola.replace("azzione", "azione")
print("corretta:  ", decide(severo(giusta), "giochi.example"))
```

Run it with `python3 regola.py`:

```text
indulgente: consenti
severo:     rifiutata, rules[0].azzione: campo sconosciuto
corretta:   blocca
```

The first reader isn't
badly written: `get` with a default value is the style you find everywhere. The problem is that it turns an
error into a permit.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Isn't a JSON schema enough to check everything?</summary>
<p>It helps, and OpenSASE publishes one: the editor uses it to suggest fields and flag errors as you type. But
a schema describes shape, not meaning. It doesn't know whether a network is written correctly or whether the
app mentioned really exists. That's why the compiler keeps the last word.</p>
</details>
{{< /rawhtml >}}

## Conclusion

You pay for the power of a language every time someone has to understand what a rule does. A poorer format,
with clear errors, gives more, at least while it's enough.

One of these rules has a heavier effect than the others: `inspect`, which asks the Edge to open encrypted
traffic. That needs a very dangerous key. The [next chapter]({{< relref "post/opensase-chiave-ispezione" >}}) tells where we keep it.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
