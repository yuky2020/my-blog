---
title: "The Secure SDLC: a control for every phase"
description: "Before the tools you need a frame: which security activities belong to which phase of the software life cycle. With the NIST SSDF and OWASP SAMM frameworks, a way to map controls without forgetting any and without suffocating the team."
slug: "secure-sdlc"
date: 2026-03-24T09:00:00+02:00
lastmod: 2026-03-24T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - SDLC
    - Governance
keywords:
    - secure SDLC
    - NIST SSDF
    - OWASP SAMM
    - maturity model
    - shift left
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SSDF (SP 800-218)"
    description: "The fundamental practices for developing secure software."
    website: https://csrc.nist.gov/pubs/sp/800/218/final
  - title: "OWASP SAMM"
    description: "The maturity model for measuring and improving software security."
    website: https://owaspsamm.org/
---

## Why it matters

In the previous chapter we settled the *why* of [shift left]({{< relref "post/cos-e-devsecops" >}}).
Now the *where*: which security activities belong to which phase. Without a frame, every team
reinvents a random set of controls, forgets whole domains (secrets management, the
supply chain) and can't tell whether it's improving. The **Secure SDLC** is that frame.

## The phases and their controls

```mermaid
flowchart LR
    REQ[Requirements<br/>abuse cases,<br/>security requirements] --> DES[Design<br/>threat modeling]
    DES --> DEV[Development<br/>SAST, SCA,<br/>secret scanning]
    DEV --> TST[Test<br/>DAST, fuzzing,<br/>security gate]
    TST --> REL[Release<br/>SBOM, signing,<br/>hardening]
    REL --> OPS[Operate<br/>runtime, patching,<br/>detection, IR]
    style DES fill:#fde2e4,stroke:#e63946
```

Every phase has a *natural* control: the moment when that kind of flaw is cheapest to
prevent. Putting threat modeling in design saves you from writing code on a wrong
architecture; putting SAST in development catches bugs while the context is still fresh in the mind of
whoever wrote them.

## Two frameworks to know

- **NIST SSDF (SP 800-218)**: describes *practices* in four groups: prepare the organisation,
  protect the software, produce well-secured software, respond to vulnerabilities. It's
  prescriptive about the *what*, agnostic about the *how*. Great as a coverage checklist.
- **OWASP SAMM**: a *maturity model*. It doesn't just ask "do you do it?" but "at what level?" (1, 2, 3)
  across fifteen practices. It's for measuring where you are and where to go, not for doing everything at once.

## Maturity, not perfection

The classic mistake is wanting to implement every control at the highest level from day one. The result:
painfully slow pipelines, teams in revolt, controls switched off. Maturity is a journey:

```text {hl_lines=[2]}
Level 1  control implemented, even if only on pilot projects   ← start here
Level 2  applied consistently, with a defined process
Level 3  measured, optimised, automated everywhere
```

You choose *by risk*: services exposed to the internet that touch sensitive data move up a
level before an internal tool read by three people. A frame is for prioritising, not for
demanding uniformity.

## The SDLC meets CI/CD

The Secure SDLC is the *what*; the CI/CD pipeline is *where you automate it*. Every control in
the chain has a natural place in the pipeline: secret scanning as a pre-commit hook,
SAST on the pull request, DAST in staging, artifact signing at release. The following
chapters fill in each box; this is the map that stops you forgetting one.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> aren't frameworks like SSDF and SAMM just bureaucracy that slows down an agile team?</summary>
<p>They become bureaucracy only if used badly, as forms to fill in for an auditor instead of as a
checklist so you don't forget whole domains. Used well they do the opposite of slowing you down: they avoid the
expensive U-turn. The agile team that skips threat modeling and discovers six months after launch that
its multi-tenancy architecture leaks data between customers wasn't fast, it was fast towards a wall.
The value of a frame isn't the ceremony, it's the <em>coverage</em>: without it, it's statistically certain that
you'll forget something, usually secrets management or the supply chain, the two domains nobody
"feels" are theirs until they blow up. The agile way to use these frameworks is to treat them as a menu,
not a contract: you choose controls proportionate to the service's risk, automate them in the
pipeline so they don't weigh on daily work, and move up in maturity when the risk justifies it. The
frame is light; it's the incident it prevents that is heavy.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The Secure SDLC maps a control to every phase, and maturity models turn "do everything" into a
risk-driven path. It's the map; the rest of the series are the stops. The first one, and the one with
the best cost/benefit ratio, lives in design: thinking like an attacker *before* writing
code. That's threat modeling, next chapter.
