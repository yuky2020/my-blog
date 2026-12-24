---
title: "SASE and Zero Trust: security that follows the user"
description: "If users and resources are everywhere, security can't sit in a data centre. SASE moves networking and security into the cloud, to the edge near the user, with ZTNA as the access component. How it fits with Zero Trust."
slug: "sase-e-zero-trust"
date: 2026-07-07T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Cloud
keywords:
    - SASE
    - SSE
    - ZTNA
    - SWG
    - CASB
image: "cover-en.jpg"
toc: true
links:
  - title: "Wikipedia — Secure access service edge"
    description: "Origin of the term, coined by Gartner in 2019, and its components."
    website: https://en.wikipedia.org/wiki/Secure_access_service_edge
---

## Why it matters

[ZTNA]({{< relref "post/ztna-oltre-la-vpn" >}}) solves access to applications, but a company also needs to
browse safely, filter traffic and protect data going to SaaS. If users and resources are everywhere, sending
all traffic through a central data centre (to "inspect" it) is absurd and slow. **SASE (Secure Access Service
Edge)** moves networking and security into the **cloud, to the edge near the user**, and includes ZTNA as the
access piece. It's Zero Trust following the user instead of waiting for them at the perimeter. For the general
picture of SASE see also the [dedicated article]({{< relref "post/sase" >}}).

## The "tromboning" problem

With resources in the cloud and users at home, the traditional model takes an absurd detour: the remote user
connects by VPN to the data centre, goes out from there to the SaaS, and the response makes the same trip
backwards. This "tromboning" adds latency and loads a data centre that is no longer the centre of anything.

```mermaid
flowchart LR
    U[Remote user] -->|VPN| DC[Data centre]
    DC -->|inspection| SaaS[(SaaS / Cloud)]
    SaaS --> DC --> U
    style DC fill:#fde2e4,stroke:#e63946
```

SASE removes the detour: the user connects to the nearest **cloud point of presence**, where inspection and
policy happen, and goes straight to the resource.

## The SASE components

SASE combines **network** and **security** functions delivered as a cloud service. The security side is often
called **SSE (Security Service Edge)**:

| Component | Function |
|---|---|
| **ZTNA** | Zero Trust access to applications (ch. 07) |
| **SWG** (Secure Web Gateway) | filters browsing, blocks malware and dangerous sites |
| **CASB** (Cloud Access Security Broker) | controls SaaS usage, applies data policies |
| **FWaaS** (Firewall as a Service) | firewall in the cloud |
| **DLP** | prevents sensitive data leaks (ch. 18) |
| **SD-WAN** | the network side: routes traffic optimally |

## Where Zero Trust sits

SASE *isn't* Zero Trust: it's a **delivery model** (security as a service at the edge) in which Zero Trust is
the access principle. The glue is identity: every component, from ZTNA to SWG, applies policies based on who
the user is and what state the device is in, not on where it is. In practice SASE puts the
[PEPs]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}) in the cloud, at the edge, instead of in the data
centre.

```mermaid
flowchart LR
    U[User anywhere] --> POP["SASE cloud POP<br/>(PEP: ZTNA+SWG+CASB)"]
    ID[IdP] --> POP
    POP --> I((Internet / SaaS))
    POP --> APP[Private apps]
    style POP fill:#fde2e4,stroke:#e63946
```

## The trade-off: depending on the vendor

SASE concentrates a huge amount of traffic and policy in one cloud vendor. It's powerful (a single place to
apply Zero Trust to all traffic) but it creates a critical dependency: availability, geographic coverage of
the POPs, and trust in the vendor that sees (and potentially decrypts) the traffic. Choose it with the same
criteria you use to choose an IdP: it's infrastructure you trust with everything.

## Lab

Commercial SASE can't be reproduced in a lab, but you can assemble its open source pieces to understand the
logic:

1. A ZTNA (ch. 07) for access to private apps.
2. A browsing proxy (Squid + filters, or an open source SWG) as secure web gateway.
3. A shared IdP that feeds the policies of both.
4. Check that a user, authenticated once, gets filtered browsing **and** per-app access, with consistent
   identity-based policies.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> isn't SASE just a bundle of old products (proxy, firewall, VPN) relabelled as Zero Trust?</summary>
<p>The criticism is partly fair, and that's why it's worth separating the model from the marketing. It's true
that the building blocks (web gateways, firewalls, access brokers) have existed for years. What's really new
about SASE is <em>where</em> and <em>how</em> they're delivered: not appliances in the data centre that the
user has to reach, but services distributed at the cloud edge, with a <em>unified</em>, identity-centred policy
plane. The difference isn't cosmetic: it removes tromboning and, above all, makes every function apply the
<em>same</em> decision based on identity and device, instead of ten products with ten disconnected logics. That
said, the risk of relabelling is real: a vendor selling a VPN and a proxy under the "SASE/Zero Trust" banner,
without a unified policy plane and without per-resource verification, is using the word, not the model. The
yardstick remains the one in
<a href="/p/zero-trust-i-cinque-principi/">chapter 01</a>.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

SASE moves networking and security into the cloud, to the edge near the user, with ZTNA as the access
component and identity as the glue. It isn't Zero Trust, it's the way to deliver it when users and resources
are everywhere. So far we've verified users and applications; the next chapter adds an actor that explicit
verification can't ignore: the device and its posture.
