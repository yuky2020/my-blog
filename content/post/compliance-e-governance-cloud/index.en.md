---
title: "Cloud compliance and governance"
description: "Compliance is not security, but the two reinforce each other when done well. In the cloud, controls required by regulations and standards can be expressed as code, verified continuously, and proven with automatic evidence. How to move from periodic manual audits to continuous compliance, and why governance decides who can do what upstream of technical controls."
slug: "compliance-e-governance-cloud"
date: 2026-10-20T09:00:00+02:00
lastmod: 2026-10-20T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Compliance
    - Governance
keywords:
    - compliance cloud
    - governance cloud
    - continuous compliance
    - compliance as code
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST - Cybersecurity Framework"
    description: "Reference framework for organizing security controls."
    website: https://www.nist.gov/cyberframework
  - title: "CIS Controls"
    description: "A prioritized set of defensive security controls."
    website: https://www.cisecurity.org/controls
---

## Why it matters

Sooner or later the question comes up: *are we compliant?* With a regulation (GDPR, NIS2), a standard
(ISO 27001, SOC 2, PCI DSS), or an internal policy. It is easy to dismiss compliance as bureaucracy
detached from real security, and badly done compliance truly is just paperwork divorced from technical
reality. Done right, though, it is the opposite: it is the language you use to state the controls that
matter, verify they are in place, and *prove* to third parties (customers, auditors, regulators) that
they work.

## Compliance is not security (but they reinforce each other)

```mermaid
flowchart LR
    SEC["Security:<br/>effective controls"] -->|"when mapped"| COMP["Compliance:<br/>required controls"]
    COMP -->|"when verified in reality"| SEC
    GAP["Compliant but insecure<br/>(disconnected paperwork)"]:::bad
    classDef bad fill:#fde2e4,stroke:#e63946
```

Being *compliant* does not mean being *secure*: you can tick every box and still have gaping holes if
the controls are purely formal and never verified in reality. And you can be very secure without holding
a certificate. The value comes when the two line up: real security controls (the ones from the previous
chapters) **mapped** onto requirements, and requirements **verified** against the actual state of the
environment.

## From periodic to continuous compliance

The traditional model is the **periodic audit**: once a year someone collects evidence by hand, takes a
snapshot, and for the rest of the year nobody really knows. In the cloud, where everything can be queried
via API, you can do much better with **continuous compliance**:

```text {hl_lines=[2,3]}
Audit periodico (vecchio):      fotografia annuale, manuale, subito obsoleta
Compliance continua (cloud):    ogni controllo è una regola valutata di continuo
  - lo stato di conformità è sempre noto, non una volta l'anno
  - le evidenze si raccolgono in automatico (chi, cosa, quando)
  - uno scostamento si vede subito, non all'audit successivo
```

It is the same engine behind [CSPM]({{< relref "post/cspm-postura-sicurezza" >}}) and [policy as
code]({{< relref "post/iac-sicuro-policy-as-code" >}}), viewed through a compliance lens: frameworks
(CIS, NIST) become sets of automated checks, posture is always measured, and auditor evidence is
generated from logs instead of gathered by hand.

## Governance: deciding upstream

Beneath the technical controls sits **governance**: who decides the policies, who can create accounts
and resources, who approves exceptions, and who owns what. Without governance, even the best controls
erode. Someone grants a "one-off" exception that quietly becomes permanent, and nobody really owns a
project's security. Governance defines the *chain of responsibility* that keeps controls alive over
time, and relies on the boundaries of the [landing zone and
guardrails]({{< relref "post/multi-account-landing-zone" >}}) to make it concrete.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> engineers often see compliance as bureaucracy that steals time from real security. If I have to choose where to invest, isn't it better to put effort into real controls and treat compliance as a bare-minimum necessary evil?</summary>
<p>That is a false choice born from badly done compliance, and the right answer is not to ignore it but
to <em>merge</em> it with your real controls. Done well, it does not steal time from security: it
structures it, funds it, and makes it provable. The pain point is real: compliance as a separate
exercise (gathering screenshots by hand once a year to satisfy an auditor, maintaining documents nobody
reads again, checking boxes detached from technical reality) is waste, and worse, gives a false sense of
security. That model is obsolete in the cloud, though. When you express compliance requirements as
<em>the exact same</em> automated controls you already use for security (CSPM, policy as code, audit
trails), compliance stops being extra work and becomes a <em>byproduct</em> of what you are doing anyway:
evidence is generated from logs, status is always known, and an audit is a query rather than a quarterly
project. At that point compliance <em>gives back</em> three valuable things. First, <em>priority and
completeness</em>: frameworks are well-thought-out lists of controls that remind you what not to forget,
an antidote to "I protect whatever comes to mind". Second, <em>budget and mandate</em>: "we need this for
compliance" unlocks resources and leadership attention that "it would be more secure" often does not.
Compliance is security's political lever. Third, <em>provable trust</em>: your customers will ask for
certification, and being able to show it opens contracts. The smart choice is neither "security instead
of compliance" nor the reverse: it is building real controls <em>and</em> mapping them to requirements so
one piece of work serves both goals. Separate them and you pay twice; merge them and you pay once for
twice the return.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Compliance is not security, but merging them (real controls mapped to requirements and verified
continuously, with automatic evidence) makes both stronger, while governance defines the chain of
responsibility that keeps them alive. One last truth remains: no matter how much you prevent, an
incident will happen eventually. How to respond in the cloud closes the series: [incident response in
the cloud]({{< relref "post/incident-response-cloud" >}}).
