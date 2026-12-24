---
title: "PDP and PEP: the engine that decides and enforces policies"
description: "In Zero Trust every access goes through a decision. The Policy Decision Point makes it, the Policy Enforcement Point applies it in front of the resource. How this separation, described by NIST 800-207, becomes the heart of the architecture."
slug: "pdp-pep-il-motore-delle-policy"
date: 2026-06-16T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
keywords:
    - PDP
    - PEP
    - policy engine
    - NIST 800-207
    - policy administrator
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Logical Components"
    description: "The logical components of Zero Trust: policy engine, administrator, enforcement point."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

We have a [verified identity]({{< relref "post/identita-il-nuovo-perimetro" >}}) with
[strong authentication]({{< relref "post/mfa-resistente-al-phishing" >}}). But who decides whether *this*
identity can access *this* resource, *now*? And who enforces it? Zero Trust cleanly separates
the two jobs: one component **decides** (PDP), another **enforces** (PEP). It is the central
abstraction of [NIST 800-207]({{< relref "post/zero-trust-la-serie" >}}), and understanding it makes the
rest of the series readable as variations on this pattern.

## The two components

- **PDP — Policy Decision Point**: the brain. It evaluates every request against policies and
  signals (identity, device, context, risk) and produces a verdict: allow, deny, or challenge
  (e.g. ask for MFA).
- **PEP — Policy Enforcement Point**: the muscle. It sits **in front of** the resource, intercepts every
  request, queries the PDP and **applies** the verdict. No request reaches the resource
  without going through the PEP.

```mermaid
flowchart LR
    C[Client / workload] -->|request| PEP[PEP]
    PEP -->|asks: allow?| PDP[PDP]
    SIG[Signals:<br/>identity, device,<br/>context, risk] --> PDP
    POL[(Policy)] --> PDP
    PDP -->|verdict| PEP
    PEP -->|if allowed| R[Resource]
    PEP -.if denied.-> X[Block]
    style PDP fill:#fde2e4,stroke:#e63946
    style PEP fill:#e8f0fe,stroke:#4361ee
```

## Why separate them

The separation sounds academic, but it is what makes Zero Trust manageable:

- **One brain, many muscles**: policies are written and updated in **one** place (the PDP),
  while PEPs are distributed wherever they are needed: in front of a web app, a service, a network
  segment. Changing a policy does not require touching every enforcement point.
- **Consistency**: the same decision logic applies to the user in the browser, the service
  calling an API, the device. One model, not ten disconnected rules.
- **Auditability**: every decision passes through a point that can record it. The PDP is also the source
  of access logs (ch. 16).

## Control plane and data plane

NIST splits the PDP into two parts: the **Policy Engine**, which makes the decision, and the **Policy Administrator**, which
turns it into concrete actions: it establishes or closes the session and issues the credentials the PEP will use. The
key distinction is between:

- **Control plane**: where decisions are made (the PDP, with its two parts). It does not touch the data.
- **Data plane**: where the actual traffic flows (client → PEP → resource).

Keeping the control plane separate from the data plane means that whoever compromises a data
flow does not compromise the logic that governs access.

## Where you have already seen it

The PDP/PEP pattern recurs throughout the series under different names:

| Context | PEP | PDP |
|---|---|---|
| Wired/wireless access | switch/AP ([802.1X]({{< relref "post/nac-8021x" >}})) | RADIUS server |
| Web app / ZTNA | identity-aware proxy ([ZTNA]({{< relref "post/ztna-oltre-la-vpn" >}})) | policy broker |
| Microservices | [service mesh]({{< relref "post/service-mesh-e-zero-trust" >}}) sidecar | control plane / [OPA]({{< relref "post/policy-as-code-con-opa" >}}) |

Recognising the same pattern under different tools is half the job.

## Lab

Conceptual, with [OPA]({{< relref "post/policy-as-code-con-opa" >}}) as PDP and a reverse proxy as
PEP (covered in depth in ch. 14):

1. Put a reverse proxy (PEP) in front of a test app.
2. Configure it to call OPA (PDP) on every request, passing identity and context.
3. Write a policy "allow only group X to resource Y" and check that the proxy applies
   allow/deny according to OPA's verdict.
4. Change the policy in the PDP only and watch the effect without touching the proxy.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if every single request has to query the PDP, doesn't it become a bottleneck and a point of failure?</summary>
<p>It is the central tension of every PDP/PEP architecture, and you handle it without giving up the model. On the
performance side: PEPs <em>cache</em> decisions for the duration of a session or a short-lived
token, so you do not query the PDP on every packet but on every new session or
its re-evaluation; many PEPs evaluate policies locally (OPA runs as a sidecar next to the
service), removing the network call. On the availability side: you make the PDP redundant and
define an explicit fallback behaviour, <em>fail closed</em> (deny if the PDP does not answer)
for critical resources, so you do not open holes when the brain is unreachable. The bottleneck
is real only in a naive implementation with a remote PDP queried on every request; serious
architectures distribute it and cache it.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The heart of Zero Trust is a separation: the PDP decides, the PEP enforces, and the control plane
stays distinct from the data plane. Writing policies in one place and applying them in a thousand is what makes
the model consistent and manageable at scale. It is the pattern you will find, under other names, in every
following chapter, starting with the next one, where the PEP becomes the boundary around a single
workload: microsegmentation.
