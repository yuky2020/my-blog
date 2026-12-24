---
title: "The five principles of Zero Trust"
description: "Zero Trust isn't a product but a set of principles. Verify explicitly, least privilege, assume breach: where they come from, what they really mean and how to tell real Zero Trust from marketing."
slug: "zero-trust-i-cinque-principi"
date: 2026-05-19T09:00:00+02:00
lastmod: 2026-12-24T17:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Threat Modeling
keywords:
    - principi Zero Trust
    - NIST 800-207
    - verifica esplicita
    - assume breach
    - minimo privilegio
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "The seven official tenets of Zero Trust according to NIST."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
  - title: "Microsoft: what is Zero Trust"
    description: "The formula in three principles: verify explicitly, least privilege, assume breach."
    website: https://learn.microsoft.com/en-us/security/zero-trust/zero-trust-overview
---

## Why it matters

Before configuring anything, you need to know what you're building. Zero Trust is often sold as a
product to install; in reality it's a set of **principles** that guide architecture decisions. If you
don't start from the principles, you end up buying a new firewall and calling it "Zero Trust".

The five in this chapter are a synthesis, not an official list.
[NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) lists seven, more detailed ones. Microsoft
boils them down to three: verify explicitly, least privilege, assume breach. Here we gather them into five,
the yardstick to judge every later choice in the series.

## 1. Never trust, always verify

The founding principle. No request is trusted because of its **origin**: not because it comes from
inside the network, not because the user authenticated an hour ago. Every access to every resource is
verified at the moment it happens. The opposite of the traditional model, where getting inside the
perimeter meant being trusted (see [Beyond the perimeter]({{< relref "post/oltre-il-perimetro" >}})).

## 2. Verify explicitly

Verification uses **all** the available signals, not just the password: user identity, device identity
and posture, location, time, behaviour, sensitivity of the resource. The decision is the result of an
evaluation, not of a single factor.

```mermaid
flowchart LR
    U[User] --> PDP{Evaluation}
    D[Device] --> PDP
    C[Context<br/>time, place, risk] --> PDP
    PDP -->|allow / deny / challenge| R[Resource]
    style PDP fill:#fde2e4,stroke:#e63946
```

## 3. Least privilege

Each identity gets **only** the access it needs, for the time it needs it. No "just in case"
permissions. It takes the form of Just-in-Time and Just-Enough-Access ([chapter 10]({{< relref "post/least-privilege-e-jit" >}})):
privileges are granted on the spot and revoked right after. It shrinks the surface a compromised
account can touch.

## 4. Assume breach

You design **as if the attacker were already inside**. This changes everything: you encrypt internal
traffic, segment the network down to the single workload
([microsegmentation]({{< relref "post/microsegmentazione-nello-zero-trust" >}})), limit lateral
movement, log and analyse everything. You don't hope to keep the attacker out: you limit the damage
when they get in.

## 5. Continuous verification

Access isn't a gate that opens once, but a condition that is re-evaluated over time. If risk changes
(the device falls out of compliance, behaviour turns anomalous), access narrows or is revoked,
without waiting for the next login
([chapter 15]({{< relref "post/verifica-continua-e-accesso-adattivo" >}})).

## The yardstick: product or architecture?

These principles are the filter for unmasking marketing. A single question:

| It claims... | It's Zero Trust if... |
|---|---|
| "Zero Trust VPN" | it authenticates per resource and checks posture, doesn't grant flat network access |
| "Zero Trust firewall" | it applies policy by identity, not just by IP/port |
| "MFA = Zero Trust" | it's one piece (explicit verification), not the whole architecture |

No single product "is" Zero Trust. Zero Trust is how the pieces work **together** around these
principles.

## Lab

There's nothing to configure: there's something to assess. Take a real access on your network (e.g. an
employee opening a business app from home) and map it against the five principles:

1. Does the source network confer trust? (principle 1)
2. Which signals beyond the password are evaluated? (principle 2)
3. Does the user have more access than necessary? (principle 3)
4. If that PC were compromised, what could it reach? (principle 4)
5. Is access re-evaluated after login? (principle 5)

A filled-in example, for a company with a classic VPN:

| Principle | Today | Gap |
|---|---|---|
| 1. Don't trust the network | whoever is on the VPN reaches the whole LAN | access to the single application |
| 2. Verify explicitly | password and code, the PC isn't checked | device state in the decision |
| 3. Least privilege | the employee also sees the accounting area | review roles, time-limited permissions |
| 4. Assume breach | from that PC you can reach the backups | segment, starting with backups |
| 5. Continuous verification | the session lasts until evening | re-evaluate when risk changes |

The answers are your baseline: the following chapters close the gaps that show up.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I have to verify every access with all the signals, doesn't Zero Trust make everything slow and unbearable for users?</summary>
<p>It's the most common fear, and the well-built answer is the opposite. Continuous verification is
designed to be <em>invisible</em> when risk is low: if identity, device and context are the usual ones,
the user sees nothing, not even an extra MFA prompt (that's the point of adaptive access in
<a href="/p/verifica-continua-e-accesso-adattivo/">ch. 15</a>). Friction appears only when something is
off (an unknown device, an unusual location), which is exactly when we want it to. A well-designed model
often <em>reduces</em> friction compared with the classic VPN, which asks for login and token on every
connection no matter what. Zero Trust done badly is unbearable; done well, it's smoother because it
matches verification to the real risk.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Five principles: always verify, verify with all the signals, grant least privilege, assume breach,
re-evaluate continuously. They aren't slogans but design criteria, and they're the yardstick for reading
the rest of the series. In the [next chapter]({{< relref "post/oltre-il-perimetro" >}}) we look at what
we're leaving behind: the perimeter model and why it stopped working.
