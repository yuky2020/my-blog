---
title: "VRRP and HSRP under attack: hijacking the default gateway"
description: "First hop redundancy protocols make the gateway redundant, but whoever speaks VRRP or HSRP on the segment can become the gateway. How master election works, why the lack of authentication allows hijacking and how to defend with GTSM, filters and nftables."
slug: "vrrp-hsrp-first-hop-attacks"
date: 2026-10-30T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Linux
keywords:
    - VRRP
    - HSRP
    - first hop redundancy
    - default gateway
    - keepalived
    - man-in-the-middle
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 9568 — Virtual Router Redundancy Protocol (VRRP) Version 3"
    description: "The VRRP specification for IPv4 and IPv6, with master election, timers and packet validation rules."
    website: https://www.rfc-editor.org/rfc/rfc9568
  - title: "RFC 2281 — Cisco Hot Standby Router Protocol (HSRP)"
    description: "Informational description of HSRP, Cisco's proprietary equivalent of VRRP."
    website: https://www.rfc-editor.org/rfc/rfc2281
  - title: "RFC 5082 — The Generalized TTL Security Mechanism (GTSM)"
    description: "The principle of accepting only packets with TTL 255 to guarantee the sender is on the local link."
    website: https://www.rfc-editor.org/rfc/rfc5082
  - title: "keepalived — keepalived.conf(5)"
    description: "Official manual for configuring keepalived, the most widely used VRRP implementation on Linux."
    website: https://keepalived.readthedocs.io/en/latest/
---

## Why it matters

A host has a single default gateway. If that router fails, the whole VLAN loses its way out. **First hop
redundancy** protocols solve the problem by having two or more routers share a virtual IP address: VRRP
(RFC 9568, which replaces 5798) is the open standard, HSRP (RFC 2281) is the Cisco equivalent. Hosts point
at the virtual IP and don't notice which router is actually serving it.

The flip side is that the active router is elected from multicast messages exchanged on the segment, and
VRRPv3 provides no packet authentication at all (the authentication in VRRPv2 was removed because it was
considered useless against an attacker already on the link). So anyone on the VLAN can announce itself as
a router with a higher priority and become the gateway for every host. It's a *man-in-the-middle* attack
at the most convenient layer possible, from the same family as
[ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) and
[Spanning Tree]({{< relref "post/stp-attacks-bpdu-guard" >}}).

## How it works

Each group has a **VRID** (1-255) and a **priority** (1-254; 255 is reserved for whoever actually owns
the virtual IP). The master sends advertisements to `224.0.0.18` (IP protocol 112, TTL 255) every
$T_{adv}$ seconds. The backups listen, and if they hear nothing for

$$T_{down} = 3 \cdot T_{adv} + T_{skew}, \qquad T_{skew} = \frac{(256 - \text{priority}) \cdot T_{adv}}{256}$$

they declare themselves master. With $T_{adv} = 1\,\text{s}$ failover takes about 3-4 seconds. If
*preemption* is on (the default), a higher-priority router appearing on the segment immediately takes
back the master role: this very rule, meant for failback after maintenance, is the lever an attacker
exploits.

```mermaid
sequenceDiagram
    participant H as Host
    participant M as Master (prio 100)
    participant B as Backup (prio 90)
    participant X as Intruder (prio 254)
    M->>B: Advertisement (VRID 10, prio 100)
    H->>M: traffic to VIP 10.0.10.1
    X->>M: Advertisement (VRID 10, prio 254)
    Note over M: preemption: gives up the role
    X->>H: gratuitous ARP VIP → virtual MAC
    H->>X: traffic to VIP
    X->>M: forwards (sniffing in transit)
```

## How the hijack works

The protocol hides nothing: VRID and virtual address travel in the clear in every advertisement, so a
simple `tcpdump -i eth0 proto 112` on the segment reveals everything needed to build a competing
packet. The only field that matters for winning the election is **priority**: an advertisement with the
same VRID and priority 254 (the highest usable value for a router that doesn't actually own the IP)
convinces the other group members to drop back to backup state, thanks to the preemption seen above.

From there on the outcome depends on what the new master does:

- **Interception:** it assigns itself the virtual IP and the group's conventional MAC
  (`00:00:5e:00:01:<VRID>` for VRRP IPv4), announces the binding with a gratuitous ARP and enables IP
  forwarding towards the legitimate router. Hosts notice no interruption, but every packet goes through
  it first.
- **Pure denial of service:** just announce yourself as master and forward nothing. The whole VLAN loses
  its gateway until the fraudulent advertisements stop.

On HSRP the attack is conceptually identical (UDP 1985 to `224.0.0.2`); in version 1 the only extra
protection is a password sent in clear text in the packet, readable with Wireshark for the same capture
effort.

## The defence

The first rule is the same as for the [control plane]({{< relref "post/control-plane-policing" >}}):
VRRP should only arrive from whoever you expect on that link. Legitimate packets always have TTL 255
(RFC 5082's GTSM applied implicitly), so a packet with a lower TTL has crossed at least one router and
is already a warning sign, although it doesn't stop an intruder already on the VLAN. For that you need
to restrict *who* can generate traffic for protocol 112/UDP 1985 with nftables, accepting it only from
the interfaces facing the group's routers:

```nft {hl_lines=[4,5]}
table bridge vrrp_guard {
    chain forward {
        type filter hook forward priority 0;
        ip protocol 112 iifname != { "eth-r1", "eth-r2" } drop
        ip daddr 224.0.0.18 iifname != { "eth-r1", "eth-r2" } drop
    }
}
```

The table is of type `bridge` because this traffic stays within the same VLAN: an `inet` table would not see it.
The two highlighted lines drop any VRRP packet (protocol 112), or any packet addressed to the multicast
group `224.0.0.18`, that doesn't come from the only ports where you expect a router of the group: an
access port facing an ordinary host should never send or receive this traffic, just as an access port
should never speak STP ([BPDU Guard]({{< relref "post/stp-attacks-bpdu-guard" >}})).
With `keepalived`, the most common VRRP implementation on Linux, it's also worth doing this:

```conf {hl_lines=[3,4]}
vrrp_instance VI_10 {
    state MASTER
    unicast_src_ip 10.0.10.3
    unicast_peer { 10.0.10.2 }   # no multicast: only known peers talk to each other
    interface eth0
    virtual_router_id 10
    priority 100
    virtual_ipaddress { 10.0.10.1/24 }
}
```

Setting `unicast_peer` (a `keepalived` feature, not part of the standard) removes multicast from the segment: advertisements become
unicast packets between the real IPs of the group's routers, already filterable by source with a simple
ACL, and an ordinary host on the VLAN doesn't even see them go by.

## Lab

With three Linux nodes on the same network (containerlab or network namespaces are fine), two with
`keepalived` configured as an active/passive VRRP group and a third as the "intruder":

1. Bring up the VRRP group between the first two nodes and check with `ip addr show eth0` which of the two
   has the virtual IP. Kill the `keepalived` process on the master and check the failover time against the
   $T_{down}$ computed above.
2. Apply the nftables rule shown in the defence on the third node's port and verify with
   `tcpdump -i eth0 proto 112`, **on the routers**, that its packets to `224.0.0.18` no longer arrive. (On
   the third node you still see them: the filter is on the switch.)
3. Switch `keepalived` to `unicast_peer` on both routers of the group: what happens now if the third node
   sends multicast traffic to `224.0.0.18`, and why is it no longer the same attack as before?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>The virtual IP shows up on the interface of the node with the higher priority (the master). After
stopping <code>keepalived</code> on the master, the backup detects it and takes over the IP within about
<code>T_down</code> seconds, consistent with the formula: with <code>advert_int 1</code> and a backup
priority of 90, the observed failover is close to 3.6 seconds.</li>
<li>With the rule applied, the protocol 112 packets generated by the third node towards
<code>224.0.0.18</code> are dropped by the <code>forward</code> filter before reaching the other
interfaces: <code>tcpdump</code> on the router ports no longer shows VRRP traffic coming from that
port.</li>
<li>In <code>unicast_peer</code> mode the group's routers no longer listen to the multicast group
<code>224.0.0.18</code>: they exchange advertisements only with the explicitly configured peer IPs.
The third node's multicast traffic no longer has any recipient processing it, because no router is
listening on that address: the multicast attack loses its channel. A unicast advertisement with the
peer's source address spoofed is still possible: that's why the port filter is needed anyway.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

VRRP and HSRP solve a real availability problem by implicitly trusting anyone who can generate the right
packet on the segment, just as STP trusts anyone who can speak BPDU. The defence isn't to disable
redundancy, but to restrict who can take part in the election: GTSM and per-interface filters as the
first layer, `unicast_peer` to remove the multicast channel altogether where possible, and an alert on
every unexpected master change, sent to the
[SIEM]({{< relref "post/siem-log-correlation" >}}).

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
