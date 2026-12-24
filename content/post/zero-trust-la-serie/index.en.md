---
title: "Zero Trust in practice: the series"
description: "A 19-chapter series to really understand and build Zero Trust: from the five principles to identity as the perimeter, ZTNA, microsegmentation, mTLS, policy as code and migration. Map and reading order."
slug: "zero-trust-la-serie"
date: 2026-05-12T09:00:00+02:00
lastmod: 2026-05-12T09:00:00+02:00
weight: 2
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
keywords:
    - Zero Trust
    - ZTA
    - serie Zero Trust
    - NIST 800-207
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "The reference document that defines the principles of Zero Trust."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why this series

"Zero Trust" has become a marketing term: every product promises it, few explain it. But under the noise
there's a concrete, verifiable change of paradigm: stop trusting the network and start verifying every
access, always, based on identity and context. This 19-chapter series takes the concept apart into its
real pieces and shows how to build it, with configuration examples and reproducible labs. It's the
natural follow-up to the introductory post
[Zero Trust Architecture]({{< relref "post/zero-trust-architecture" >}}).

## The thread

Zero Trust isn't a product you buy, but an architecture you build in layers. The series follows this
order:

```mermaid
flowchart TD
    P["Principles<br/>(ch. 01-02)"] --> I["Identity<br/>(ch. 03-04)"]
    I --> M["Policy engine<br/>(ch. 05)"]
    M --> R["Network and access<br/>(ch. 06-08)"]
    R --> D["Devices and privileges<br/>(ch. 09-10)"]
    D --> W["Workload identity<br/>(ch. 11-14)"]
    W --> C["Continuous verification<br/>(ch. 15-16)"]
    C --> E["Extensions: cloud, data<br/>(ch. 17-18)"]
    E --> MIG["Migration<br/>(ch. 19)"]
    style P fill:#fde2e4,stroke:#e63946
```

## The chapters

**Foundations**
- 01 — The five principles of Zero Trust
- 02 — Beyond the perimeter: why the castle-and-moat model is no longer enough

**Identity**
- 03 — Identity is the new perimeter
- 04 — Phishing-resistant MFA (FIDO2/WebAuthn)
- 05 — PDP and PEP: the engine that decides and enforces policy

**Network and access**
- 06 — Microsegmentation in Zero Trust
- 07 — ZTNA: access beyond the VPN
- 08 — SASE and Zero Trust

**Devices and privileges**
- 09 — Device trust and endpoint posture
- 10 — Least privilege and Just-in-Time access

**Workload identity**
- 11 — Workload identity with mTLS
- 12 — SPIFFE and SPIRE
- 13 — Service mesh and Zero Trust
- 14 — Policy as code with OPA

**Verification and observability**
- 15 — Continuous verification and risk-adaptive access
- 16 — Telemetry and analytics in Zero Trust

**Extensions and path**
- 17 — Zero Trust in the cloud
- 18 — Zero Trust for data
- 19 — Migrating to Zero Trust: maturity, roadmap, common mistakes

## Who it's for

For anyone who designs or administers networks and systems and wants to understand Zero Trust beyond
the slogan: what it means in terms of identity, policy, segmentation and verification, and which concrete
tools make it happen. Each chapter stands alone but builds on the previous ones; reading in order gives
the full picture.

## Conventions

Each chapter has a **Why it matters** section, the body with diagrams and examples, a reproducible
**Lab** and an awkward question at the end. The examples favour open source tools
(FreeRADIUS, OPA, SPIRE, Istio/Linkerd, Open vSwitch) and containerlab lab environments.

## Conclusion

You understand Zero Trust by building it. This series starts from the principles and gets to migration,
piece by piece, without slogans. We start with the next chapter: the five principles that define what
Zero Trust really is, and what it isn't.
