---
title: "Anna was here twelve minutes ago"
description: "A login that renews itself never asks for anything. How to ask for fresh proof only for the payroll app, without wearing everyone else out."
slug: "opensase-accedi-di-nuovo"
date: 2026-12-23T20:16:00+01:00
lastmod: 2026-12-23T20:16:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Authentication
    - Zero Trust
    - Python
keywords:
    - "step-up authentication"
    - "auth_time"
    - "OIDC"
    - "riautenticazione"
image: "cover-en.jpg"
toc: true
links:
  - title: "ADR-0048 di OpenSASE"
    description: "A new authentication for sensitive apps."
    website: https://yuky2020.github.io/opensase/adr/0048-step-up-auth/
---

## The problem: a login that never ends

You enrol once, with your company account. From then on the certificate renews itself, every
day. Very convenient: it never asks for anything.

Exactly: it **never asks for anything**. Six months later the system knows that this is your laptop. It doesn't know whether
the person in front of it is you, a colleague or a child looking for a game.

For reading the wiki that's fine. For opening payslips, maybe not.

## Ask only where it matters

Making everyone log in again every morning is the lazy solution. People learn to type their password
without looking, which is exactly what a phisher needs.

The alternative is a condition on a single rule: for *this* app, the last login must be less than
fifteen minutes old. For everything else nothing changes. It is called *step-up authentication*.

## The third answer

A firewall rule usually says yes or no. Here neither is correct: the user is entitled to the app,
they just lack fresh proof. You need a third answer, **ask**.

```mermaid
sequenceDiagram
    participant U as User
    participant C as Client
    participant P as Control Plane
    participant I as Identity provider
    U->>C: opens the payroll app
    C-->>U: log in again to open it
    U->>I: login
    I-->>P: it's Anna, right now
    P-->>C: new signed document
    U->>C: retries
    C-->>U: app open
```

## Where the time is written

The time of the last login has to be known to whoever enforces the rules, that is the Client and the Edge. Asking the
Control Plane at every connection would be slow, and everything would stop when it doesn't answer.

So the time travels **inside the device's signed document**. The Client can't tamper with it. The Edge makes the
same comparison on its own, so a modified Client gets nothing. And after a new login only
one document is recompiled, the one for that device.

## Three details that matter

- **The provider has to really ask.** Many providers remember the session and answer "it's Anna" without
  showing anything. So the request states that the login must be redone, and what gets read is the time it happened,
  not the time the answer arrived.
- **It has to be the same person.** If Bruno logs in from Anna's laptop, the login is valid but it isn't the right
  one. The Control Plane compares it with the device owner.
- **"Never" is different from "a long time ago", but counts the same.** A device enrolled with a key, with no
  personal login at all, doesn't pass the condition until someone actually signs in.

There is also a lower bound: you can't set less than five minutes. The round trip itself takes time, and too
narrow a window would become a door that never opens.

## What it doesn't cover

- **Connections already open.** The check happens when a flow starts. A session opened at minute
  five is not closed at minute sixteen.
- **The quality of the login.** You know *when*, not *how*. Requiring a phishing-resistant physical key isn't
  possible yet.
- **Who is sitting there right now.** Fifteen minutes is enough to go and get a coffee. You still need the screen lock.

## Lab

One rule with an expiry and three people. Save it as `riaccesso.py`:

```python
ORA = 1_000_000  # seconds, any clock will do
REGOLA = {"id": "paghe", "app": "paghe.corp", "eta_massima": 900}


def valuta(app, accesso, adesso):
    """accesso: quando l'utente ha dimostrato chi è. None = mai."""
    if app != REGOLA["app"]:
        return "consenti"
    if accesso is None or adesso - accesso > REGOLA["eta_massima"]:
        return "chiedi stepup:" + REGOLA["id"]
    return "consenti"


def riautentica(proprietario, chi_entra, accesso, adesso):
    """Conta solo se a entrare è il proprietario del dispositivo."""
    return adesso if chi_entra == proprietario else accesso


accesso = ORA
print("subito, wiki:       ", valuta("wiki.corp", accesso, ORA + 5))
print("subito, paghe:      ", valuta("paghe.corp", accesso, ORA + 5))
dopo = ORA + 3600
print("dopo un'ora, wiki:  ", valuta("wiki.corp", accesso, dopo))
print("dopo un'ora, paghe: ", valuta("paghe.corp", accesso, dopo))

accesso = riautentica("anna", "bruno", accesso, dopo)
print("entra Bruno, paghe: ", valuta("paghe.corp", accesso, dopo))
accesso = riautentica("anna", "anna", accesso, dopo)
print("entra Anna, paghe:  ", valuta("paghe.corp", accesso, dopo))
print("mai entrata, paghe: ", valuta("paghe.corp", None, dopo))
```

Run it with `python3 riaccesso.py`:

```text
subito, wiki:        consenti
subito, paghe:       consenti
dopo un'ora, wiki:   consenti
dopo un'ora, paghe:  chiedi stepup:paghe
entra Bruno, paghe:  chiedi stepup:paghe
entra Anna, paghe:   consenti
mai entrata, paghe:  chiedi stepup:paghe
```

The wiki never asks for anything, not even after an hour. Friction exists only where someone decided it was
worth it.

And when Bruno signs in nothing changes: he proved he is Bruno, and the question was a different one.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not simply let the device certificate expire?</summary>
<p>Because they answer two different questions. The certificate says "this is Anna's laptop". The login says
"Anna was here twelve minutes ago". Merge them, and to protect one app you end up disconnecting the laptop from
all of them.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Asking often isn't security, it's habit. Asking rarely, at the moment it matters, means the question
gets read.

All of this rests on the provider's answer: "it's Anna". The [next chapter]({{< relref "post/opensase-saml-firma" >}}) shows how an answer with a perfectly
valid signature can tell a lie.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
