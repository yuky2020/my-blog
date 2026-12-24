---
title: "BGP route leaks: RFC 9234 roles, the OTC attribute, and ASPA"
description: "A route leak is not a hijack: the announcement is valid, it just travels where it shouldn't. How customer/provider/peer relationships work, how BGP Roles and the OTC attribute stop leaks on a single link, and how ASPA detects them across the entire AS_PATH."
slug: "bgp-route-leaks-roles-aspa"
date: 2026-11-04T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Threat Modeling
keywords:
    - BGP
    - route leak
    - RFC 9234
    - OTC
    - ASPA
    - valley-free
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 7908 — Problem Definition and Classification of BGP Route Leaks"
    description: "Defines route leaks and classifies their six main types."
    website: https://www.rfc-editor.org/rfc/rfc7908
  - title: "RFC 9234 — Route Leak Prevention and Detection Using Roles in BGP"
    description: "The Role capability and the Only to Customer (OTC) attribute to prevent leaks on a single link."
    website: https://www.rfc-editor.org/rfc/rfc9234
  - title: "RFC 6811 — BGP Prefix Origin Validation"
    description: "Origin validation using ROAs, which alone does not cover route leaks."
    website: https://www.rfc-editor.org/rfc/rfc6811
  - title: "draft-ietf-sidrops-aspa-verification"
    description: "The AS_PATH verification procedure based on ASPA objects (evolving IETF document)."
    website: https://datatracker.ietf.org/doc/draft-ietf-sidrops-aspa-verification/
---

## Why it matters

In the [post on BGP and RPKI]({{< relref "post/bgp-security-rpki" >}}) we saw how Route Origin Validation
(ROV, RFC 6811) catches anyone announcing a prefix they don't own. Yet the most common kind of BGP incident
is not a hijack: it is a **route leak**. An AS re-announces routes learned from a provider or a peer to a third party,
unintentionally turning itself into free transit for a slice of the Internet. The prefix has the right origin,
the ROA is valid, and traffic still ends up crammed onto a small link that cannot handle it: an outage, or interception if
the leaker is malicious.

The reason is structural: BGP knows nothing about business relationships between ASes. Only the router
operator's configuration knows them, and one forgotten filter is all it takes.

## How it works

There are three relationships between ASes: **customer→provider** (you pay for transit), **peer** (settlement-free exchange of
each other's customer routes), and the IXP route server case. The economic rule is the *valley-free* model:
a legitimate path goes up toward providers, crosses at most one peer link, and then goes down toward customers:

$$\text{AS\_PATH} \;\in\; \text{up}^{*}\;\,\text{peer}^{\le 1}\;\,\text{down}^{*}$$

A leak is a "valley": the route goes down and then back up (customer → another provider, or peer → another peer).

```mermaid
flowchart LR
    P1["Provider A"] -->|routes| C["Customer AS<br/>(multihomed)"]
    C -. "LEAK: re-announces<br/>A's routes" .-> P2["Provider B"]
    P2 --> I["Rest of Internet<br/>sees path via C"]
    classDef bad stroke:#d33,stroke-width:2px
    class C bad
```

Two complementary mechanisms counter this:

- **BGP Roles + OTC (RFC 9234)**: each session declares its local role (`provider`, `customer`, `peer`,
  `rs-server`, `rs-client`) in the OPEN message. If the two sides don't match up, the session does not come up. Routes
  sent down to a customer or a peer get stamped with the **Only To Customer (OTC)** attribute, which from that point on
  prevents them from being re-advertised to providers and peers.
- **ASPA**: the owner of an AS publishes a signed object in RPKI listing its authorized
  providers. A router validating the `AS_PATH` can check that every "upward" hop goes to a declared
  provider: if it doesn't, the path is a valley.

## The attack

A leak requires no exploit: a missing export policy is enough. In FRR, a multihomed customer with no
outbound filters forwards everything it learns:

```text
router bgp 64500
 neighbor 192.0.2.1 remote-as 64501      ! provider A
 neighbor 198.51.100.1 remote-as 64502   ! provider B
 address-family ipv4 unicast
  neighbor 192.0.2.1 route-map PERMIT-ALL in
  neighbor 198.51.100.1 route-map PERMIT-ALL out   ! re-announces A's routes to B
```

From an observer's perspective, the giveaway is an `AS_PATH` where a small AS sits between two large providers:

```bash
# paths for a prefix passing through the suspicious AS (64500) between two transits
vtysh -c "show bgp ipv4 unicast 203.0.113.0/24 bestpath"
vtysh -c "show bgp ipv4 unicast regexp _64502_64500_64501_"
```

An `AS_PATH` like `64502 64500 64501 ...` is the classic signature: B reaches A by going through a customer of both.

## The defense

**1. Roles and OTC on each link.** In FRR (from 8.x onward) the role is declared per neighbor; `strict-mode`
requires the peer to support it as well:

```text {hl_lines=[3,5,7]}
router bgp 64500
 neighbor 192.0.2.1 remote-as 64501
 neighbor 192.0.2.1 local-role customer strict-mode
 neighbor 198.51.100.1 remote-as 64502
 neighbor 198.51.100.1 local-role customer strict-mode
 neighbor 203.0.113.9 remote-as 64510
 neighbor 203.0.113.9 local-role provider
```

With this setup, routes learned from the two providers arrive tagged with OTC (the AS of the provider that
received them from above) and our router **does not export them** to the other provider. The RFC 9234 rules,
in summary:

| Direction | Condition | Action |
|---|---|---|
| Receive from provider/peer | OTC absent | set OTC = neighbor's AS |
| Receive from customer | OTC present | route leak, ineligible |
| Receive from peer | OTC ≠ neighbor's AS | route leak, ineligible |
| Send to customer/peer | OTC absent | set OTC = local AS |
| Send to provider/peer | OTC present | do not send |

**2. ASPA along the path.** The object declares who is allowed to act as a provider for an AS (conceptual structure,
not the binary RPKI format):

```text
ASPA  customer-AS: 64500   provider-AS-list: [64501, 64502]
```

The verifier walks the `AS_PATH` and, for each adjacent pair, checks `provider+(a, b)`. If it finds an
unauthorized "upward" hop, the path is **Invalid** and should be dropped or deprioritized (local-pref). Key difference
compared to OTC: ASPA also protects networks that don't have roles configured with their direct neighbor, though it needs
to be adopted by the AS owners along the path and the draft is still evolving; treat it as
defense in depth.

**3. The bare minimum, always.** Outbound prefix-lists for customers, `maximum-prefix` on peers, and
inbound `AS_PATH` filters (no Tier-1 transit AS behind a customer) remain the first
layer: ROV, OTC, and ASPA complement them, they do not replace them.

## Lab

With [containerlab]({{< relref "post/building-a-security-homelab" >}}), create three FRR nodes: `A` (AS 64501),
`B` (AS 64502), and `C` (AS 64500, customer of both), plus a prefix `203.0.113.0/24` originated by A.

1. With no roles or filters on C, verify with `show bgp` on B that the path to the prefix goes through `C`.
2. Add `local-role customer` on C toward A and B (and `provider` on the opposite side). Which path does B see now?
3. Why does `strict-mode` matter if A does not support RFC 9234 yet?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>B has two paths: direct (<code>64501</code>) and via C (<code>64500 64501</code>). If B prefers the second one (the AS_PATH is longer, but normally a route learned from a customer has a higher local-pref, and that wins), its traffic to A transits C's link: that is the leak.</li>
<li>The routes C learns from A arrive with OTC=64501; C does not export them to B ("send to provider with OTC present" rule). B sees only the direct path.</li>
<li>Without <code>strict-mode</code>, the session comes up even if the neighbor does not send the Role capability, in which case no OTC is set on A's side: the leak remains possible. With <code>strict-mode</code>, the session fails to establish, making the lack of support immediately obvious.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

A route leak is a problem of *intent*, not signatures: ROV proves who owns the prefix, not
who is allowed to carry it. BGP Roles with OTC close the gap link by link at almost zero cost, while ASPA extends
the check across the entire `AS_PATH`. Together with RPKI and basic filters, they form defense in depth for
inter-domain routing.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
