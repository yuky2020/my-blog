---
title: "Threat modeling for networks: STRIDE on a real network"
description: "Before defending a network you need to know what it contains, who can attack it and where the trust boundaries lie. A practical method with STRIDE, applied to a small office."
slug: "threat-modeling-networks"
date: 2026-07-28T09:00:00+02:00
lastmod: 2026-07-28T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Threat Modeling
keywords:
    - threat modeling
    - STRIDE
    - trust boundary
    - analisi del rischio rete
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "Threat Modeling Manifesto"
    description: "Values and principles of threat modeling, written by people who practise it."
    website: https://www.threatmodelingmanifesto.org/
  - title: "OWASP Threat Modeling Cheat Sheet"
    description: "A concise guide to the process, with references to STRIDE and other methods."
    website: https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html
  - title: "OWASP Threat Dragon"
    description: "Open source tool for drawing the diagrams and keeping track of threats."
    website: https://owasp.org/www-project-threat-dragon/
  - title: "MITRE ATT&CK"
    description: "The real techniques to use to make the threats you find concrete."
    website: https://attack.mitre.org/
---

## Why it matters

Almost every network I have seen was secured backwards: first you buy the firewall,
then you decide what it should block. The result is rules written "by feel", open ports
nobody remembers the reason for, and network zones that trust each other for no reason.

Threat modeling flips the order. First you draw the network, then you ask **what can go
wrong**, and only at the end do you choose the defence. It is chapter 01 of the series because all the
following chapters answer threats we will find here.

{{< quote source="Threat Modeling Manifesto" url="https://www.threatmodelingmanifesto.org/" >}}
What are we working on? What can go wrong? What are we going to do about it? Did we do a good enough job?
{{< /quote >}}

Four questions. The rest of the post applies them one by one.

## Question 1: what are we working on?

The example is a small office, the kind of network you find in a professional practice or a
startup:

- 15 workstations and a network printer;
- a NAS with shared documents;
- a Wi-Fi network for guests;
- a public web server in the DMZ;
- remote VPN access for people working from home.

### The diagram

The diagram serves just one purpose: making the **trust boundaries** visible,
that is the points where data passes from a zone with one level of trust to another. Threats
almost always concentrate there.

```mermaid
flowchart LR
    Internet((Internet))
    subgraph DMZ["DMZ · low trust"]
        Web[Web server]
    end
    subgraph LAN["Office LAN · medium trust"]
        PC[Workstations]
        PR[Printer]
        NAS[(NAS)]
    end
    subgraph GUEST["Guest Wi-Fi · no trust"]
        G[Guest devices]
    end
    Remote[VPN users]
    FW{{Firewall}}
    Internet <--> FW
    Remote -. VPN tunnel .-> FW
    FW <--> Web
    FW <--> PC
    PC <--> NAS
    PC --> PR
    FW <--> G
    classDef tb stroke:#e63946,stroke-width:2px,stroke-dasharray:6 4;
    class DMZ,LAN,GUEST tb;
```

Each dashed box is a zone; every arrow crossing the firewall crosses a
trust boundary. In this network there are four: Internet–firewall, firewall–DMZ,
firewall–LAN and firewall–guests. The VPN tunnel adds a fifth.

### The inventory

The diagram must match the real network, not the one you think you have. A scan
of the LAN tells you what is really there:

```bash
# Active hosts on the LAN, without port scanning
sudo nmap -sn 192.168.10.0/24 -oG - | awk '/Up$/{print $2, $3}'

# Services exposed on the NAS: there are often more than you need
sudo nmap -sV --top-ports 200 192.168.10.20
```

Something that was not in the diagram almost always turns up: an IP camera, an old
access point, a printer management interface reachable over HTTP.

## Question 2: what can go wrong?

This is where STRIDE comes in. It is an acronym listing six threat categories, each opposed to a
security property. It is there so you forget nothing: for each element of the diagram you go
through all six.

| Letter | Threat | Property violated | Network example |
|---|---|---|---|
| **S** | Spoofing | Authentication | ARP spoofing, rogue DHCP, IP spoofing |
| **T** | Tampering | Integrity | Modifying traffic in transit, DNS poisoning |
| **R** | Repudiation | Non-repudiation | No logs of VPN connections |
| **I** | Information disclosure | Confidentiality | Cleartext protocols, SNMP with community `public` |
| **D** | Denial of service | Availability | SYN flood, DHCP starvation, broadcast storm |
| **E** | Elevation of privilege | Authorisation | Guest reaching the LAN, VLAN hopping |

### STRIDE applied to the boundaries

Applied to the boundaries of our office, STRIDE produces a list like this (cut down to the most
interesting entries):

| ID | Boundary | STRIDE | Threat |
|---|---|---|---|
| T1 | Guests → LAN | E | A guest reaches the NAS because guest Wi-Fi and LAN are on the same VLAN |
| T2 | Inside the LAN | S, T | A compromised PC does ARP spoofing and gets between the workstations and the gateway |
| T3 | Inside the LAN | I | The NAS exposes SMBv1 and a web interface over HTTP |
| T4 | Internet → DMZ | D | SYN flood against the web server |
| T5 | DMZ → LAN | E | The compromised web server opens connections to the NAS |
| T6 | VPN → LAN | R | VPN accesses are not recorded: after an incident nobody knows who was connected |
| T7 | Internet → users | T | Forged DNS responses towards the workstations |

Each row says **where** (the boundary), **what** (the STRIDE category) and **how** (the concrete
scenario). A vaguely written threat, like "the NAS could be attacked", does not help
you choose a defence.

## Question 3: what do we do?

You cannot fix everything at once. To decide the order you need a risk estimate. The simplest
formula is also the most used:

$$
R = P \times I
$$

where $P$ is the probability that the threat materialises and $I$ is the impact if it happens, both on
a scale from 1 to 5. The result goes from 1 to 25. It is not a precise measure: it only serves to
compare threats with each other using the same yardstick.

| ID | $P$ | $I$ | $R$ | Defence | Chapter |
|---|---|---|---|---|---|
| T1 | 4 | 5 | **20** | Separate VLAN for guests, no route to the LAN | 03 |
| T5 | 3 | 5 | **15** | Firewall: no connections from the DMZ to the LAN | 04 |
| T2 | 3 | 4 | **12** | Dynamic ARP Inspection, DHCP snooping | 02 |
| T3 | 3 | 4 | **12** | Disable SMBv1, HTTPS on the NAS interface | — |
| T7 | 2 | 4 | **8** | Resolver with DNSSEC, DoT to the outside | 07 |
| T4 | 2 | 3 | **6** | Rate limiting, SYN cookies, upstream protection | 08 |
| T6 | 2 | 3 | **6** | Centralised logs of VPN sessions | 09 |

Sorting by $R$, the priority becomes obvious: the first thing to do is not to buy an IDS,
but to **separate the guest network**. It costs little and closes the highest-risk threat.

### The threat register

It pays to keep threats in a versioned file next to the network configuration. A
simple format is enough:

```yaml {hl_lines=[5,6,7]}
- id: T1
  boundary: guest -> lan
  stride: [E]
  threat: Un ospite raggiunge il NAS sulla stessa VLAN
  likelihood: 4
  impact: 5
  risk: 20
  mitigation: VLAN 30 per gli ospiti, ACL deny verso 192.168.10.0/24
  status: open
  owner: rete
```

The highlighted lines are the ones that decide priority. The `status` field lets you see
at a glance what is still open.

## Question 4: did we do a good job?

A threat model is never finished. It has to be revisited every time the network changes: a new service in
the DMZ, a new type of device, a supplier asking for remote access. Three practical
checks:

1. **Does the diagram match the network?** Repeat the inventory scan and compare.
2. **Does every threat have a defence and an owner?** Rows without an `owner` don't get closed.
3. **Do the defences work?** Actually try them. For example, from a device on the guest Wi-Fi:

```bash
# Must fail: guests must not reach the NAS
nc -zv -w 3 192.168.10.20 445 && echo "T1 ANCORA APERTA" || echo "T1 chiusa"
```

## Lab

Take your home network (or the lab described in the
[roadmap]({{< relref "post/network-security-roadmap" >}})) and answer the four questions:

1. Draw the diagram with zones and trust boundaries.
2. Apply STRIDE to at least three boundaries.
3. Compute $R$ for each threat and sort them.
4. Pick the first defence to apply and check that it works.

{{< rawhtml >}}
<details>
<summary><strong>Hint:</strong> the threat almost everyone finds at home</summary>
<p>IoT devices (TVs, smart plugs, cameras) are almost always on the same network as the PCs and
the NAS. They are devices that get no updates and talk to external servers: in
STRIDE it is a threat of type <strong>E</strong> (a compromised device reaches everything else),
with high probability. The defence is the same as for the guest network: a separate network, with access
to the Internet only. Many home routers already offer it as a "guest network" or "IoT network".</p>
</details>
{{< /rawhtml >}}

## Conclusion

Threat modeling doesn't require expensive tools: a diagram, a table and four questions.
The value is in the order it imposes: understand the network first, then choose defences based on
risk, not habit.

The threats found here are the outline of the next chapters. We start with T2, because it is the most
underrated: an attacker already inside the LAN who gets in the middle of the traffic.

**Next in the series:** 02 · Layer 2 attacks: ARP spoofing, MAC flooding and DHCP starvation ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
