---
title: "Spanning Tree under attack: root takeover, BPDU Guard and Root Guard"
description: "STP prevents layer 2 loops but trusts anyone who speaks BPDU. How the root bridge election works, how an attacker hijacks it to intercept traffic and how to defend with PortFast, BPDU Guard and Root Guard."
slug: "stp-attacks-bpdu-guard"
date: 2026-10-28T09:00:00+02:00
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
    - Spanning Tree
    - STP
    - BPDU Guard
    - Root Guard
    - root bridge
    - layer 2
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "Linux kernel — Ethernet Bridging"
    description: "Documentation of the Linux bridge, including STP support and port parameters."
    website: https://docs.kernel.org/networking/bridge.html
  - title: "bridge(8) — iproute2 manual"
    description: "Configuration options for the bridge and its ports, including guard, root_block and bpdu_guard."
    website: https://man7.org/linux/man-pages/man8/bridge.8.html
  - title: "Cisco — Understanding Rapid Spanning Tree Protocol (802.1w)"
    description: "Port roles and states in RSTP and how the election process behaves."
    website: https://www.cisco.com/c/en/us/support/docs/lan-switching/spanning-tree-protocol/24062-146.html
---

## Why it matters

A switched network with redundant links has a basic problem: a broadcast frame in a ring never
dies. The Spanning Tree Protocol (IEEE 802.1D, then RSTP 802.1w) solves it by building a logical tree
without cycles: some links stay active, others get blocked. The price is that switches exchange
control messages, **BPDUs** (Bridge Protocol Data Units), with no authentication at all: whoever sends a
BPDU "better" than the ones already going around is taken at their word.

For anyone plugged into an ordinary access port (a cable in a meeting room, an unattended socket)
this means being able to redraw the topology and become the centre of the tree, with all the
inter-switch traffic going through. It is an attack of the same family as
[ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) and
[VLAN hopping]({{< relref "post/vlan-hopping-and-switch-hardening" >}}), but with a potentially wider
impact, because it acts on the topology and not just on a single host's traffic.

## How it works

Switches elect a **root bridge**: the lowest *Bridge ID* wins, that is the pair
(priority, MAC). The default priority is 32768. Every other switch then picks its **root port**, meaning
the lowest-cost path to the root, where the cumulative cost along a path is

$$C_{\text{path}} = \sum_{i \in \text{link}} c(i)$$

with $c(i)$ tied to the port speed (in RSTP: 2,000,000 for 10 Mb/s, down to 2,000 for 10 Gb/s). The
ports that would create a cycle are put in *blocking* state (STP) or *discarding* (RSTP).

```mermaid
flowchart TB
    R["Root bridge<br/>priority 4096"]
    A["SW-A<br/>priority 32768"]
    B["SW-B<br/>priority 32768"]
    H["Legitimate host"]
    R -->|"designated → root port"| A
    R -->|"designated → root port"| B
    A -. "blocking: redundant link" .- B
    A --- H
```

If a BPDU with a Bridge ID lower than the current root's shows up on the network, the topology is
recalculated: the new sender becomes root. During recalculation the ports go from *listening* to
*learning* to *forwarding* (30-50 s in classic STP, much less in RSTP) and traffic on that segment stops
while the MAC table is rebuilt.

## The attack

The attack mechanism is conceptually simple: a device plugged into an access port, which
should be a "leaf" of the tree, starts taking an active part in STP instead, announcing itself with a
priority lower than the legitimate root's (the lowest possible value is 0). Any switch or host
able to generate BPDUs (including a plain Linux bridge configured with `stp_state 1` and priority 0) can
do it, because the standard has neither authentication nor any check on who is entitled to stand for
root.

A successful root takeover has three practical consequences:

- **Interception:** by becoming the centre of the tree, the traffic between the access switches involved
  goes through the attacker's device, which can watch or alter it.
- **Denial of service:** BPDUs announcing constant topology changes (*topology change notification*)
  force switches to invalidate and rebuild their MAC tables, with a flooding effect similar to
  a [MAC flooding]({{< relref "post/layer2-attacks-arp-spoofing" >}}) stretched out over time.
- **Instability:** even a failed attempt, with a Bridge ID that doesn't win the election, can still
  make costs and designated ports be re-evaluated, causing micro-outages that hosts notice.

The only prerequisite is physical access (or bridged Wi-Fi) to a port that doesn't stop you from
taking part in STP: no authentication bypass, no software vulnerability, just the absence of
a check the protocol itself doesn't provide.

## The defence

The principle: **access ports must never take part in the STP election**, and the ports that the
distribution network already knows should be "leaves" must never be able to beat the current election. On a
Linux bridge the equivalent parameters are set per port with `ip link` / `bridge`:

```bash {hl_lines=[3,4]}
ip link add br0 type bridge stp_state 1
ip link set eth0 master br0
bridge link set dev eth0 guard on      # BPDU guard: drops incoming BPDUs, disables the port
bridge link set dev eth0 root_block on # root guard: ignores BPDUs that would propose a better root
ip link set br0 up
```

The two highlighted lines are the core of the defence:

- **BPDU Guard** (`guard on`) assumes a BPDU must *never* arrive on that port. If one
  does, the port is put into error (err-disabled on Cisco) instead of just being ignored:
  the link drops, but visibly, in a way you can alert on, not silently. Apply it to every port
  towards end hosts, ideally together with *PortFast* (which skips the intermediate convergence states on
  ports you know are leaves).
- **Root Guard** (`root_block on`) is more lenient: the port keeps taking part in STP, but if it receives
  a BPDU that would make it become the root port (that is, one announcing a root better than the current one)
  it discards it and puts the port in *root-inconsistent* state until the "suspicious" BPDUs stop. It is
  the right tool for ports towards other switches you don't fully trust (an internal
  link to another organisational unit, a vendor).

A third, complementary control, useful where traffic can be monitored, is an alarm on every
change of root bridge or on an unusual number of *topology changes*: a root bridge whose MAC changes without
planned maintenance is almost always a symptom to send to the SIEM (see
[SIEM and log correlation]({{< relref "post/siem-log-correlation" >}})).

## Lab

With three Linux nodes bridged on the same network (containerlab or network namespaces are fine):

1. Create `br0` on two "switch" nodes with `stp_state 1` and default priority, connect them with a
   redundant link and use `bridge -d link show` to see which port ends up in *blocking* state.
2. Set `root_block on` on the access port of one of the two "switch" nodes towards the third node
   ("host"). On the host node, create a bridge of your own with priority 0 on the same interface and
   watch what happens on the protected port compared with an identical port without the protection.
3. Repeat step 2 with `guard on` instead of `root_block on`: what difference in state do you see on the
   switch port?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>The redundant link creates a cycle in the tree: one of the two ports closing it goes into
<em>blocking</em> (or <em>discarding</em> in RSTP), while the other stays <em>forwarding</em>. The state is
visible in the <code>state</code> field of <code>bridge -d link show</code>.</li>
<li>On the port with <code>root_block on</code>, the BPDUs that would announce the host node as a better root
are discarded and the port enters <em>root-inconsistent</em> state: it still exists but doesn't accept
that root. Without the protection, the switch recalculates the tree and the host node becomes root bridge.</li>
<li>With <code>guard on</code> the port doesn't just discard the BPDUs: it is disabled altogether
(errdisable) as soon as it receives one, because that port should never see any. It is the right
behaviour for a port the topology expects to be a leaf, not a link between switches.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

STP solves a real problem (layer 2 loops) by implicitly trusting anyone who can speak
the protocol. On a modern network you fix this not by disabling STP, but by restricting where it can
speak: PortFast and BPDU Guard on access ports, Root Guard on ports towards less trusted segments,
and an alarm on every unexpected change of root bridge.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
