---
title: "Network Security from the wire up: the roadmap"
description: "Map of the network security series: a layered model to understand where attacks start, where they stop and in what order to study them."
slug: "network-security-roadmap"
date: 2026-07-21T09:00:00+02:00
lastmod: 2026-07-21T09:00:00+02:00
weight: 1
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Threat Modeling
    - Zero Trust
keywords:
    - sicurezza delle reti
    - network security roadmap
    - defense in depth
    - modello OSI sicurezza
image: "cover-en.jpg"
toc: true
links:
  - title: MITRE ATT&CK
    description: "The catalogue of techniques used by real attackers, organised by tactic."
    website: https://attack.mitre.org/
  - title: NIST SP 800-207 — Zero Trust Architecture
    description: "The reference document on the Zero Trust model."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
  - title: CIS Critical Security Controls
    description: "A list of defensive controls in order of priority."
    website: https://www.cisecurity.org/controls
  - title: Wireshark
    description: "The packet analyser we'll use in almost every lab."
    website: https://www.wireshark.org/
---

## Why a series, and why "from the wire up"

On network security you find two kinds of material: very theoretical guides, which list
acronyms without ever showing a packet, and tutorials that explain how to run a tool
without saying why it works. This series tries to sit in between.

The idea is simple: start from the lowest level, the cable and the switch, and climb one layer at a time
up to TLS and DNS. For each level we look at **how the protocol works**, **how it gets
attacked** and **how you defend it**, with real commands and a small lab to rebuild at home.

{{< quote author="Bruce Schneier" source="Crypto-Gram, maggio 2000" url="https://www.schneier.com/crypto-gram/archives/2000/0515.html" >}}
Security is a process, not a product.
{{< /quote >}}

This post is the map: it stays pinned at the top of the blog and will be updated as the
chapters come out.

## The layered model

Every level of the network trusts the one below it. If an attacker controls layer 2, they can
read and modify everything that passes over it, unless a higher layer (for example
TLS) adds its own protection. That's why defence is built **in depth**: every
layer has to hold even when the one below is compromised.

```mermaid
flowchart BT
    L1["L1 · Physical<br/>port access, taps"]
    L2["L2 · Data link<br/>ARP, VLAN, STP, DHCP"]
    L3["L3 · Network<br/>IP spoofing, routing, BGP"]
    L4["L4 · Transport<br/>stateful firewalls, SYN flood"]
    L7["L5-7 · Application<br/>TLS, DNS, HTTP"]
    L1 --> L2 --> L3 --> L4 --> L7
    IDS(["IDS / IPS<br/>watches all layers"]) -.-> L2 & L3 & L4 & L7
    ZT(["Zero Trust<br/>no layer is trusted up front"]) -.-> L7
    classDef attack fill:#fde2e4,stroke:#e63946,color:#111;
    class L1,L2,L3,L4,L7 attack;
```

The arrow goes from bottom to top: that's the direction in which trust propagates, and so
does the damage.

## The map of the series

```mermaid
mindmap
  root((Network<br/>Security))
    Method
      Threat modeling
      Homelab
    Layer 2
      ARP spoofing
      VLAN hopping
    Layer 3-4
      Firewall nftables
      DDoS
    Layer 7
      TLS 1.3
      DNSSEC and DoH
    Detection
      Suricata
      Wireshark
    Tunnel
      IPsec vs WireGuard
```

| # | Chapter | What it covers | Status |
|---|---|---|---|
| 00 | **This roadmap** | Map and method | ✅ |
| 01 | [Threat modeling for networks]({{< relref "post/threat-modeling-networks" >}}) | STRIDE applied to a real network | ✅ |
| 02 | [Layer 2 attacks]({{< relref "post/layer2-attacks-arp-spoofing" >}}) | ARP spoofing, MAC flooding, DHCP starvation | ✅ |
| 03 | [VLAN hopping and switch hardening]({{< relref "post/vlan-hopping-and-switch-hardening" >}}) | Double tagging, DTP, port security | ✅ |
| 04 | [Stateful firewalls with nftables]({{< relref "post/stateful-firewalls-nftables" >}}) | From iptables to nftables, conntrack | ✅ |
| 05 | [IDS/IPS with Suricata]({{< relref "post/ids-ips-suricata" >}}) | Installation and rule writing | ✅ |
| 06 | [TLS 1.3 in depth]({{< relref "post/tls-deep-dive" >}}) | Handshake, PKI, certificate pinning | ✅ |
| 07 | [DNS security]({{< relref "post/dns-security-dnssec-doh" >}}) | Cache poisoning, DNSSEC, DoH/DoT | ✅ |
| 08 | [Anatomy of a DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}}) | Volumetric attacks, amplification, mitigation | ✅ |
| 09 | [IPsec vs WireGuard]({{< relref "post/ipsec-vs-wireguard" >}}) | A practical comparison | ✅ |
| 10 | [Packet analysis]({{< relref "post/packet-analysis-wireshark" >}}) | Finding an attack in a pcap | ✅ |
| 11 | [A security homelab]({{< relref "post/building-a-security-homelab" >}}) | OPNsense, VLAN, Suricata | ✅ |

## What's already on the blog

I've already covered some topics in separate posts, which the series picks up and links:

- [BGP security with RPKI]({{< relref "post/bgp-security-rpki" >}}): how the origin of a route is validated.
- [Zero Trust Architecture]({{< relref "post/zero-trust-architecture" >}}): the "never trust, always verify" model.
- [Network Security Mesh]({{< relref "post/network-security-mesh-architecture" >}}): security beyond the perimeter.
- [SASE]({{< relref "post/sase" >}}): network and security as a cloud service.
- [WireGuard]({{< relref "post/wireguard-vpn" >}}): the groundwork for chapter 09.

## How to read the chapters

Every chapter follows the same outline, so it's easy to find your way:

1. **Why it matters**: the problem in two paragraphs.
2. **How it works**: the protocol, with a diagram.
3. **The attack**: what the attacker does, with real commands.
4. **The defence**: the configuration that blocks it, with the important lines highlighted.
5. **Lab**: an exercise to do in your own lab, with the solution hidden.

Try the attacks **only in a lab of your own** or on networks you have
written authorisation for. Chapter 11 explains how to build one cheaply.

### What you need for the labs

A Linux PC with 16 GB of RAM is enough. For almost all chapters we use
[containerlab](https://containerlab.dev/): it describes a topology in a single YAML file, starts the
nodes as containers (so it uses little RAM) and uses a real [Open vSwitch](https://www.openvswitch.org/)
switch when you need to work with VLANs. Only chapter 11 moves to full virtual machines.

The minimal topology of the first chapters (attacker, victim, gateway and a switch) lives in a
`lab-l2.clab.yml` file:

```yaml
name: lab-l2
topology:
  nodes:
    sw0:       { kind: ovs-bridge }          # real switch (Open vSwitch, pre-created)
    gateway:   { kind: linux, image: alpine:3.20 }
    victim:    { kind: linux, image: alpine:3.20 }
    attacker:  { kind: linux, image: alpine:3.20 }
  links:
    - endpoints: ["gateway:eth1",  "sw0:p-gw"]
    - endpoints: ["victim:eth1",   "sw0:p-victim"]
    - endpoints: ["attacker:eth1", "sw0:p-attacker"]
```

```bash
sudo ovs-vsctl add-br sw0 && sudo ip link set sw0 up   # create the switch once
sudo containerlab deploy -t lab-l2.clab.yml            # start the lab
sudo containerlab destroy -t lab-l2.clab.yml           # tear it down
```

{{< rawhtml >}}
<details>
<summary><strong>Exercise zero:</strong> why is the switch an Open vSwitch node and not an ordinary Linux bridge?</summary>
<p>A Linux bridge passes frames between nodes, but handles 802.1Q VLANs in a limited way: the
double tagging of chapter 03 needs a dataplane that treats tags like a real switch.
Open vSwitch does, and lets you configure access and trunk ports with <code>ovs-vsctl</code>,
just like on a managed switch. For ARP spoofing, DHCP and MAC flooding (chapter 02) the bridge would
be enough, but using OVS from the start avoids changing labs halfway through the series.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A network's security is as strong as its weakest layer. This series goes through all of them
in order, from the lowest level to the highest, showing for each a concrete attack and its
defence.

**Next in the series:** [01 · Threat modeling for networks]({{< relref "post/threat-modeling-networks" >}}). Before defending something you need
to know what you're defending and from whom.
