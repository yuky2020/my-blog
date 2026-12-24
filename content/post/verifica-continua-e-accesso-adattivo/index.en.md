---
title: "Continuous verification and risk-adaptive access"
description: "Zero Trust doesn't open a gate once: it keeps re-evaluating access. If risk changes mid-session, access narrows. How risk-based adaptive access works and why it reduces friction instead of adding to it."
slug: "verifica-continua-e-accesso-adattivo"
date: 2026-08-25T09:00:00+02:00
lastmod: 2026-08-25T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Identity
keywords:
    - verifica continua
    - accesso adattivo
    - risk-based access
    - CARTA
    - step-up authentication
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Continuous Diagnostics"
    description: "The role of continuous monitoring and risk assessment in Zero Trust."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

The fifth of the [five principles]({{< relref "post/zero-trust-i-cinque-principi" >}}) is what
separates mature Zero Trust from a mere "strong login": access **is not an event, it's a
state**. A model that verifies everything perfectly at login but then leaves the session open for
eight hours has only moved the perimeter to the moment of authentication. If halfway through the day
the device gets compromised or the behaviour turns anomalous, nothing reacts. Continuous
verification re-evaluates access over time; adaptive access sizes it to the risk of the moment.

## From gate to condition

```mermaid
flowchart LR
    L[Login] --> S{Session}
    S -->|signals ok| A[Access kept]
    S -->|risk rises| STEP[Step-up: require MFA]
    S -->|high risk| LIM[Restrict / read-only]
    S -->|serious anomaly| REV[Revoke session]
    style REV fill:#fde2e4,stroke:#e63946
```

The [PDP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}) decision isn't made once and
forgotten: it gets **renewed** at intervals and on events. Short-lived tokens
([identity]({{< relref "post/identita-il-nuovo-perimetro" >}})) are the basic mechanism (every
renewal is a fresh chance to re-evaluate), but continuous verification goes further, reacting to
signals while the session is alive.

## The risk score

Adaptive access combines the signals into an assessment of the **risk** of the request:

| Signal | Lowers risk | Raises risk |
|---|---|---|
| Device | managed, compliant ([posture]({{< relref "post/device-trust-e-posture" >}})) | unknown, non-compliant |
| Location / network | usual | unusual country, anonymising IP |
| Behaviour | consistent with history | odd hour, unusual volume |
| Resource | low sensitivity | critical data |

The resulting risk decides the **response**: allow silently, ask for one more factor
(step-up), narrow privileges, or revoke.

## The key: friction proportional to risk

This is where the misunderstanding that Zero Trust is "ever more annoying" falls apart. Adaptive
access is designed to be **invisible when risk is low**: usual identity, device and context
→ no extra prompt. Friction shows up **only** when something is off, and that's exactly where we
want it.

```text {hl_lines=[2,3,4]}
# response as a function of risk
low risk:     transparent access (no prompt)
medium risk:  step-up (phishing-resistant MFA)
high risk:    reduced or denied access, session re-evaluated
```

Compared with the classic VPN, which asks for login and token on every connection no matter what, a
well-built adaptive model reduces average friction by concentrating it where it's needed.

## Continuous access evaluation

The modern mechanism that makes the session reactive is **continuous access evaluation**:
instead of waiting for the token to expire (even just an hour), the IdP and the services exchange
**events** ("this user has been disabled", "the device is no longer compliant", "high risk
detected") and the session is re-evaluated or closed **immediately**. It closes the window between
"the risk has changed" and "the next token renewal".

## The prerequisite: signals

Adaptive access is only as good as the signals feeding it. Without telemetry on identities,
devices and behaviour, "risk" is an empty word. That's why the next chapter is about
telemetry: it's the nervous system without which continuous verification sees nothing.

## Lab

With an IdP that supports conditional/adaptive access policies (Keycloak with conditional flows, or
rules in a reverse proxy + [OPA]({{< relref "post/policy-as-code-con-opa" >}})):

1. Define a policy that allows transparent access from a "normal" context (compliant device,
   known network).
2. Introduce a risk signal (login from a different IP/country) and configure an MFA **step-up**.
3. Simulate a worsening posture with the session already running and verify that access narrows
   without a new login.
4. Revoke the user and watch the session drop as soon as possible, not when the token expires.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't constantly evaluating risk end up blocking legitimate users through false positives (a trip, a personal VPN, a day unlike the usual)?</summary>
<p>The risk of false positives is real, and that's why the right answer is almost never "block" and
almost always "ask for confirmation". An anomalous signal (you're in another country, you're on a new
network) shouldn't deny access, it should trigger a <em>step-up</em>: one more check (a
<a href="/p/mfa-resistente-al-phishing/">passkey</a>) that the legitimate user passes in two seconds and
the attacker doesn't. So the benign anomaly costs one tap, not a lost day. A hard block is reserved for
serious, combined cases (unmanaged device <em>and</em> risky country <em>and</em> access to critical
data), where false positives are rare and the cost of a false negative is very high. And the models
learn: the "new" country, after one confirmation, enters the history and stops being anomalous. The
mistake to avoid is treating every deviation as a binary threat; adaptive access done well grades the
response, and that grading is exactly what keeps both false positives and false negatives low.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Mature Zero Trust treats access as a state to re-evaluate, not a gate to open once: risk is
recalculated continuously from the signals, and the response (transparent, step-up, reduced,
revoked) is proportional. Done well, it reduces friction by concentrating it where the risk is
real. All of this depends on the quality of the signals: the next chapter builds the nervous
system of Zero Trust, telemetry.
