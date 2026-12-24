---
title: "VXLAN and EVPN: the (missing) security of layer 2 overlays"
description: "VXLAN stretches the layer 2 network over IP with no authentication or encryption: VTEP spoofing, flood-and-learn as attack surface, and why EVPN with BGP restricts what a VTEP can announce."
slug: "vxlan-evpn-overlay-security"
date: 2026-11-13T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Linux
    - Firewall
keywords:
    - VXLAN security
    - VTEP spoofing
    - EVPN
    - flood and learn
    - overlay network
    - VNI
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 7348 — Virtual eXtensible Local Area Network (VXLAN)"
    description: "The definition of the encapsulation, the VNI and flood-and-learn over multicast/unicast."
    website: https://www.rfc-editor.org/rfc/rfc7348
  - title: "RFC 7432 — BGP MPLS-Based Ethernet VPN (EVPN)"
    description: "The control plane that distributes MAC/IP via BGP instead of learning them from flooding."
    website: https://www.rfc-editor.org/rfc/rfc7432
  - title: "RFC 8365 — A Network Virtualization Overlay Solution Using EVPN"
    description: "How EVPN applies in practice to VXLAN overlays for data centre networking."
    website: https://www.rfc-editor.org/rfc/rfc8365
---

## Why it matters

VXLAN ([RFC 7348](https://www.rfc-editor.org/rfc/rfc7348)) was born to solve a scale problem: classic VLANs
have a 12-bit identifier, 4094 usable segments, too few for a multi-tenant data centre.
VXLAN encapsulates a whole Ethernet frame in UDP/4789 and carries it over any IP network, using a
24-bit **VNI** (VXLAN Network Identifier): more than 16 million logical segments independent of the
physical topology.

The problem is that VXLAN is **an encapsulation format**, not a security protocol: it provides no
authentication between VTEPs (*VXLAN Tunnel Endpoints*, the nodes that encapsulate/decapsulate), encrypts
nothing, and in its simplest form replicates on the overlay the same "trust anyone who speaks the
protocol" behaviour already seen in [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) and
[STP]({{< relref "post/stp-attacks-bpdu-guard" >}}), except that here the layer 2 segment can span the
whole data centre, not just a single switch.

## How it works

A VTEP encapsulates every Ethernet frame as: outer Ethernet header → outer IP → UDP (destination port
4789) → VXLAN header (8 bytes, holding the VNI) → original Ethernet frame. The underlay MTU has to
absorb the overhead, typically 50 extra bytes.

```mermaid
flowchart LR
    subgraph Overlay VNI 5001
        H1["Host A<br/>10.1.1.10"]
        H2["Host B<br/>10.1.1.20"]
    end
    H1 -->|"Ethernet frame"| V1["VTEP 1<br/>192.0.2.1"]
    V1 -->|"UDP/4789 + VNI 5001"| V2["VTEP 2<br/>192.0.2.2"]
    V2 -->|"decapsulates"| H2
    V1 -. "BUM: flood to all VTEPs in the VNI" .-> V3["VTEP 3 (not involved)"]
```

In the original **flood-and-learn** model, a broadcast/unknown-unicast/multicast (BUM) frame is
replicated to *all* the VTEPs sharing the VNI (via IP multicast or unicast head-end replication), and
each VTEP learns which remote MAC sits behind which tunnel source IP simply by watching the traffic it
receives, just as a bridge learns MACs from any frame, without verifying its origin. If $k$ is the number
of VTEPs in the VNI, the cost of a single BUM frame grows as $O(k)$ for the source VTEP; on a heavily
populated VNI this is already an amplification vector by itself.

## The attack

None of the information in the VXLAN header is authenticated: VNI, VTEP source IP and inner MAC are all
fields that a host with access to the underlay can write at will. With `scapy` it's trivial to build a
packet that pretends to come from a legitimate VTEP:

```python
from scapy.all import IP, UDP, Ether, VXLAN, sendp

# forged "inner" Ethernet frame: victim's IP, attacker's MAC
inner = Ether(src="02:00:00:00:00:99", dst="ff:ff:ff:ff:ff:ff") / \
        IP(src="10.1.1.10", dst="10.1.1.255")

pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / \
      IP(src="192.0.2.99", dst="192.0.2.2") / \
      UDP(sport=52345, dport=4789) / \
      VXLAN(vni=5001) / inner

sendp(pkt, iface="eth0", count=50)
```

Three concrete effects, none of which requires compromising a real VTEP:

- **VTEP spoofing / MAC poisoning:** the receiving VTEP learns "MAC `02:00:00:00:00:99` is behind
  `192.0.2.99`" for VNI 5001, because the source of the learning is the traffic itself. Subsequent
  traffic to that MAC gets encapsulated towards the attacker: the same principle as ARP poisoning, but
  across an IP tunnel.
- **Access to an unauthorised VNI:** if the attacker knows (or guesses) a 24-bit VNI in use, and the
  underlay doesn't filter who may send to UDP/4789, they can inject or read traffic of a tenant that
  isn't theirs, without any credential to steal: knowing the number is enough.
- **Flood amplification:** by flooding a VNI with forged BUM frames you exploit the $O(k)$ replication to
  generate traffic towards every participating VTEP with a much smaller sending effort, similar to an
  [NTP/DNS amplification]({{< relref "post/ntp-security-nts" >}}) but inside the data centre.

## The defence

The first defence isn't a VXLAN parameter, but the underlying network: **no host that isn't an authorised
VTEP should be able to reach UDP/4789** on another VTEP. On a Linux node that also acts as a VTEP, with
`nftables`:

```nftables {hl_lines=[4,5]}
table inet vxlan_guard {
    chain input {
        type filter hook input priority 0;
        ip saddr != { 192.0.2.1, 192.0.2.2, 192.0.2.3 } udp dport 4789 drop
        udp dport 4789 limit rate 20000/second burst 2000 packets accept
        udp dport 4789 drop
    }
}
```

The first highlighted line restricts UDP/4789 to the IP addresses of the known VTEPs only: a static
allowlist, no different in principle from [BCP 38 / uRPF]({{< relref "post/anti-spoofing-bcp38-urpf" >}})
applied to a specific protocol. The second adds a rate limit to contain a BUM flood even from a
legitimate but compromised VTEP.

The allowlist relies on the source IP, though, which can be spoofed in UDP: it only works if the underlying
network enforces anti-spoofing, or if traffic between VTEPs travels inside IPsec or WireGuard.

The structural change, however, is replacing **flood-and-learn** with a control plane: **EVPN**
([RFC 7432](https://www.rfc-editor.org/rfc/rfc7432), applied to VXLAN in
[RFC 8365](https://www.rfc-editor.org/rfc/rfc8365)) distributes the MAC/IP↔VTEP bindings via **BGP**,
as EVPN type 2 routes. A VTEP no longer learns "who is behind which IP" by passively watching traffic:
it receives it as a BGP announcement, subject to the same protections already seen for BGP itself:
authenticated sessions (e.g. TCP-AO, see [TCP RST injection]({{< relref "post/tcp-reset-injection-rfc5961" >}})),
filters on announceable prefixes, and an operator who knows exactly which routes to accept from which peer.
The remaining BUM traffic (mainly ARP broadcast) drops drastically because EVPN can answer locally the
ARP/ND requests whose answer it already knows (*ARP suppression*), instead of flooding the whole VNI.
EVPN brings order to the control plane, but it does **not** authenticate individual VXLAN packets: on
Linux you also need to disable learning from traffic, with the `nolearning` option on the interface.

Where the underlay itself crosses an untrusted segment (a WAN link between data centres), VXLAN must also
be encrypted at the transport level (IPsec on the underlay or, on direct layer 2 links, [MACsec]({{< relref
"post/macsec-layer2-encryption" >}})), because VXLAN encapsulation on its own offers no confidentiality at
all.

## Lab

With containerlab and two Linux VTEP nodes (`ip link add vxlan0 type vxlan id 5001 dstport 4789 ...`) connected
through a third "underlay" node with no filtering at all:

1. Configure `vxlan0` on the two VTEPs in flood-and-learn (multicast group or static `remote`), attach a
   test host to each bridge and check with `bridge fdb show dev vxlan0` that the remote MACs are learned
   from traffic.
2. From the underlay node, not a VTEP, send a forged VXLAN frame as in the `scapy` example above, with an
   inner MAC and IP different from the real ones. Watch what happens to the receiving VTEP's FDB.
3. Apply the `nftables` rule with the allowlist on the VTEP addresses and repeat step 2: what changes?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>After a first exchange of traffic, <code>bridge fdb show dev vxlan0</code> shows the remote MACs
associated with the IP of the VTEP the containing frame came from: learning is passive, with no
verification of the source.</li>
<li>The receiving VTEP learns the forged entry exactly like a legitimate one: the FDB now associates the
fabricated MAC with the packet's <em>outer</em> source IP, here <code>192.0.2.99</code>, and subsequent
traffic to that MAC is encapsulated towards that address, that is, towards the attacker.</li>
<li>With the allowlist active, the frame coming from the underlay node (which isn't in the list of
allowed VTEP addresses) is dropped before reaching VXLAN: the FDB isn't altered. But if it spoofs the IP
of an allowed VTEP as its source, it gets through. The defence
acts at the underlay level, not inside VXLAN.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

VXLAN solves a network scale problem, not a security problem: it encapsulates, it doesn't authenticate.
Treating it as an "overlay, therefore isolated" protocol is a mistake: isolation between VNIs only holds if
the underlay prevents anyone who isn't an authorised VTEP from writing to UDP/4789, and flood-and-learn
should be replaced with a verifiable control plane like EVPN wherever scale or trust between nodes
requires it.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
