---
title: "What DevSecOps is (and what it is not)"
description: "DevSecOps is not a product to buy or a tool to install: it is shifting security left, making it a shared responsibility and automating it into the workflow. Why bolt-on security fails and what shift-left really means."
slug: "cos-e-devsecops"
date: 2026-03-17T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Culture
    - Shift Left
keywords:
    - DevSecOps
    - shift left
    - security by design
    - costo del difetto
    - cultura
image: "cover-en.jpg"
toc: true
links:
  - title: "DevSecOps — CNCF"
    description: "Cloud-native practices for security across the lifecycle."
    website: https://www.cncf.io/
  - title: "The DevOps Handbook"
    description: "The reference book on DevOps practices that DevSecOps builds on."
    website: https://itrevolution.com/product/the-devops-handbook-second-edition/
---

## Why it matters

The traditional model treats security as a gate: the team builds for months, then a
separate group runs an audit and hands back a list of issues. At that point, fixing things is expensive,
slow and adversarial. **DevSecOps** removes the gate and spreads security across the entire
workflow. The [series]({{< relref "post/devsecops-la-serie" >}}) starts here because, without understanding *why*,
every tool becomes just another obstacle to work around.

## The cost of a defect over time

The economic argument is the strongest one. A defect costs more the later you
find it:

```text {hl_lines=[2,5]}
Fase in cui si trova il difetto      Costo relativo di correzione
  Design / requisiti                  minimo    ← qui vuoi i controlli
  Implementazione                     basso
  Test / QA                           medio
  Produzione                          massimo   ← qui li trovi se non fai nulla
```

You will see exact multipliers floating around, like "30x" or "100x": take them with a grain of salt, because the original sources are
old and hard to verify. The direction, though, is sound: **the earlier you find it, the less you pay**.
That is the economic point of *shift left*, moving checks earlier on the timeline.

## The three pillars

DevSecOps is not a product. It is where three dimensions meet:

```mermaid
flowchart TD
    P["People<br/>shared responsibility"] --- PR["Processes<br/>security at every stage"]
    PR --- T["Technology<br/>automation in the workflow"]
    T --- P
    style P fill:#fde2e4,stroke:#e63946
```

- **People**: security belongs to everyone, not to an isolated team. Developers get feedback
  in their own tools (IDE, pull request), not in a report they may never read.
- **Processes**: every stage has an appropriate check, from design to runtime. Nothing is left "until
  release time".
- **Technology**: checks are **automated** in the pipeline. Anything manual gets skipped
  under pressure; anything automated runs on every commit.

## What DevSecOps is NOT

- **It is not buying a tool**: a scanner without a process to act on its findings only produces
  noise.
- **It is not hiring a "DevSecOps engineer"** to do security on behalf of everyone else: that just recreates the
  silo you wanted to tear down.
- **It is not blocking every build on the first warning**: a pipeline that cries wolf gets turned off.
  Useful security is *actionable* and proportional to risk.

## Guardrails, not gates

The right metaphor is not a gate that stops everyone, but a **guardrail**: protection that
lets you move fast while keeping you on the road. A good DevSecOps check gives fast feedback,
with few false positives, and tells you *how* to fix the issue, not just *that* one exists.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if "shift left" puts all the checks at the beginning, do we end up neglecting production security, where real attacks happen?</summary>
<p>That is a common misunderstanding and an important one to clear up: shift-left does not mean moving <em>everything</em>
to the left, it means <em>adding</em> checks on the left without removing the ones on the right. The more honest term
today is "shift everywhere". Catching a SQL injection at design time with threat modeling
costs a drawing on a whiteboard; catching it with SAST at build time costs a comment on a pull
request; catching it with DAST in staging costs a ticket; catching it in production with a WAF or detection
costs an incident. These checks complement each other rather than replace each other: each one catches what the others
miss. SAST cannot see a server misconfiguration, and runtime checks cannot see broken business logic
until someone exploits it. Defence in depth calls for checks at every
stage; shift-left only corrects the historical imbalance where there was <em>nothing</em> on the left and all
the weight fell on a final audit. Anyone who reads shift-left as "let's dismantle production monitoring"
has understood the exact opposite.</p>
</details>
{{< /rawhtml >}}

## Conclusion

DevSecOps is a shift in ownership (from one silo to everyone), timing (from the end to everywhere) and
method (from manual to automated). The case for it is economic before it is moral: finding issues early costs
less. The first check that shifts left is not a scanner, but a conversation about design:
threat modeling. First, though, you need a framework that says *which* practices go *where*: the Secure SDLC,
coming up in the next chapter.
