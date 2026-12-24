---
title: "Building a security homelab"
description: "The permanent environment to redo the entire series: containerlab for network attacks, an OPNsense VM as the firewall, Suricata, and centralized logs. Architecture, costs, and first startup."
slug: "building-a-security-homelab"
date: 2026-10-06T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Linux
    - Hardening
    - Network Observability
keywords:
    - homelab sicurezza
    - containerlab
    - OPNsense
    - laboratorio network security
image: "cover-en.jpg"
toc: true
links:
  - title: "containerlab"
    description: "The tool that defines and launches the network topologies used throughout the series."
    website: https://containerlab.dev/
  - title: "OPNsense"
    description: "Open-source FreeBSD-based firewall/router, used as the lab gateway."
    website: https://docs.opnsense.org/
  - title: "EveBox"
    description: "Interface for exploring Suricata EVE events."
    website: https://evebox.org/
---

## Why it matters

This series has used a lab since the very first chapter. The final step is making it **permanent**: an
environment that lives on a PC, boots up whenever you need it, is described in version-controlled files, and lets you
replay (and invent) attacks and defenses with zero risk to anyone. A homelab is not a luxury: it is the
place where the theory from the nine chapters turns into practice.

The goal is a lab that covers the whole series, on a single PC, with zero software cost.

## Requirements

- A Linux PC with **16 GB of RAM** and a few dozen GB of disk space. It also works with 8 GB for the
  smaller labs.
- Virtualization enabled in the BIOS (for the firewall VM).
- No special networking hardware: everything is virtual.

The guiding principle: **containers where they are enough, VMs where they are really needed**. Containers share the
host's kernel, so dozens of network nodes fit in a few GB; a full VM (the firewall) takes
one or two GB all by itself.

## Architecture

```mermaid
flowchart TD
    subgraph HOST["Host PC (Linux)"]
        subgraph CLAB["containerlab: network topologies"]
            ATT["attacker<br/>(scapy, nmap, ...)"]
            VIC["victim"]
            SRV["server / DMZ"]
            SW["sw0<br/>Open vSwitch"]
            ATT --- SW
            VIC --- SW
            SRV --- SW
        end
        GW["OPNsense VM<br/>firewall + DHCP + router"]
        IDS["Suricata<br/>+ EveBox"]
        LOG["Centralized logs<br/>(syslog / EVE JSON)"]
        SW --- GW
        SW -. port mirror .-> IDS
        IDS --> LOG
        GW --> LOG
    end
    GW -. NAT uplink .-> Internet((Internet))
```

- **containerlab** hosts the network nodes (attacker, victims, server) and the Open vSwitch switch.
- An **OPNsense VM** acts as the gateway: stateful firewall, DHCP, routing between VLANs. It is the one piece
  worth keeping as a full VM, because it is a complete operating system with its own interface.
- **Suricata** receives traffic from a switch mirror port (IDS mode from
  [Chapter 05]({{< relref "post/ids-ips-suricata" >}})).
- **Logs** from both the firewall and the IDS flow into one place: this addresses threat T6 from the
  [threat model]({{< relref "post/threat-modeling-networks" >}}) and teaches you how to correlate events.

## The series topology in one file

Every chapter starts from the same base, extended as needed. The core is the
containerlab file, shown here with VLAN support added for Chapters 02-03:

```yaml {hl_lines=[4,10,11,12,13]}
name: homelab-secnet
topology:
  nodes:
    sw0:      { kind: ovs-bridge }                 # real switch, handles VLANs
    gateway:  { kind: linux, image: alpine:3.20 }  # or the uplink to the OPNsense VM
    victim:   { kind: linux, image: alpine:3.20 }
    server:   { kind: linux, image: nginx:alpine } # the "server in DMZ"
    attacker: { kind: linux, image: local/attacker } # image with preinstalled tools
  links:
    - endpoints: ["gateway:eth1",  "sw0:p-gw"]
    - endpoints: ["victim:eth1",   "sw0:p-victim"]
    - endpoints: ["server:eth1",   "sw0:p-srv"]
    - endpoints: ["attacker:eth1", "sw0:p-att"]
```

The highlighted lines are the parts to customize: the OVS switch (line 4), which must be created beforehand, and the
links (lines 10-13), which map each node to a named switch port, using the same
names you use to assign VLANs and trunks.

```bash
# one-time setup: create the switch
sudo ovs-vsctl add-br sw0 && sudo ip link set sw0 up

# start / tear down the lab
sudo containerlab deploy  -t homelab-secnet.clab.yml
sudo containerlab destroy -t homelab-secnet.clab.yml
```

## The attacker image

To avoid reinstalling tools every time, it helps to have a container image with everything ready. The
`Dockerfile` is part of the lab, so it is versioned and licensed alongside the rest:

```dockerfile
FROM debian:stable-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-scapy nmap tcpdump dsniff iproute2 iputils-ping \
    tshark hping3 && rm -rf /var/lib/apt/lists/*
```

> The lab configuration files (`.clab.yml`, `Dockerfile`, Suricata rules, nftables rulesets)
> carry a different license from the blog posts. They should be published under a code license, such
> as MIT, so anyone can reuse them; the articles remain under the site's license (CC BY-NC-SA).

## What each chapter does in this lab

| Chapter | In the lab |
|---|---|
| 02 ARP/DHCP/MAC | Linux nodes + sw0; scapy, dsniff, macof |
| 03 VLAN | OVS access/trunk ports; double tagging with scapy |
| 04 nftables | ruleset on the gateway node or on the OPNsense VM |
| 05 Suricata | Suricata container on sw0 mirror port |
| 06-07 TLS/DNS | test CA, unbound with DNSSEC+DoT |
| 08 DDoS | hping3 between nodes (demonstration) |
| 09 VPN | WireGuard between two nodes over an "untrusted" network |
| 10 Wireshark | tshark capturing on sw0 ports |

One base tool (containerlab) handles almost everything; the OPNsense VM and, where needed, GNS3 with
Cisco images for DTP are the only additions.

## Lab: first startup

1. Install containerlab and Open vSwitch on the host.
2. Build the attacker image (`docker build -t local/attacker .`).
3. Create `sw0` and `deploy` the topology.
4. Verify basic connectivity: from `attacker`, `ping` the other nodes.
5. Repeat the exercise from [Chapter 02]({{< relref "post/layer2-attacks-arp-spoofing" >}}) to
   confirm the lab is ready.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why keep OPNsense as a VM instead of using a container for the firewall too?</summary>
<p>For two reasons. First, OPNsense is based on FreeBSD: it does not run as a Linux container, so you need a VM.
Second, and more importantly, the educational value lies in using a "real" firewall, with its own
web interface, stateful rules, built-in DHCP, and IDS: the same kind of appliance
you encounter in production. For the nftables exercises in Chapter 04 alone, a Linux container node
would be enough; having a full firewall in the lab, however, lets you connect the series' concepts to a
tool you will actually use. It is a trade-off between RAM and realism, and for a permanent homelab,
realism wins.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A homelab turns a series of articles into a permanent training ground. With containerlab, Open
vSwitch, an OPNsense VM, and Suricata (all open source, on a single PC), you can rebuild every
scenario from the series and invent new ones, in an isolated environment where making mistakes has no
consequences.

This wraps up "Network Security from the Wire Up". From the cable and the switch (Chapters 02-03), up through the
firewall and IDS (04-05), to TLS, DNS, and VPNs (06-09), and finally analysis (10) and the lab (11):
eleven chapters, one common thread. Defense in depth is not a slogan, it is this:
each layer holding when the one below it gives way.

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}}) for the complete map of the series.
