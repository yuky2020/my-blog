---
title: "Migrating to Zero Trust: maturity, roadmap, common mistakes"
description: "You can't buy Zero Trust or switch it on: you build it step by step, on what you already have. A maturity model, a phased roadmap that delivers value right away, and the mistakes that sink projects. The chapter that ties the series together."
slug: "migrare-a-zero-trust"
date: 2026-09-22T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Threat Modeling
keywords:
    - migrazione Zero Trust
    - maturità Zero Trust
    - roadmap
    - CISA maturity model
image: "cover-en.jpg"
toc: true
links:
  - title: "CISA — Zero Trust Maturity Model"
    description: "CISA's Zero Trust maturity model, useful for measuring progress."
    website: https://www.cisa.gov/zero-trust-maturity-model
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "NIST guidance on approaching Zero Trust incrementally."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

After so many chapters, the temptation is to think that Zero Trust is a gigantic project to be done all at
once, and that very idea is the first reason projects fail. You can't buy Zero Trust or switch it on:
**you build it step by step**, on top of the infrastructure you already have, delivering value at every
step. This chapter turns the series into a path: how to measure where you are, in what order to proceed,
and which mistakes to avoid.

## Measuring: the maturity model

You don't start from zero and you don't reach "done": you **move along a continuum**. CISA's maturity
model assesses progress on pillars (identity, devices, network, applications/workloads, data) through
stages:

```mermaid
flowchart LR
    T["Traditional<br/>(perimeter)"] --> I["Initial"] --> A["Advanced"] --> O["Optimal<br/>(adaptive)"]
    style T fill:#fde2e4,stroke:#e63946
    style O fill:#d8f3dc,stroke:#2d6a4f
```

| Pillar | Traditional | Optimal |
|---|---|---|
| Identity | password | [phishing-resistant MFA]({{< relref "post/mfa-resistente-al-phishing" >}}) + adaptive |
| Devices | no control | continuous [posture]({{< relref "post/device-trust-e-posture" >}}) |
| Network | flat perimeter | [microsegmentation]({{< relref "post/microsegmentazione-nello-zero-trust" >}}) |
| Workload | implicit trust | [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}) + policy |
| Data | in clear | [classified and encrypted]({{< relref "post/zero-trust-per-i-dati" >}}) |

You assess each pillar, find the weakest, move up one stage. Few reach "optimal" everywhere, and they
don't need to: the right maturity depends on the risk.

## The phased roadmap

An order that delivers value early and builds on the basics:

1. **Identity foundations**: a single [IdP]({{< relref "post/identita-il-nuovo-perimetro" >}}), SSO,
   [phishing-resistant MFA]({{< relref "post/mfa-resistente-al-phishing" >}}) everywhere. It is the step
   with the best value/effort ratio: it blocks the most common category of attack.
2. **Visibility**: [telemetry]({{< relref "post/telemetria-e-analytics-zero-trust" >}}) and flow mapping.
   You can't segment what you can't see.
3. **Access without VPN**: replace the VPN with [ZTNA]({{< relref "post/ztna-oltre-la-vpn" >}}) on a pilot
   application, then extend.
4. **Segmentation**: [microsegment]({{< relref "post/microsegmentazione-nello-zero-trust" >}}) starting
   from the most critical systems, with default deny driven by the observed flows.
5. **Workload identity**: [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}) /
   [service mesh]({{< relref "post/service-mesh-e-zero-trust" >}}) where there are many services.
6. **Policy as code and adaptivity**: [OPA]({{< relref "post/policy-as-code-con-opa" >}}) as PDP and
   [adaptive access]({{< relref "post/verifica-continua-e-accesso-adattivo" >}}).
7. **Data**: [classification, encryption, DLP]({{< relref "post/zero-trust-per-i-dati" >}}).

Every phase is useful **on its own**: even stopping after 1 and 3 improves the posture a lot.

## The mistakes that sink it

- **Buying "a Zero Trust solution"**: no product is Zero Trust (ch. 01). Whoever buys a box and switches
  it on has a new product, not an architecture.
- **Big bang**: trying to do everything at once paralyses the organisation and delivers nothing. Zero
  Trust is incremental by nature.
- **Forgetting usability**: if the model frustrates users, they work around it (shadow IT), and security
  gets worse. [Adaptive access]({{< relref "post/verifica-continua-e-accesso-adattivo" >}}) exists to
  keep friction low.
- **Skipping visibility**: segmenting without knowing the flows breaks applications and breeds distrust in
  the project.
- **Neglecting the data**: protecting access and leaving data in clear defeats the purpose.
- **Ignoring workload identity**: looking after users and forgetting east-west traffic leaves lateral
  movement open.

## It is never "finished"

Zero Trust is a **programme**, not a project with an end date. The environment changes (new apps, new
services, new threats) and the posture has to be maintained and evolved.
[Continuous verification]({{< relref "post/verifica-continua-e-accesso-adattivo" >}}) applies to the
organisation too: you reassess, measure maturity, move forward.

## Lab

A planning exercise, the most useful in the series:

1. Take the [CISA maturity model](https://www.cisa.gov/zero-trust-maturity-model) and honestly rate your
   organisation on each pillar.
2. Identify the weakest pillar and the phase 1 action that improves it most.
3. Pick **one** application or **one** critical system as a pilot and apply the first steps to it (strong
   identity + per-app access).
4. Define how you will measure the success of the pilot before extending it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> with limited budget and time, if you could do only one thing from this whole series, which would give the most security?</summary>
<p>Without hesitation: strong identity with phishing-resistant MFA everywhere, starting with administrative
accounts. It is the single measure with the best ratio of value to effort, and the reason is statistical:
the vast majority of real breaches start with stolen credentials (phishing, reused passwords, intercepted
tokens), and <a href="/p/mfa-resistente-al-phishing/">FIDO2 MFA</a> closes exactly that door, making
credential theft ineffective rather than merely harder. It doesn't require redesigning the network or
buying expensive platforms, and it immediately protects the most attacked target. If there were room for a
second thing, it would be visibility: knowing what is happening, because you can't improve what you don't
measure. But the first move, the one that shouldn't be postponed, is taking away the power of stolen
credentials. Everything else in the series builds from there.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Migrating to Zero Trust means moving along a maturity continuum, in phases that deliver value right away,
building on the existing infrastructure: never in a big bang, never by buying a box. You start from strong
identity, gain visibility, replace the VPN, segment, protect workloads and data. The mistakes that sink it
are well known and avoidable. And it doesn't end: Zero Trust is a programme that reassesses itself just as
it reassesses access. This is where the series closes, nineteen chapters from principle to practice, but
for your network it is the starting point.
