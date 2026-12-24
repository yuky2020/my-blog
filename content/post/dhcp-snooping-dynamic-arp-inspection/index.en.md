---
title: "DHCP snooping and Dynamic ARP Inspection: trusting only the right ports"
description: "A rogue DHCP server and ARP spoofing exploit the same weakness: the switch believes everyone. DHCP snooping builds a table of trusted bindings, and Dynamic ARP Inspection uses it to drop spoofed ARP packets at the port."
slug: "dhcp-snooping-dynamic-arp-inspection"
date: 2026-08-22T09:00:00+02:00
lastmod: 2026-08-22T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
keywords:
    - DHCP snooping
    - Dynamic ARP Inspection
    - DAI
    - rogue DHCP
    - sicurezza layer 2
image: "cover-en.jpg"
toc: true
links:
  - title: "Cisco - Configuring DHCP Snooping"
    description: "Reference guide to configuring DHCP snooping on Catalyst switches."
    website: https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst9300/software/release/17-x/configuration_guide/sec/b_17x_sec_9300_cg/configuring_dhcp_snooping.html
  - title: "RFC 826 - Address Resolution Protocol"
    description: "The original ARP standard, which includes no authentication."
    website: https://www.rfc-editor.org/rfc/rfc826
---

## Why it matters

In the [chapter on L2 attacks]({{< relref "post/layer2-attacks-arp-spoofing" >}}) we saw that ARP
authenticates nothing: anyone on the LAN can claim "I am the gateway's IP" and hijack traffic. DHCP
has the same flaw: a client believes the first server that answers, and a **rogue DHCP server** can
hand out a malicious gateway or DNS server to the entire network. Two attacks, one shared root cause:
the switch trusts every port. DHCP snooping and Dynamic ARP Inspection (DAI) close both using the same
idea: telling trusted ports apart from untrusted ones.

## The rogue DHCP server

On a normal LAN, the client broadcasts a `DHCPDISCOVER` and accepts the first offer it gets. If an
attacker plugs in their own DHCP server, it can answer faster than the legitimate one and push its own
settings:

```mermaid
flowchart TD
    C[Client] -->|DHCPDISCOVER broadcast| SW[Switch]
    SW --> L[Legitimate DHCP server]
    SW --> R["Rogue DHCP server<br/>(attacker)"]
    R -->|faster offer:<br/>gateway = attacker| C
    C -.all traffic goes through the attacker.-> R
    style R fill:#fde2e4,stroke:#e63946
```

The client ends up with the attacker as its default gateway: a full man-in-the-middle, without
touching a single ARP table.

## DHCP snooping: trusted and untrusted ports

DHCP snooping splits switch ports into two classes:

- **Trusted**: ports where you *expect* a DHCP server (the link to the legitimate server or the
  uplink). DHCP replies (`OFFER`, `ACK`) are accepted only from here.
- **Untrusted**: all ports facing clients. From these, any DHCP reply is **dropped**: a client does
  not hand out addresses.

```text {hl_lines=[2,5]}
! enable DHCP snooping on VLAN 10
ip dhcp snooping
ip dhcp snooping vlan 10
interface Gi0/1
  ip dhcp snooping trust          ! uplink to the legitimate DHCP server
! all other ports remain untrusted by default
```

The `ip dhcp snooping trust` line on the uplink is the linchpin: everywhere else, a DHCP reply is
suspect by definition and gets blocked. The rogue server, plugged into a client (untrusted) port, can
no longer answer.

## The binding table: the valuable byproduct

While inspecting DHCP traffic, the switch records every legitimate lease in a **binding table**:
*which MAC, on which port, received which IP, in which VLAN*.

| MAC | IP | VLAN | Port | Lease |
|---|---|---|---|---|
| aa:bb:cc:00:11:22 | 10.0.10.5 | 10 | Gi0/5 | 86400 |
| aa:bb:cc:00:33:44 | 10.0.10.6 | 10 | Gi0/6 | 86400 |

This table is the **source of truth** for who is who on the network. It is what makes the next step
possible.

## Dynamic ARP Inspection: using the binding against ARP spoofing

DAI intercepts every ARP packet on an untrusted port and checks it against the binding table. If
someone on port Gi0/6 (where the table says 10.0.10.6 lives) sends an ARP claiming "I am 10.0.10.1"
(the gateway), the binding does not match: the packet is dropped.

```text {hl_lines=[2]}
! DAI uses the DHCP snooping binding table on VLAN 10
ip arp inspection vlan 10
interface Gi0/1
  ip arp inspection trust         ! trusted uplink, not inspected
```

```mermaid
flowchart LR
    A["Incoming ARP<br/>untrusted port"] --> C{IP+MAC+port<br/>in binding table?}
    C -->|yes| P[Forward]
    C -->|no| D[Drop + log]
    style D fill:#fde2e4,stroke:#e63946
```

This is why the two features go together: DAI has no source of truth of its own, it **uses** the
binding table that DHCP snooping built. Without snooping, DAI does not know what is legitimate.

## Static addresses: IP Source Guard and manual entries

Not every host uses DHCP: servers and printers often have static IPs that are missing from the binding
table. For them you need **static entries** in the table, or DAI will block them. The same binding
table also enables **IP Source Guard**, which filters packets whose source IP does not match the port,
stopping IP spoofing in addition to ARP spoofing.

## Lab

With three containerlab (or GNS3) nodes connected to a switch that supports these features (or Open
vSwitch with equivalent rules):

1. Start a legitimate DHCP server on one port and a second "rogue" server on another.
2. Without snooping: watch the client accept the rogue offer.
3. Enable DHCP snooping with only the legitimate server's port set to trust: the rogue server is
   silenced.
4. Enable DAI and launch an ARP spoofing attack from a client (as in chapter 02): the packets should
   be dropped and logged.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I already have port security and 802.1X, aren't DHCP snooping and DAI redundant?</summary>
<p>No, they work at different layers. <a href="/p/layer2-attacks-arp-spoofing/">Port security</a> limits
<em>how many</em> MACs can use a port; <a href="/p/nac-8021x/">802.1X</a> decides <em>who</em> is allowed
to connect to the port. Once a device is legitimately connected and authenticated, though, nothing stops
it from <em>lying</em> at layer 3: handing out DHCP leases or forging ARP. DHCP snooping and DAI check
the <em>contents</em> of that traffic, not port access. An authenticated employee with an infected laptop
gets past 802.1X and port security, but their forged ARP packets hit DAI and drop. They are complementary
layers: access, identity, and traffic integrity.</p>
</details>
{{< /rawhtml >}}

## Conclusion

DHCP snooping and DAI tackle two attacks that share the same root cause: the switch's blind trust.
Snooping marks which ports are allowed to offer DHCP and, in doing so, builds a reliable binding
table; DAI reuses that table to reject any ARP that does not match. The result is that both techniques
from chapter 02 (rogue DHCP and ARP spoofing) are stopped at the port, before they can turn into a
man-in-the-middle.
