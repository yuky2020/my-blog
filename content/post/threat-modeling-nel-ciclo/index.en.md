---
title: "Threat modeling in the development cycle"
description: "The control with the best cost/benefit ratio is in design: think like an attacker before writing code. STRIDE, the four steps and how to make threat modeling lightweight and continuous instead of a document nobody updates."
slug: "threat-modeling-nel-ciclo"
date: 2026-03-31T09:00:00+02:00
lastmod: 2026-03-31T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Threat Modeling
    - Design
keywords:
    - threat modeling
    - STRIDE
    - abuse case
    - data flow diagram
    - security by design
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP Threat Modeling"
    description: "Methods and resources for modelling the threats to a system."
    website: https://owasp.org/www-community/Threat_Modeling
  - title: "Threat Modeling Manifesto"
    description: "The shared values and principles of threat modeling."
    website: https://www.threatmodelingmanifesto.org/
---

## Why it matters

The [Secure SDLC]({{< relref "post/secure-sdlc" >}}) places threat modeling in design, by far the
cheapest phase: here a defect costs an eraser on a whiteboard. We already applied the same reasoning
to networks in the post on [network threat modeling]({{< relref "post/threat-modeling-networks" >}});
here we bring it inside the software development cycle, where it becomes a recurring habit and not
a document written once and never opened again.

## The four steps

Threat modeling answers four questions, in order:

```mermaid
flowchart LR
    Q1["1. What are we<br/>building?"] --> Q2["2. What can<br/>go wrong?"]
    Q2 --> Q3["3. What do we<br/>do about it?"]
    Q3 --> Q4["4. Did we do<br/>a good job?"]
    Q4 -.reassess at every<br/>design change.-> Q1
    style Q2 fill:#fde2e4,stroke:#e63946
```

1. **What we build**: a data flow diagram (DFD) with trust boundaries, where data
   crosses a border between components with different privileges.
2. **What can go wrong**: enumerate the threats, typically with STRIDE.
3. **What we do**: for each threat a mitigation, an accepted risk or a transfer.
4. **How it went**: check that the mitigations really exist in the code and in the tests.

## STRIDE: a lens for threats

STRIDE is a mnemonic checklist so you don't forget threat categories:

```text {hl_lines=[1,4]}
S  Spoofing        → forged identity             → authentication
T  Tampering       → altered data/code           → integrity, signatures
R  Repudiation     → "it wasn't me"              → tamper-proof logs
I  Info disclosure → data leak                   → encryption, access control
D  Denial of svc   → resource made unavailable   → rate limit, quotas
E  Elevation       → privileges beyond due       → least privilege, validation
```

You go through every element of the DFD and, for each one, ask: can it be a victim of spoofing? of
tampering? and so on. The strength is not theoretical completeness, but the fact that it *structures* a
conversation that otherwise depends on who is the most paranoid person in the room.

## Making it lightweight and continuous

Threat modeling fails when it becomes a heavy ritual: a 40-page document, written once
by a consultant, ignored by whoever writes the code. The practices that work in DevSecOps:

- **Incremental**: you model the *change*, not the whole system, at every significant design.
- **Team-based**: the people who build take part; the model lives in their heads, not in a PDF.
- **Tracked as code**: threats become issues and tests, so "we mitigated it" is
  verifiable and not just a claim.

## From abuse case to test

Every identified threat should generate something executable: an *abuse case* ("an unauthenticated
user tries to read someone else's order") that becomes an automated security test. That way
the model does not age in silence: if someone reintroduces the flaw, the test fails. It is the bridge
between design and the build checks of the next chapters.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> with pipelines releasing ten times a day, how do you do threat modeling without blocking every deploy?</summary>
<p>You don't model every deploy: you model every <em>design decision</em>, which is far rarer than a
deploy. Most releases are incremental changes inside an already modelled architecture (a
new column, a fix, one more endpoint on an existing pattern) and they don't move trust boundaries:
they require nothing. The trigger is neither time nor the commit, it is <em>structural change</em>: a new
component, a new data flow to the outside, a new third-party integration, a change in the
authentication model. When that happens, a light thirty-minute threat model of just the change
is enough, and it is done during design, days before the deploy, not on the pipeline's critical path. Some
teams hook it to the pull request with an automatic checklist ("does this change touch authentication,
personal data, network boundaries?"): if every answer is no, no session is needed; if one is yes,
you call one. That way the control weighs only when the risk is really there, and the ten routine deploys
a day are left alone.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Threat modeling is the cheapest control because it acts before the first line of code:
four questions, the STRIDE lens, and threats turned into tests that don't age. But secure
design is worth little if the code then leaves an API key in cleartext in the repository. The first concrete
defect to remove from the development flow is exactly this one: secrets management, the next
chapter.
