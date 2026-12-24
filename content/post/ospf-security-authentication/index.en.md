---
title: "OSPF under attack: fake adjacencies, LSA injection and authentication"
description: "OSPF trusts anyone who speaks on the segment: a fake router can form an adjacency, inject LSAs and divert traffic. How the link-state database works, how it's attacked with scapy and how to defend it with cryptographic authentication, passive-interface and control plane filters."
slug: "ospf-security-authentication"
date: 2026-11-05T09:00:00+02:00
lastmod: 2026-11-05T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Packet Analysis
keywords:
    - OSPF
    - LSA injection
    - authentication
    - HMAC-SHA
    - passive-interface
    - link-state
    - FRR
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 2328 — OSPF Version 2"
    description: "The OSPFv2 specification, including Appendix D on authentication mechanisms."
    website: https://www.rfc-editor.org/rfc/rfc2328
  - title: "RFC 5709 — OSPFv2 HMAC-SHA Cryptographic Authentication"
    description: "Extends OSPFv2 cryptographic authentication to HMAC-SHA-1/256/384/512."
    website: https://www.rfc-editor.org/rfc/rfc5709
  - title: "RFC 7166 — Authentication Trailer for OSPFv3"
    description: "An authentication trailer for OSPFv3 independent of IPsec."
    website: https://www.rfc-editor.org/rfc/rfc7166
  - title: "FRRouting — OSPFv2 documentation"
    description: "Configuring OSPF, key-chains and authentication in FRR."
    website: https://docs.frrouting.org/en/latest/ospfd.html
---

## Why it matters

In the last few episodes we hardened BGP, the protocol *between* organisations. Inside your own network,
though, the work is done by an IGP, and in most campuses and data centres that's **OSPF**. Its trust model is
simple and fragile: every router that speaks OSPF on a segment is believed. If an attacker gets a host on a
VLAN where Hellos are running, they can become a full-fledged router, learn the entire topology and announce
fake routes. The result is traffic diversion (man-in-the-middle), a blackhole or a denial of service on the
control plane, without touching a single cable.

The problem is made worse by a habit: OSPF authentication is often off because "it's an internal network
anyway". With [threat modeling]({{< relref "post/threat-modeling-networks" >}}) of a real network you see
right away that this assumption only holds as long as no access port is compromised.

## How it works

OSPF is a **link-state** protocol that runs directly over IP (protocol 89, multicast `224.0.0.5` and
`224.0.0.6`). Three phases matter for security:

1. **Hello**: neighbours discover each other and form an adjacency if area, timers and authentication
   parameters match.
2. **Database exchange**: routers synchronise on the **LSAs** (Link State Advertisement), identified by type,
   ID and advertising router, with a *sequence number* and an *age*.
3. **SPF**: each router runs Dijkstra on the database and builds the routing table.

```mermaid
sequenceDiagram
    participant R1 as R1 (legitimate)
    participant A as Attacker (fake router)
    participant R2 as R2 (legitimate)
    A->>R1: Hello (area 0, matching timers)
    R1->>A: Hello (sees the attacker as a neighbour)
    A->>R1: DB Description / LS Request
    R1->>A: LS Update (entire database)
    A->>R1: LS Update (fake LSA: "cheaper" route)
    R1->>R2: flooding of the fake LSA
    Note over R1,R2: SPF recalculated: traffic goes through the attacker
```

RFC 2328 leaves the cost of a link to configuration. By convention, many devices derive it from bandwidth, with a configurable reference bandwidth:

$$\text{cost} = \max\!\left(1,\; \left\lceil \frac{BW_{\text{ref}}}{BW_{\text{link}}} \right\rceil\right)$$

Since the chosen path is the one with the lowest total cost, announcing a fictitious link with cost 1 is enough
to attract traffic: the attacker doesn't have to "beat" the real LSAs, only offer a shorter path.

## The attack

The prerequisite is a host on the segment and the ability to send raw packets. In a lab (containerlab with two
FRR routers and an attacker container) just watching the Hellos tells you whether there's authentication:

```bash
# Cleartext Hellos reveal area, timers and authentication type
tcpdump -ni eth1 -vv 'ip proto 89'
# ... OSPFv2, Hello, length 44, Router-ID 1.1.1.1, Area 0.0.0.0, Authentication Type: none (0)
```

If the `Authentication Type` is `none (0)` or `simple (1)`, the attacker already has everything: in the second
case the password travels in the clear in the header. With scapy you build a compatible Hello:

```python
from scapy.all import *
load_contrib("ospf")

hello = (
    Ether() / IP(src="10.0.12.99", dst="224.0.0.5", ttl=1)
    / OSPF_Hdr(src="9.9.9.9", area="0.0.0.0", authtype=0)
    / OSPF_Hello(mask="255.255.255.0", hellointerval=10, deadinterval=40,
                 router="10.0.12.1", neighbors=["1.1.1.1"])
)
sendp(hello, iface="eth1", inter=10, loop=1)
```

Once the adjacency is established, the attacker sends an `OSPF_LSUpd` with a Router-LSA or an External-LSA
announcing a victim prefix with metric 1. There's also a nasty trick: if the attacker announces an LSA with the
*router ID* of a real router and a higher sequence number, that router receives an LSA of its "own" that it
didn't generate and fights it by regenerating it, but the attacker can persist and cause lasting instability.
Even without getting that far, a flood of fake LSAs or Hellos saturates the CPU, which has to rerun SPF on every
change: it's the same scenario as [control plane protection]({{< relref "post/control-plane-policing" >}}).

## The defence

The defence has four layers, from the most important to the most optional.

**1. Cryptographic authentication.** OSPFv2 supports null, simple password and MD5 (RFC 2328, Appendix D).
MD5 alone is weak as a primitive; RFC 5709 introduces HMAC-SHA, to be preferred where the hardware supports it.
In FRR authentication is tied to a *key-chain* with a key identifier that allows rotation:

```text {hl_lines=[1,2,3,4,5,6,10,11,12]}
key chain OSPF-KEYS
 key 1
  key-string UnaChiaveLunghissimaEcasuale
  cryptographic-algorithm hmac-sha-256
 exit
exit
!
router ospf
 ospf router-id 1.1.1.1
 passive-interface default
 no passive-interface eth1
 network 10.0.12.0/24 area 0
!
interface eth1
 ip ospf authentication key-chain OSPF-KEYS
 ip ospf network point-to-point
```

With HMAC the packet carries an increasing *cryptographic sequence number*, used to discard replays: an
attacker who records the Hellos can't play them back. A rotation without interruption is done by adding key 2
with an overlapping `accept-lifetime`/`send-lifetime` window.

**2. `passive-interface default`.** Interfaces towards users must never send or accept Hellos: declare them
passive and enable OSPF explicitly only on the links between routers (highlighted above). The `point-to-point`
type also avoids the DR/BDR election on links that don't need it, reducing the surface.

**3. Control plane filters.** On a Linux router, protocol 89 is accepted only from known neighbours:

```bash
nft add table inet ospf
nft add chain inet ospf in '{ type filter hook input priority 0; policy accept; }'
nft add rule inet ospf in ip protocol 89 ip saddr != '{ 10.0.12.1, 10.0.12.2 }' drop
```

**4. Physical and L2 security.** The attacker has to be on the segment: [DHCP snooping and DAI]({{< relref "post/dhcp-snooping-dynamic-arp-inspection" >}}),
port security and [802.1X]({{< relref "post/nac-8021x" >}}) take away the prerequisite. For OSPFv3 there is no
v2 authentication header: you use IPsec (RFC 4552) or the Authentication Trailer of RFC 7166.

## Lab

With containerlab, build two FRR routers (`r1`, `r2`) connected by a bridge and a third `attacker` container on
the same segment. First without authentication, then with `hmac-sha-256`.

1. Check with `vtysh -c "show ip ospf neighbor"` that r1 and r2 are `Full`.
2. From the attacker send the Hello with scapy: does a third neighbour appear?
3. Enable the key-chain on r1 and r2 and repeat. What do you see in r1's logs? What does the failure look like
   on the packet?
4. Why does `passive-interface default` make the attack useless even if authentication were off on the user
   ports?

{{< rawhtml >}}
<details><summary>Solution</summary>

<p><strong>2.</strong> Without authentication r1 sees the attacker as a neighbour and takes it all the way to
<code>Full</code> (<code>show ip ospf neighbor</code>): it receives the entire database.</p>

<p><strong>3.</strong> With the key-chain the attacker's packet has <code>Authentication Type: none</code> or an
invalid digest: r1 drops it and the logs show an error such as "authentication type mismatch" or "MD5/HMAC
digest failure". The adjacency doesn't form and no LSA is accepted.</p>

<p><strong>4.</strong> On a passive interface the router neither sends nor processes Hellos: the packet is ignored
before it reaches the neighbour state machine. Authentication is the defence on the link between routers,
passive-interface removes the protocol altogether where it isn't needed. They are complementary.</p>

</details>
{{< /rawhtml >}}

## Conclusion

OSPF isn't insecure by nature, but it is by default: no authentication and total trust in the segment. The
recipe is short: HMAC-SHA on every link between routers, `passive-interface default`, filters on protocol 89
and a protected L2. With that, the internal network stops trusting anyone who can speak IP.

**Next in the series:** the other IGPs and their weak points (IS-IS and EIGRP) · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
