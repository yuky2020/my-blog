---
title: "Compliance as code: continuous proof"
description: "Compliance based on screenshots and spreadsheets is true on audit day and false the next day. Compliance as code turns controls into code that checks itself continuously and produces automatic evidence. How to map requirements to technical controls already in your pipeline and generate proof instead of collecting it."
slug: "compliance-as-code"
date: 2026-09-15T09:00:00+02:00
lastmod: 2026-09-15T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Compliance
    - Governance
keywords:
    - compliance as code
    - audit
    - continuous compliance
    - evidence
    - controls
image: "cover-en.jpg"
toc: true
links:
  - title: "OSCAL - NIST"
    description: "The open language for expressing controls and compliance in a machine-readable format."
    website: https://pages.nist.gov/OSCAL/
  - title: "CIS Benchmarks"
    description: "Configuration controls that can be verified automatically."
    website: https://www.cisecurity.org/cis-benchmarks
---

## Why it matters

After [incident response]({{< relref "post/incident-response-devsecops" >}}), here is another kind of
pressure in the *operate* phase: proving to an auditor, a customer, or a regulator that your controls
exist and actually work. Traditional compliance does this by hand (screenshots, spreadsheets,
interviews), with one fatal flaw: it captures a *point in time*. It is true on audit day and possibly
false the next day, the moment someone changes a setting. **Compliance as code** makes it *continuous*:
controls are code that runs all the time and produces evidence on its own.

## Point-in-time vs. continuous

```mermaid
flowchart TD
    subgraph T["Traditional"]
        A1["Annual audit"] --> A2["Screenshots,<br/>Excel sheets"] --> A3["Compliant<br/>...today"]
        A3 --> A4["Silent drift<br/>until next audit"]
    end
    subgraph C["As code"]
        B1["Controls as code"] --> B2["Continuous checks<br/>in pipeline + runtime"]
        B2 --> B3["Evidence generated<br/>automatically"]
        B3 --> B2
    end
    style A4 fill:#fde2e4,stroke:#e63946
    style B3 fill:#e8f0fe,stroke:#4361ee
```

The problem with the traditional model is not the effort; it is the *window*. Between two audits, the
infrastructure drifts and nobody knows. Compliance as code closes that window by checking continuously
and flagging deviations as they happen, not a year later.

## The controls are already there

The good news is that most controls required by frameworks (ISO 27001, SOC 2, PCI DSS) are the exact
ones built throughout this series. You do not need a parallel track of work; you need to *map* them:

```text {hl_lines=[2,3,4]}
Requisito del framework           →  Controllo tecnico già in pipeline
"gestione delle vulnerabilità"    →  SCA + vulnerability management + gate
"controllo degli accessi"         →  RBAC + least privilege + identità workload
"integrità del software"          →  firma Sigstore + provenienza SLSA + SBOM
"logging e monitoraggio"          →  audit log a prova di manomissione + detection
```

Every technical control becomes evidence for a requirement. The audit stops being "go find the proof"
and becomes "query the system that already produces it".

## Generating evidence, not collecting it

The real step up is *automatic* evidence. Every time the pipeline signs an image, evaluates a policy,
blocks a gate, or rotates a secret, it generates a timestamped, verifiable record. Those records *are*
the compliance evidence, produced as a side effect of normal work rather than gathered by hand ahead of
an inspection. Emerging standards like **OSCAL** let you express controls and their verification in a
machine-readable form, so part of the audit itself can be automated.

## Policy as code, again

In practice, compliance as code is [policy as code]({{< relref "post/policy-as-code-pipeline" >}})
applied to regulatory requirements. The rule "every image in production must be signed" is *at the same
time* a security control and compliance evidence for software integrity. A single mechanism serves both
purposes, and it is verified continuously instead of attested once a year.

## The honest limit: mapping stays human

The tool verifies the controls; deciding *which* controls satisfy *which* requirement, and whether the
coverage is good enough, remains a human judgment, often negotiated with the auditor. Compliance as
code does not replace the auditor: it gives them better, continuous evidence, and shifts the
conversation from "can you show me a screenshot?" to "let's query the system together". It cuts out the
grunt work and the theater, not the responsibility.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I turn compliance into automated code, don't I risk the reverse "compliance theater": controls that pass green without reflecting real security, just checked off to keep the auditor happy?</summary>
<p>That is the right risk to watch for, because it exists in both worlds, and compliance as code shifts
it without eliminating it on its own. "Compliance theater" (checked boxes that do not mean real
security) happens whenever compliance becomes the goal instead of the means, and that can happen with
code just as easily as with screenshots. The as-code version does have two defenses the manual model
lacks, plus one specific risk to manage. First defense: continuous verification makes <em>temporal</em>
theater much harder. With screenshots, "compliant on audit day, drifted the next day" is the norm; with
continuous checks, a control that stops being true turns red right away, so green at least means "true
now, yesterday, and the day before", not "true on March 15 at 10 a.m.". Second defense: if the
compliance control <em>is</em> the same operational security control (the "signed images only" policy
that actually blocks deploys), then faking a pass means disabling real security, not just fooling the
auditor; the cost of cheating becomes real. That is exactly why it pays to make the two coincide,
instead of maintaining "real" security controls and separate "for the audit" compliance controls. The
specific risk to manage is misalignment between what the control <em>measures</em> and what the
requirement <em>intends</em>: a check can be green because it measures the wrong thing or a hollowed-out
version of the requirement, like "a password policy exists" (green) while the policy allows "1234".
Here compliance as code cannot save you on its own: the requirement-to-control mapping has to be honest
and reviewed, controls must measure substance rather than form, and someone (internal or an auditor)
needs to periodically challenge whether "this green check actually proves what the requirement asks
for". In other words, automation eliminates the theater of evidence <em>collection</em> and the time
window, but the quality of what the controls <em>mean</em> remains a human judgment to guard. The way to
avoid reverse theater is to anchor every control to a real risk you care about reducing, not a box to
tick: if the control exists because it blocks an attack you worry about, its green status means
something; if it only exists because a document asked for it, you are already in theater, whether it is
code or screenshots.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Compliance as code makes compliance continuous instead of point-in-time: controls are code checked all
the time, evidence is generated automatically as a byproduct of normal work, and most requirements are
already covered by your pipeline controls. It is policy as code applied to frameworks, with the mapping
still in human hands. All of this (pipeline, runtime, operate, compliance) has to be governed and
*measured* so you know whether it works and improves. DevSecOps metrics are up in the next chapter.
