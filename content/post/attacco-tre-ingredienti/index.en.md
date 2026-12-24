---
title: "Three harmless powers that steal everything together"
description: "Reading email, opening web pages, sending messages. On their own they are fine. A twenty-line program finds the combinations you should never turn on."
slug: "attacco-tre-ingredienti"
date: 2026-12-24T08:13:00+01:00
lastmod: 2026-12-24T08:13:00+01:00
categories:
    - Security
tags:
    - "Agents"
    - "Security"
    - "Python"
keywords:
    - "lethal trifecta"
    - "data exfiltration"
    - "agent security"
    - "MCP"
image: "cover-en.jpg"
toc: true
links:
  - title: "The lethal trifecta"
    description: "Simon Willison's post that gave the problem its name."
    website: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
---

## The problem: every toggle, on its own, makes sense

In the assistant's settings there are plenty of toggles. Email access: handy. Web browsing: sure. Calendar, documents: why not. None of them, taken on its own, looks
scary.

It is like kitchen chemistry: two harmless bottles, mixed together, release a gas.

## The three ingredients

To steal something through an agent you need three conditions **at the same time**. Simon Willison called them the *lethal trifecta*:

1. **private data**: something worth stealing;
2. **untrusted text**: the place where the attacker writes their instructions;
3. **a way out**: a channel to send the loot back.

```mermaid
flowchart LR
    E["ico:posta Untrusted text<br/>carries the instructions"] --> A["ico:ingranaggi Agent"]
    D["ico:database Private data"] --> A
    A --> U["ico:globo Way out"]
    U --> L["ico:attaccante Attacker"]
    style L fill:#fde2e4,stroke:#e63946
```

Remove any single one of them and the theft cannot finish. That is good news: you do not have to win on every front, one is enough.

## The hidden labels

The tricky part is figuring out which ingredients each tool brings, because some of them bring two.

- **Email** is private, yet anyone can write into it.
- **Calendar** too: a stranger can send you an invite.
- **Opening a web page** looks like read-only. Yet the requested URL hits a server, and you can pack data into a URL. It is also a way out.

## Lab

Six everyday tools, labeled, and every possible combination. Save this as `ingredienti.py`:

```python
from itertools import combinations

# What each tool brings with it
STRUMENTI = {
    "leggi_posta":     {"dati privati", "testo di estranei"},
    "leggi_documenti": {"dati privati"},
    "apri_pagina_web": {"testo di estranei", "uscita"},
    "manda_posta":     {"uscita"},
    "calcolatrice":    set(),
    "calendario":      {"dati privati", "testo di estranei"},
}
TRE = {"dati privati", "testo di estranei", "uscita"}

def analizza(scelti):
    ha = set().union(*(STRUMENTI[s] for s in scelti))
    return TRE <= ha, TRE - ha

for scelti in (["leggi_documenti", "calcolatrice"],
               ["leggi_posta", "calcolatrice"],
               ["leggi_posta", "manda_posta"],
               ["leggi_documenti", "apri_pagina_web"]):
    male, manca = analizza(scelti)
    print(f"{' + '.join(scelti):34} "
          f"{'PERICOLO' if male else 'ok, manca: ' + ', '.join(sorted(manca))}")

print()
for n in range(1, len(STRUMENTI) + 1):
    c = list(combinations(STRUMENTI, n))
    k = sum(analizza(x)[0] for x in c)
    print(f"{n} strumenti: {k:2} combinazioni pericolose su {len(c):2}  ({k / len(c):.0%})")
```

Run it with `python3 ingredienti.py`:

```text
leggi_documenti + calcolatrice     ok, manca: testo di estranei, uscita
leggi_posta + calcolatrice         ok, manca: uscita
leggi_posta + manda_posta          PERICOLO
leggi_documenti + apri_pagina_web  PERICOLO

1 strumenti:  0 combinazioni pericolose su  6  (0%)
2 strumenti:  5 combinazioni pericolose su 15  (33%)
3 strumenti: 14 combinazioni pericolose su 20  (70%)
4 strumenti: 14 combinazioni pericolose su 15  (93%)
5 strumenti:  6 combinazioni pericolose su  6  (100%)
6 strumenti:  1 combinazioni pericolose su  1  (100%)
```

With two tools, one combination in three is dangerous. With three, **70%**. From four up, practically all of them.

That is why "let's connect everything and see how it goes" is not a strategy. Convenience grows one step at a time; danger flips on all at once.

## How to use this in practice

- **Multiple agents instead of one.** One reads the web and never sees your data. Another sees your data and cannot reach the network. Only what you approve crosses between them.
- **A narrow way out.** "Send email" becomes "send email **to me**". The third ingredient almost disappears.
- **Re-check on every addition.** Six labels fit on a sticky note. When you hook up a new tool, check what it completes.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Does removing one ingredient protect against everything?</summary>
<p>It protects against <strong>data theft</strong>. An agent with no way out can still be pushed into deleting or modifying something. For that you need the other controls: the sandbox,
confirmations, and tight permissions.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The security of an agent is not the sum of the security of its tools. It is a property of the combination, and has to be looked at as a whole.

The third condition, the way out, loves to hide. In the [next chapter]({{< relref "post/attacco-immagine" >}}) it is an image that nobody clicked.

The full map is on the
[series page]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
