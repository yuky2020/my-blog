---
title: "RTBH and BGP Flowspec: stopping a DDoS before it saturates the link"
description: "When a volumetric attack saturates the uplink no local firewall can help: you need to filter upstream. How remote triggered black hole (RFC 5635, RFC 7999) and BGP Flowspec (RFC 8955) work, with FRRouting and BIRD configurations."
slug: "rtbh-bgp-flowspec-ddos-mitigation"
date: 2026-11-03T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Firewall
    - Linux
keywords:
    - RTBH
    - BGP Flowspec
    - blackhole community
    - uRPF
    - DDoS mitigation
    - FRRouting
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 5635 — Remote Triggered Black Hole Filtering with uRPF"
    description: "Describes the RTBH technique: a discard next-hop announced via BGP and enforced by uRPF."
    website: https://www.rfc-editor.org/rfc/rfc5635
  - title: "RFC 7999 — BLACKHOLE BGP Community"
    description: "Defines the well-known community 65535:666 used to ask a neighbour to drop traffic towards a prefix."
    website: https://www.rfc-editor.org/rfc/rfc7999
  - title: "RFC 8955 — Dissemination of Flow Specification Rules"
    description: "The BGP Flowspec specification, which distributes per-flow filter rules instead of destination-only ones."
    website: https://www.rfc-editor.org/rfc/rfc8955
  - title: "RFC 4732 — Internet Denial-of-Service Considerations"
    description: "Overview of how DoS attacks hit infrastructure and of the possible countermeasures."
    website: https://www.rfc-editor.org/rfc/rfc4732
---

## Why it matters

In the [anatomy of a DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}}) we saw that a volumetric attack
doesn't stop at the target: when the malicious traffic exceeds the link capacity, the good packet and the bad
one are dropped with the same probability, and no firewall on your premises can fix it, because the bottleneck
is *before* the firewall. If the uplink is $C = 10\,\text{Gbit/s}$ and $A = 40\,\text{Gbit/s}$ of attack
arrive, the fraction of legitimate traffic that survives is about

$$f \approx \frac{C}{A + L} = \frac{10}{40 + L} \lesssim 25\%$$

where $L$ is the legitimate traffic. The solution is to move the filtering upstream, onto the provider's or
the IXP's router, where there is enough capacity. BGP, the protocol that already tells those routers where to
send packets, can also tell them what to throw away. Two tools: **RTBH** (crude but universal) and
**Flowspec** (surgical).

## How it works

**RTBH (Remote Triggered Black Hole).** The customer announces to the provider the prefix under attack
(usually a `/32` or `/128`) tagged with the `BLACKHOLE` community (`65535:666`, RFC 7999). The provider
installs a route to a discard next-hop (`Null0`), so *all* traffic towards that address disappears at the
edge of its network. The cost is clear: the victim becomes unreachable, but the rest of the infrastructure
survives. Blackholing can also be applied per source, with [uRPF]({{< relref "post/anti-spoofing-bcp38-urpf" >}})
rules (RFC 5635).

**Flowspec.** With the BGP *flow-spec* address family (RFC 8955) you announce match rules (destination,
source, protocol, ports, length, TCP flags) and actions (drop, rate-limit, redirect). So you can drop only UDP
from source port 123 towards the `/32` under attack and leave the rest alive.

```mermaid
flowchart LR
    I[Internet: 40 Gbit/s attack] --> E[Provider edge router]
    C[Customer router] -- "BGP: 198.51.100.10/32 + 65535:666" --> E
    C -- "BGP flowspec: UDP src-port 123 -> drop" --> E
    E -->|RTBH: Null0| D[(discard)]
    E -->|Flowspec: matching traffic only| D
    E -->|remaining traffic| C
```

## The attack (and its side effects)

The risk isn't an exploit but misuse of the mechanism, and it should be modelled as in
[threat modeling]({{< relref "post/threat-modeling-networks" >}}):

- **The blackhole finishes the attacker's job.** With RTBH on the `/32` the target is offline: the DDoS has
  achieved its goal, even if the network is safe. That's why it's better to mitigate with Flowspec or
  scrubbing when possible.
- **Unauthorised announcements.** If the provider accepts a blackhole community from anyone, a customer (or a
  compromised BGP session) can make other people's prefixes disappear. So accepted prefixes must be validated
  against the IRR and [RPKI]({{< relref "post/bgp-security-rpki" >}}).
- **Prefixes that are too wide.** A `/24` tagged `BLACKHOLE` instead of a `/32` removes 256 addresses from
  the network.

From a customer router you check that the announcement went out and that the neighbour accepted it:

```bash
vtysh -c "show ip bgp 198.51.100.10/32"
vtysh -c "show bgp neighbors 192.0.2.1 advertised-routes"
```

## The defence

On the customer side, with FRRouting, you prepare in advance a route-map that tags the `/32` and a discard
next-hop, so during the attack one command is enough:

```text {hl_lines=[2,5,16]}
! 1. static discard route, tagged and announced
ip route 198.51.100.10/32 Null0 tag 666
route-map RTBH permit 10
 match tag 666
 set community 65535:666 no-export
 set local-preference 200
!
router bgp 64500
 neighbor 192.0.2.1 remote-as 64496
 address-family ipv4 unicast
  redistribute static route-map RTBH
  neighbor 192.0.2.1 prefix-list RTBH-OUT out
 exit-address-family
!
ip prefix-list RTBH-OUT seq 5 permit 198.51.100.0/24
ip prefix-list RTBH-OUT seq 10 permit 198.51.100.0/24 ge 32
```

The prefix-list lets out the normal announcement of the block (`seq 5`, without which the whole network would
disappear) and only the `/32`s inside the block (`seq 10`), nothing else.
On the provider side (or on your own edge with BIRD) you accept the community only from trusted sessions and
only for the customer's prefixes:

```text {hl_lines=[3,4,5]}
filter from_customer {
    if net ~ [198.51.100.0/24{32,32}] && (65535, 666) ~ bgp_community then {
        bgp_next_hop = 192.0.2.254;   # discard address
        bgp_local_pref = 200;
        accept;
    }
    reject;
}
```

For flows that can be described precisely, FRRouting supports Flowspec with `address-family ipv4 flowspec`
and `neighbor X activate`; the provider's edge routers then have to translate the rules into hardware ACLs, so
it's wise to set limits on the number of rules accepted (`maximum-prefix`). The provider should reject rules
that don't concern the customer's addresses (the validation in RFC 8955 §6). All of this should go together
with [anti-spoofing filters]({{< relref "post/anti-spoofing-bcp38-urpf" >}}) and
[CoPP]({{< relref "post/control-plane-policing" >}}) to protect the routers themselves.

## Lab

With three FRR routers in containerlab (customer `AS64500`, provider `AS64496`, an "Internet" that generates
traffic), see the [roadmap]({{< relref "post/network-security-roadmap" >}}):

1. From the Internet node run `ping -f 198.51.100.10` towards a customer host and watch the traffic on the customer's `eth1`.
2. On the customer add `ip route 198.51.100.10/32 Null0 tag 666` with the route-map above. What do you see with `show ip route 198.51.100.10` on the provider?
3. Try announcing `198.51.100.0/24` with the community too: what should the provider's filter do and why?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>The traffic arrives on the customer link at full rate: this is the condition the blackhole has to avoid.</li>
<li>The provider has a route for the <code>/32</code> with next-hop <code>192.0.2.254</code> (discard) and community <code>65535:666</code>: the ping no longer leaves its edge and the counter on the customer's <code>eth1</code> stops.</li>
<li>The filter rejects it: the <code>{32,32}</code> expression accepts only <code>/32</code>. If it got through, every host in the <code>/24</code> would be unreachable because of an announcement mistake.</li>
</ol>
</details>
{{< /rawhtml >}}

## Wrapping up

RTBH and Flowspec move the defence from the target to the point where there's enough bandwidth to absorb the
attack. The blackhole is simple and almost universal, but sacrifices the victim; Flowspec is precise but
requires trust and tight limits on the provider. In both cases the safety of the announcement (prefix-list,
RPKI, `maximum-prefix`) matters as much as the mitigation.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
