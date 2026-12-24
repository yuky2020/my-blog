---
title: "Microsegmentation in Zero Trust"
description: "Assuming breach means containing whoever is already inside. Microsegmentation pushes the PEP down to the single workload: each one talks only to what it needs, by identity and not by IP. How it stops lateral movement."
slug: "microsegmentazione-nello-zero-trust"
date: 2026-06-23T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Firewall
keywords:
    - microsegmentazione
    - movimento laterale
    - segmentazione
    - network policy
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "The role of segmentation in the Zero Trust architecture."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

The "assume breach" principle has a direct consequence: if the attacker will be inside, you need to limit
where they can go. Microsegmentation is the network-level answer: push the
[PEP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}) down to the **single workload**, so that each
one talks only to what it needs. It is the main tool against lateral movement, and the concrete
translation of Zero Trust on the network plane.

> This chapter frames microsegmentation in the Zero Trust context. For the operational how-to
> (Kubernetes NetworkPolicies, default deny, examples) see the dedicated deep dive
> [Microsegmentation: splitting the network down to the single workload]({{< relref "post/network-microsegmentation" >}}).

## Macro, micro, and Zero Trust

Classic segmentation splits the network into a few zones with [VLANs]({{< relref "post/vlan-hopping-and-switch-hardening" >}})
and firewalls; inside each zone, everything talks to everything. Microsegmentation removes that trusted
"inside":

```mermaid
flowchart LR
    subgraph Z["Classic zone"]
        a1[Web] <--> a2[App] <--> a3[DB]
        a1 <-->|free| a3
    end
    subgraph M["Microsegmented (Zero Trust)"]
        b1[Web] -->|:8080| b2[App] -->|:5432| b3[DB]
        b1 -.denied.-> b3
    end
```

In the Zero Trust model there is no trusted zone: every pair of workloads is a boundary with its own
policy. It is the "never trust" principle applied to east-west traffic (between servers), not only to
north-south traffic (towards the Internet).

## Identity, not address

Zero Trust microsegmentation isn't based on the IP, which is ephemeral and forgeable, but on the
workload's **identity**: a label, a role, a certificate. It is the same shift we made for users
([identity as the perimeter]({{< relref "post/identita-il-nuovo-perimetro" >}})), applied to services.
The rule "the DB only accepts from the *app* role" holds even when the pod IPs change at every restart.

When the boundary also has to **authenticate and encrypt** communication, identity-based segmentation
meets [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}): the policy says who can talk to whom,
mTLS proves it really is that whom.

## Default deny: the starting point

As in the dedicated deep dive, microsegmentation only works if you start from **deny everything** and
open just the necessary routes: the opposite of an internal network where, once past the
[perimeter firewall]({{< relref "post/stateful-firewalls-nftables" >}}), everything talks to everything.
In PDP/PEP language: the PEP in front of each workload denies by default and allows only what the PDP
explicitly authorises.

## The prerequisite: knowing the flows

The hard part isn't writing the rules, it is **knowing** which flows are legitimate. Without that map,
default deny switches off the application. That is why microsegmentation starts with observation
(see [telemetry and analytics]({{< relref "post/telemetria-e-analytics-zero-trust" >}})): you collect the
real flows, build the map, then turn it into policy. Tools based on
[eBPF]({{< relref "post/ebpf-network-security" >}}) such as Cilium observe and then enforce.

## Lab

In a test cluster with a CNI that supports NetworkPolicies (Calico, Cilium):

1. Deploy web, app, db with their respective labels.
2. Apply an ingress `default-deny`: everything gets blocked.
3. Open only web→app and app→db; check that web→db stays denied.
4. Demonstrate containment: from a shell in the web pod, try to reach the db and watch it get refused.
   The [dedicated]({{< relref "post/network-microsegmentation" >}}) deep dive has the complete YAML
   examples.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't microsegmenting everything produce thousands of rules that are impossible to maintain?</summary>
<p>The risk is real, and it is the reason microsegmentation <em>by identity</em> is manageable where
segmentation by IP would not be. If the rules were "IP 10.0.0.5 can talk to 10.0.0.9", with ephemeral
hosts it would be unmanageable. But Zero Trust policy is written on <em>roles</em> ("<code>web</code>
workloads talk to <code>app</code> workloads on the application port"), and a single rule covers all
present and future instances of those roles. The number of rules grows with the types of service, not
with the number of machines. On top of that the policy lives in the PDP, in one place, and it is
<a href="/p/policy-as-code-con-opa/">versioned code</a>, not scattered configuration. Work remains, which
is why you don't microsegment everything to the same level, but start from the most valuable data; still,
it is work that scales with the architecture, not with the inventory.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Microsegmentation is Zero Trust applied to server-to-server traffic: no trusted zone, an identity-based
boundary around every workload, default deny, and containment of lateral movement. It requires knowing
the real flows before closing things. It is half of the network access story; the other half is how the
remote user reaches resources without a VPN that "brings them inside": that is ZTNA, the next chapter.
