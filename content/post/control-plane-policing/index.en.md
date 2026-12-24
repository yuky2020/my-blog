---
title: "Control plane protection: CoPP, infrastructure ACLs and GTSM"
description: "A router can forward millions of packets per second and still collapse under a few thousand aimed at itself. How data plane and control plane separation works, how the router CPU gets abused, and how to defend it with policing, infrastructure ACLs and GTSM."
slug: "control-plane-policing"
date: 2026-10-29T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Attacks
    - Linux
keywords:
    - CoPP
    - control plane
    - infrastructure ACL
    - GTSM
    - token bucket
    - router hardening
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 6192 — Protecting the Router Control Plane"
    description: "IETF guidelines for filtering and rate-limiting traffic directed to a router's control plane."
    website: https://www.rfc-editor.org/rfc/rfc6192
  - title: "RFC 5082 — The Generalized TTL Security Mechanism (GTSM)"
    description: "The mechanism that accepts only packets with TTL 255, proving the sender is one hop away."
    website: https://www.rfc-editor.org/rfc/rfc5082
  - title: "RFC 7454 — BGP Operations and Security"
    description: "Operational best practices for BGP, including session and control plane protection."
    website: https://www.rfc-editor.org/rfc/rfc7454
  - title: "nftables wiki — Meters and limit"
    description: "Documentation for limit, meter and dynamic sets for rate limiting in nftables."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Meters
---

## Why it matters

A router does two very different jobs. The **data plane** forwards packets that *pass through* the
device, usually in hardware (ASIC), at line rate. The **control plane** runs BGP, OSPF,
SSH, SNMP, ICMP: it handles packets *addressed to the router itself*, and it does so on a general-purpose CPU,
orders of magnitude slower. An attacker does not need to saturate your links: a few thousand
packets per second sent to one of the router's addresses are enough to peg the CPU at 100%, drop BGP
sessions due to missed keepalives, and turn a local issue into routing instability.

This article ties into [DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}}), which covers
link saturation, and [SNMP and SNMPv3]({{< relref "post/snmp-security-snmpv3" >}}): here the target is not
bandwidth, but the network device's CPU.

## How it works

Traffic arrives on an interface and a lookup decision sends it down one of two paths: the fast path
(transit) or the *punt path*, which is the queue leading to the CPU. Anything addressed to a router
interface, plus a few special cases (packets with IP options, expired TTL, ARP/ND, routing
multicast), gets "punted".

```mermaid
flowchart LR
    IN["Incoming packet"] --> L{"Destination:<br/>the router itself?"}
    L -- "no (transit)" --> DP["Data plane<br/>ASIC / forwarding"]
    L -- "yes (punt)" --> P["Policer<br/>CoPP"]
    P --> CPU["Control plane<br/>BGP, OSPF, SSH, SNMP"]
    DP --> OUT["Egress"]
```

Typical policing uses a **token bucket**: a bucket with capacity $b$ packets fills at a rate of
$r$ tokens per second; each packet consumes one token and, if the bucket is empty, gets dropped. The maximum
number of packets accepted over an interval $T$ is therefore

$$N_{\max}(T) = b + r \cdot T$$

The burst $b$ absorbs legitimate spikes (a BGP reconvergence sends a lot of messages at once), while $r$
is the sustained ceiling. Sizing both per traffic class is the core of CoPP.

## The attack

The targets are the services reachable on the router. A packet flood aimed at TCP port 179 (BGP) or
SSH, even from spoofed sources, forces the CPU to process handshakes and discard packets
in the stack. Using `hping3` from a lab host:

```bash
# SYN flood toward the test router's BGP port, random sources
hping3 -S -p 179 --flood --rand-source 192.0.2.1

# ICMP echo flood toward the router's loopback
hping3 --icmp --flood 192.0.2.1
```

If the BGP session shares the same punt queue as the flood, keepalives get dropped along with everything
else: once the hold timer expires the session drops, routes are withdrawn, and the damage far outweighs
the cost of the attack. The worst case is an attacker several hops away: without
filters, any host that can reach the loopback address can talk to the control plane.

## The defence

Three layers, from outermost to innermost.

**1. Infrastructure ACLs.** Router addresses (loopbacks, transit links) should not be
reachable from outside the network: drop at the network edge all traffic
destined for infrastructure address space, except what is actually needed (see
[anti-spoofing and BCP 38]({{< relref "post/anti-spoofing-bcp38-urpf" >}}) for source filtering).

**2. GTSM (RFC 5082).** For directly connected peers, the sender transmits with TTL 255 and the receiver accepts only
TTL 255: a packet that has crossed even a single router arrives with a lower TTL and is dropped. A
remote attacker therefore cannot open or disrupt the session.

**3. CoPP.** Per-class policing of traffic heading to the CPU. The equivalent on a Linux router, in nftables:

```bash {hl_lines=[7,8,9,12]}
table inet cp {
  set peers { type ipv4_addr; elements = { 198.51.100.2 } }

  chain input {
    type filter hook input priority 0; policy drop;
    # these two checks sit before established, otherwise they would only apply to the first packet
    tcp dport 179 ip ttl != 255 drop                      # GTSM
    tcp sport 179 ip ttl != 255 drop
    icmp type echo-request limit rate over 10/second burst 20 packets drop
    ct state established,related accept
    iif lo accept
    ip saddr @peers tcp dport 179 ip ttl 255 accept       # BGP: peers only, TTL 255 only (GTSM)
    ip saddr @peers tcp sport 179 ip ttl 255 accept
    ip saddr 10.0.0.0/24 tcp dport 22 ct state new limit rate 5/minute burst 10 packets accept
    icmp type echo-request accept                         # already rate-limited above
    ip protocol 89 ip ttl 1 accept                        # OSPF
    counter drop comment "tutto il resto verso il router"
  }
}
```

The highlighted lines are the core: BGP allowed only from known peers with TTL 255, ICMP with a token bucket
of $r = 10$ pkt/s and $b = 20$. The default policy is `drop`: anything unnecessary never reaches the CPU.
To tell if your limits are right, watch the counters (`nft list ruleset`) under normal conditions and use them
as a baseline, then alert on drops in your [SIEM]({{< relref "post/siem-log-correlation" >}}). On
Cisco/Juniper the same pattern is written with class-maps and policy-maps applied to the control plane.

## Lab

Using containerlab, set up two Linux routers `r1` and `r2` with a BGP session (FRR) and a host `atk`:

1. Apply the policy above on `r1`, then launch the SYN flood from `atk` toward port 179 on `r1`. Does the
   BGP session between `r1` and `r2` stay up? Why?
2. Remove the TTL checks and retry the flood from `atk`, which is two hops away: what changes?
3. With $b = 20$ and $r = 10$, what is the maximum number of echo-requests that get through in 5 seconds?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>The session stays up: the address of <code>atk</code> is not in the <code>peers</code> set, so its
SYNs hit the final <code>drop</code> rule without consuming the budget reserved for the peer.
Check the <code>drop</code> rule counter: it climbs while keepalives from <code>r2</code> keep going through.</li>
<li>If the attacker spoofs <code>r2</code>'s address, the source rule is no longer enough; with the
TTL check in place, the flood arrives with a TTL below 255 and is dropped. Removing it leaves only the
source filter, which spoofing bypasses.</li>
<li>$N_{\max}(5) = 20 + 10 \cdot 5 = 70$ packets.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

The control plane is the most fragile and most valuable part of a router: minimal CPU, all the routing logic.
Defence is layered: infrastructure ACLs so router addresses are not exposed, GTSM for adjacent peers,
and per-class policing so critical protocols are never starved by noise. Measure normal
traffic before setting limits, and alert on drops.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
