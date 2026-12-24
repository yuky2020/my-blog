---
title: "Beyond the perimeter: why the castle and moat are no longer enough"
description: "For decades network security was a perimeter: trusted inside, untrusted outside. Cloud, mobile and remote work dissolved that boundary, and lateral movement made the model dangerous. Why the perimeter stopped working."
slug: "oltre-il-perimetro"
date: 2026-05-26T09:00:00+02:00
lastmod: 2026-05-26T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Threat Modeling
keywords:
    - perimetro di rete
    - castello e fossato
    - movimento laterale
    - deperimetrizzazione
image: "cover-en.jpg"
toc: true
links:
  - title: "Google BeyondCorp"
    description: "The case that made dropping the corporate perimeter popular."
    website: https://cloud.google.com/beyondcorp
---

## Why it matters

To understand where Zero Trust is going you need to understand what it's replacing. The model that has dominated
network security for thirty years is the **castle and moat**: a strong perimeter (firewall, VPN) that
separates the trusted "inside" from the hostile "outside". It worked as long as inside and outside were
clear physical places. Today they aren't, and the model is not just insufficient: it is actively
dangerous. This is the problem the [five principles]({{< relref "post/zero-trust-i-cinque-principi" >}})
solve.

## The castle-and-moat model

```mermaid
flowchart LR
    I((Internet)) -->|moat:<br/>firewall / VPN| P
    subgraph P["Perimeter (everything trusted)"]
        A[Server] <--> B[Workstation]
        B <--> C[Database]
        A <--> C
    end
    style P fill:#e8f0fe,stroke:#4361ee
```

The idea: authenticate once at the entrance (the VPN), then move freely inside. Trust
is **binary and positional**: you're inside, so you're trusted. Simple, and for that reason adopted
everywhere.

## What broke it

Three changes dissolved the perimeter:

- **Cloud**: resources are no longer "inside". A SaaS application or a workload on a public cloud
  lives outside the perimeter by definition. Where do you dig the moat around something you don't
  own?
- **Mobile and remote work**: users are no longer "inside". They connect from home, from a café, from a
  phone. The perimeter becomes riddled with VPNs, and the VPN grants exactly what we don't want:
  broad network access once you're in.
- **Lateral movement**: the attacker doesn't stay "outside". Once a single internal host is
  compromised (an opened attachment, a stolen credential), the model that trusts everything inside hands
  them the whole network.

## The original sin: implicit trust

The flaw isn't technical, it's conceptual: **network position grants trust**. In the castle,
a packet coming from an internal IP is treated as legitimate. But an attacker with a foot
inside generates packets from internal IPs. Implicit trust turns a single compromise into
a disaster.

```mermaid
flowchart LR
    E["Phishing →<br/>1 compromised host"] -->|flat, trusted network| L1[Server 1]
    E --> L2[Server 2]
    E --> DB[(Database)]
    style E fill:#fde2e4,stroke:#e63946
```

It is the same mechanism that [microsegmentation]({{< relref "post/microsegmentazione-nello-zero-trust" >}})
and [layer 2]({{< relref "post/layer2-attacks-arp-spoofing" >}}) defences try to contain: the
problem isn't getting in, it's the freedom of movement afterwards.

## The turning point: BeyondCorp

The case that made the alternative concrete is Google's **BeyondCorp**: moving access
controls from the network perimeter to every single request, basing them on identity and device instead
of the network. The radical idea: treat the internal network as **just as hostile as the Internet**. No
VPN that "brings you inside"; every application verifies every access on its own.

## From the moat to verification

This is the shift: trust stops being a place (inside the perimeter) and becomes a
**decision** (is this request, now, from this identity and this device, legitimate?). The
perimeter doesn't vanish altogether, it remains useful as a first line, but it stops being the basis of
trust. The basis becomes [identity]({{< relref "post/identita-il-nuovo-perimetro" >}}).

## Lab

A mapping exercise, not a configuration one:

1. Draw your network's current perimeter: where are the firewalls and VPNs?
2. List the resources that sit **outside** that perimeter (SaaS, cloud) and the users who connect
   from outside. How much of the real traffic actually crosses the moat?
3. Pick an internal host and ask yourself: if it were compromised now, what other resources could it
   reach without meeting a single control? That list is the cost of implicit trust.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the internal network must be treated as hostile, are firewalls and VPNs useless and to be thrown away?</summary>
<p>No, they change role. The perimeter firewall stays useful as basic hygiene (it reduces noise,
blocks scans and obviously unwanted traffic) but stops being what trust is <em>founded</em>
on. The VPN is the most delicate case: in its classic form it gives flat network access once
connected, and that is exactly the Zero Trust anti-pattern; it is replaced by
<a href="/p/ztna-oltre-la-vpn/">ZTNA</a>, which gives access to the single application and not to the network.
So: the perimeter becomes one layer among many (defence in depth), not the layer. The mistake
is to throw everything away and believe that a "Zero Trust" product replaces it all; the model is layered,
and the old perimeter is one of the layers, no longer the foundation.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The castle and moat fell because inside and outside stopped being places: cloud,
mobile and lateral movement made positional trust a risk instead of a
protection. Zero Trust answers by moving trust from where you are to who you are and what state you're in. The
next chapter goes to the heart of this shift: identity as the new perimeter.
