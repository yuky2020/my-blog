---
title: "VLAN hopping and switch hardening"
description: "VLANs separate networks, but two configuration mistakes (DTP left on and a shared native VLAN) let you jump from one to another. Double tagging, switch spoofing and how to shut them down."
slug: "vlan-hopping-and-switch-hardening"
date: 2026-08-11T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
keywords:
    - VLAN hopping
    - double tagging
    - DTP
    - switch spoofing
    - port security
image: "cover-en.jpg"
toc: true
links:
  - title: "IEEE 802.1Q"
    description: "The VLAN tagging standard that double tagging relies on."
    website: https://www.ieee802.org/1/pages/802.1Q.html
  - title: "Open vSwitch — VLAN and trunk"
    description: "How to configure access and trunk ports in the lab."
    website: https://docs.openvswitch.org/en/latest/faq/vlan/
---

## Why it matters

VLAN segmentation is the answer to threat T1 of the
[threat model]({{< relref "post/threat-modeling-networks" >}}): the guest network and the office LAN
on the same physical infrastructure, but on different VLANs, with no routes between them. It works
until an attacker manages to **get out of their own VLAN**. VLAN hopping does exactly that, and in
the two classic cases it doesn't exploit a bug: it exploits settings left at their defaults.

## Refresher: tag, access and trunk

A frame travelling in a VLAN carries an 802.1Q tag: 12 bits that say which VLAN it belongs to.
Switch ports come in two kinds:

- **access**: belongs to a single VLAN; frames enter and leave untagged.
- **trunk**: carries several VLANs between switches; frames travel tagged, except those of the
  **native VLAN**, which for historical compatibility go **untagged**.

This last exception, the untagged native VLAN, is the way in for both attacks.

## Attack 1: switch spoofing (DTP)

On Cisco switches the **Dynamic Trunking Protocol (DTP)** automatically negotiates whether a port
becomes a trunk. By default many ports are in `dynamic auto` or `dynamic desirable`: if the other
side asks for a trunk, the switch grants it.

The attacker pretends to be a switch and asks for a trunk. If the port accepts, from then on the
attacker receives the traffic of **all** the VLANs crossing the trunk.

```bash
# yersinia does the DTP negotiation posing as a switch
yersinia dtp -attack 1 -interface eth1
```

> A note on the lab: DTP is a Cisco proprietary protocol. Open vSwitch doesn't speak it, so this
> attack can only be reproduced in GNS3 with a Cisco IOSvL2 image (or IOU). Cisco images can't be
> redistributed: for the rest of the series we stay on containerlab.

## Attack 2: double tagging

This one works even without DTP, on any 802.1Q switch, and it's the reason the native VLAN should
never be used for real hosts. The attacker, on an access port in the native VLAN (VLAN 1), builds a
frame with **two** tags: an outer one (VLAN 1, the native one) and an inner one (the target VLAN,
e.g. VLAN 20).

```mermaid
flowchart LR
    A["attacker<br/>native VLAN 1"] -->|frame with 2 tags:<br/>outer=1, inner=20| S1[Switch 1]
    S1 -->|strips native tag 1,<br/>inner=20 remains| S2[Switch 2 / trunk]
    S2 -->|delivers into VLAN 20| V["victim<br/>VLAN 20"]
    style A fill:#fde2e4,stroke:#e63946
```

The first switch strips the outer tag (it's the native VLAN, so it gets removed) and forwards the
frame on the trunk. At that point only the inner tag is left, VLAN 20: the second switch delivers it
into the target VLAN. The frame has hopped VLANs. It's **one-way** (the reply doesn't come back the
same way), but it's enough to inject packets, for example a rogue DHCP into another VLAN.

In the lab with Open vSwitch you reproduce it by configuring the ports and sending a double-tagged frame:

```bash
# attacker port: access on native VLAN 1; victim port: trunk with VLAN 20
# note: Open vSwitch drops tagged frames coming in on an access port
ovs-vsctl set port p-attacker tag=1
ovs-vsctl set port p-victim   trunks=1,20
```

```python
from scapy.all import Ether, Dot1Q, IP, ICMP, sendp
# double tag: outer VLAN 1 (native), inner VLAN 20 (target)
frame = (Ether()/Dot1Q(vlan=1)/Dot1Q(vlan=20)/IP(dst="10.0.20.10")/ICMP())
sendp(frame, iface="eth1")
```

## The defence: switch hardening

Four rules close both attacks. The first stops switch spoofing, the second and third stop double
tagging, and the fourth takes the free ports away from the attacker.

```text {hl_lines=[3,5]}
! 1. explicitly turn DTP off on all access ports
switchport mode access
switchport nonegotiate
! 2. the trunk native VLAN must be a "dead" VLAN, not used by any host
switchport trunk native vlan 999
! 3. allow on the trunk only the VLANs you really need
switchport trunk allowed vlan 10,20,30
! 4. shut down unused ports and assign them to a non-existent VLAN
```

The two highlighted lines are the decisive ones:

- `switchport nonegotiate` turns DTP off: the port no longer negotiates anything, and switch spoofing fails.
- `switchport trunk native vlan 999` moves the native VLAN to a VLAN with no hosts in it.
  Double tagging needs the attacker to be **on** the native VLAN: if the native VLAN is a dead one,
  no attacker is there, and the attack never starts.

The general rule: **the native VLAN must never coincide with a data VLAN**, and DTP should always
be turned off by hand.

## Lab

1. With Open vSwitch, configure `p-attacker` as access VLAN 1 and `p-victim` as a trunk with VLAN 20.
2. From `victim`, capture traffic on VLAN 20 (`tcpdump -i eth1.20`).
3. From `attacker`, send the double-tagged frame with the scapy script.
4. The ICMP does **not** arrive: Open vSwitch drops already-tagged frames coming in on an access port. That's the defence in action. The attack only succeeds on switches that accept that frame and share the native VLAN with the trunk.
5. If you have a physical lab switch, repeat the test there, first with native VLAN 1 and then with native VLAN 999.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why is double tagging one-way?</summary>
<p>The trick only works on the way there, because it relies on the <em>first</em> switch removing the
native VLAN tag. The victim, in replying, sends a normal single-tagged frame in VLAN 20: when it
reaches the switch there's no native tag to strip that would magically send it back into the attacker's
VLAN 1. That's why double tagging is used to <em>inject</em> (a rogue DHCP, a malicious packet), not
to set up a two-way session.</p>
</details>
{{< /rawhtml >}}

## Conclusion

VLAN hopping doesn't break encryption or exploit a protocol flaw: it exploits two defaults. DTP
negotiating on its own and the native VLAN shared with hosts. Turning DTP off and isolating the
native VLAN are two lines of configuration that many people forget.

So far we've worked below layer 3. From the next chapter we move up: a stateful firewall that
decides which IP traffic may cross the trust boundaries drawn in the threat model.

**Next in the series:** [04 · Stateful firewall with nftables]({{< relref "post/stateful-firewalls-nftables" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
