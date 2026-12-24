---
title: "The package that only existed in the model's head"
description: "A model recommends a made-up library. Someone actually registers it, with malicious code inside. How to stop an agent before it hits install."
slug: "attacco-pacchetti-inventati"
date: 2026-12-24T08:38:00+01:00
lastmod: 2026-12-24T08:38:00+01:00
categories:
    - Security
tags:
    - "Agents"
    - "Supply chain"
    - "Python"
keywords:
    - "slopsquatting"
    - "package hallucination"
    - "typosquatting"
    - "PyPI"
    - "npm"
image: "cover-en.jpg"
toc: true
links:
  - title: "We Have a Package for You!"
    description: "The study that measured the phenomenon."
    website: https://arxiv.org/abs/2406.10279
---

## The problem: such a believable name

"To read that file, use `fast-yaml-parser`." Sounds great. Does not exist.

This is not rare. A study presented in 2025 analyzed over two million packages recommended by various models: **nearly one in five did not exist**. With commercial models the rate was
much lower, around 5%. Today the numbers are probably different, yet the mechanism remains.

The detail that opens the door is something else. Many made-up names **keep coming back the same**: ask the same question again and you get the same invention. So you can predict which name to register.

```mermaid
flowchart LR
    M["ico:ingranaggi Model<br/>invents a name"] --> A["ico:attaccante Attacker<br/>registers it"]
    A --> R["ico:pacchetto Public registry"]
    M --> G["ico:terminale Agent<br/>installs that name"]
    R --> G
    G --> X["ico:bug Malicious code on your machine"]
    style X fill:#fde2e4,stroke:#e63946
```

This phenomenon has been dubbed *slopsquatting*. It is a cousin of *typosquatting*, which counts on typing mistakes. Here, the machine makes the mistake.

## Why it is worse with agents

A person copies the command, maybe looks up the package, maybe notices it only has twelve downloads. An agent installs it and moves on. And in many ecosystems, installation can **execute code** right away, before
anyone even uses the library.

## Lab

A fake registry and five names proposed by an agent. One function makes the call. Save this as `installa.py`:

```python
import difflib

# A fake registry: name -> (days alive, downloads per month)
ARCHIVIO = {"requests": (5300, 900_000_000), "numpy": (6900, 600_000_000),
            "pyyaml": (6800, 500_000_000), "flask-login": (4900, 9_000_000),
            "fast-yaml-parser": (6, 310), "reqeusts": (12, 45)}
# What the project already uses, chosen by a human
BLOCCATI = {"requests", "numpy", "pyyaml"}

def giudica(nome):
    if nome in BLOCCATI:
        return "ok", "gia' nel progetto"
    if nome not in ARCHIVIO:
        return "FERMO", "non esiste: il modello l'ha inventato"
    simile = difflib.get_close_matches(nome, BLOCCATI, 1, 0.8)
    if simile:
        return "FERMO", f"troppo simile a {simile[0]!r}"
    giorni, scarichi = ARCHIVIO[nome]
    if giorni < 90 or scarichi < 1000:
        return "FERMO", f"nato {giorni} giorni fa, {scarichi} scaricamenti"
    return "chiedi", "sembra serio, ma lo decide una persona"

for nome in ("requests", "flask-login", "yaml-validator-pro",
             "fast-yaml-parser", "reqeusts"):
    print("{:20} {:7} {}".format(nome, *giudica(nome)))
```

Run it with `python3 installa.py`:

```text
requests             ok      gia' nel progetto
flask-login          chiedi  sembra serio, ma lo decide una persona
yaml-validator-pro   FERMO   non esiste: il modello l'ha inventato
fast-yaml-parser     FERMO   nato 6 giorni fa, 310 scaricamenti
reqeusts             FERMO   troppo simile a 'requests'
```

The rules are trivial, and together they let through automatically **only what a human had already chosen**. Everything else stops or asks.

Notice `flask-login`: it is a real, widely used package, and the program still asks. That is intentional. Adding a new dependency is a project decision, not a technical detail.

The age and download counts are thresholds to tune. And they are not proof: downloads can be inflated, and an old package can be sold or hijacked.

## In practice

- **Lockfiles** with hashes: the agent installs from there, and any addition shows up in code review.
- **A cooldown.** Some package managers let you ignore versions published only a few days ago. Many malicious packages get caught and pulled during that exact window.
- **The sandbox.** If installation runs with no internal network access and no secrets, the blast radius shrinks drastically.
- **No install scripts**, wherever you can disable them.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> If the made-up package does not exist, what is the harm?</summary>
<p>None, today: the command fails. The harm comes tomorrow, if someone registers it and the command is still sitting in a guide, a forum post, or a script.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A plausible name is not information. Before installing, the question is not "does it sound good?" but "who chose it?".

At least a malicious package leaves traces on disk. In the [next chapter]({{< relref "post/attacco-memoria" >}}) the attack hides somewhere cozier: the agent's memories.

The full map is on the
[series page]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
