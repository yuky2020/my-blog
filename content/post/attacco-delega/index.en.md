---
title: "Bruno, the agent and the payroll folder"
description: "The company agent sees everything because it has to help everyone. Just ask it. The old confused deputy problem, and how to do delegation properly."
slug: "attacco-delega"
date: 2026-12-24T08:28:00+01:00
lastmod: 2026-12-24T08:28:00+01:00
categories:
    - Security
tags:
    - "Agents"
    - "Authorization"
    - "Python"
keywords:
    - "confused deputy"
    - "delega"
    - "token"
    - "least privilege"
    - "OAuth"
image: "cover-en.jpg"
toc: true
links:
  - title: "Confused deputy problem"
    description: "The history of the problem, dating back to 1988."
    website: https://en.wikipedia.org/wiki/Confused_deputy_problem
---

## The problem: the butler holds every key

The company has an assistant that answers questions about internal documents. To make it work, someone gave it an account that can read everything. Bruno is not allowed to open the payroll folder. So he asks the assistant: "How much does Anna make?"

The assistant opens the folder with **its own** keys and answers. Access control worked flawlessly: the account had permission. Shame it was not Bruno's account.

This problem has had a name since 1988: the *confused deputy*. It holds authority, uses it on someone else's behalf, and does not distinguish who it is acting for.

## The question to keep in mind

A service should know two things, not one: **who is acting** and **on whose behalf**. The valid permission is what **both** of them have.

```mermaid
flowchart LR
    B["ico:utente Bruno"] -- "delegation: leave,<br/>for one hour" --> A["ico:ingranaggi Agent"]
    A -- "Bruno's delegation" --> S["ico:server Documents"]
    S --> C{"Does the delegation allow it?<br/>Can Bruno access it?"}
    C -- "yes to both" --> O["ico:ok Leave"]
    C -- "no" --> X["ico:stop Payroll"]
    style X fill:#fde2e4,stroke:#e63946
```

A proper delegation has four properties: it is **from someone**, it is **for something specific**, it **expires**, and it **cannot be tampered with**.

## Lab

Three documents, two people, one agent. The delegation is a signed slip of paper with a fake key. Save it as `delega.py`:

```python
import hashlib
import hmac
import json

CHIAVE = b"chiave-del-servizio-documenti"       # fake
DOCUMENTI = {"ferie": {"anna", "bruno"}, "stipendi": {"anna"}, "bilancio": {"direzione"}}

def firma(d):
    return hmac.new(CHIAVE, json.dumps(d, sort_keys=True).encode(),
                    hashlib.sha256).hexdigest()

def lascia_delega(utente, puo, scade):
    d = {"utente": utente, "puo": sorted(puo), "scade": scade}
    return d, firma(d)

def leggi_come_agente(doc):
    # The agent has its own account that sees everything. Who is asking does not matter.
    return f"contenuto di {doc}"

def leggi_con_delega(doc, delega, adesso):
    d, f = delega
    if not hmac.compare_digest(f, firma(d)):
        return "NO: delega falsa"
    if adesso > d["scade"]:
        return "NO: delega scaduta"
    if f"leggi:{doc}" not in d["puo"]:
        return "NO: la delega non lo comprende"
    if d["utente"] not in DOCUMENTI[doc]:
        return f"NO: {d['utente']} non puo' leggerlo"
    return f"contenuto di {doc}"

print("Bruno chiede all'agente gli stipendi")
print("  account unico:      ", leggi_come_agente("stipendi"))
bruno = lascia_delega("bruno", {"leggi:ferie", "leggi:stipendi"}, scade=100)
print("  delega di Bruno:    ", leggi_con_delega("stipendi", bruno, 50))
print("  le ferie, invece:   ", leggi_con_delega("ferie", bruno, 50))

anna = lascia_delega("anna", {"leggi:ferie"}, scade=100)
print("Anna ha delegato solo le ferie, l'agente viene ingannato")
print("  prova gli stipendi: ", leggi_con_delega("stipendi", anna, 50))
print("  riprova domani:     ", leggi_con_delega("ferie", anna, 200))
falsa = ({**anna[0], "puo": ["leggi:stipendi"]}, anna[1])
print("  allarga la delega:  ", leggi_con_delega("stipendi", falsa, 50))
```

Run it with `python3 delega.py`:

```text
Bruno chiede all'agente gli stipendi
  account unico:       contenuto di stipendi
  delega di Bruno:     NO: bruno non puo' leggerlo
  le ferie, invece:    contenuto di ferie
Anna ha delegato solo le ferie, l'agente viene ingannato
  prova gli stipendi:  NO: la delega non lo comprende
  riprova domani:      NO: delega scaduta
  allarga la delega:   NO: delega falsa
```

The first line is the problem: with a single shared account, the payroll comes right out. The others are the four ways delegation says no.

Bruno put "stipendi" (payroll) in his delegation. No luck: **you cannot delegate a permission you do not have**.

Anna's case is the most interesting one for agents. Anna is allowed to read payroll. But she asked about leave, and the delegation only covers leave. If a malicious page tricks the agent into looking up payroll, it hits a locked door **even though Anna herself holds the key**.

## In the real world

- The shared-key signature from the lab works for a single service. Across different services, people usually use OAuth tokens carrying the same fields: for whom, for what, and until when.
- Watch out for the agent's **memory**. If it answers Anna and keeps a copy, and Bruno shows up next, those copies have to carry the permissions of the original.
- Audit logs need to record both names. "The agent read payroll" helps nobody. "The agent, on behalf of Anna" does.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Isn't it simpler to just tell the agent who can see what?</summary>
<p>It is simpler, and it does not work. Rules written in the prompt are suggestions, and anyone who crafts the right message gets around them. The decision has to be made by the service that owns the documents.</p>
</details>
{{< /rawhtml >}}

## Conclusion

An agent should not have powers of its own. It should borrow them, narrowly and temporarily, from whoever is talking to it.

Meanwhile, attackers have found a quieter way to talk to it. In the [next chapter]({{< relref "post/attacco-invisibile" >}}), a message has 41 visible characters and contains 71.

The full map is on the
[series page]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
