---
title: "ICMP and security: filtering without breaking the network"
description: "Blocking all ICMP is a knee-jerk reaction on many firewalls, but it breaks Path MTU Discovery and IPv6. How ICMP works, how it gets abused (reconnaissance, tunnels, redirects), and how to filter it selectively with nftables."
slug: "icmp-security-filtering"
date: 2026-10-20T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Attacks
    - Packet Analysis
    - Linux
keywords:
    - ICMP
    - ICMPv6
    - Path MTU Discovery
    - ICMP tunnel
    - nftables
    - RFC 4890
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 792 — Internet Control Message Protocol"
    description: "The original ICMP specification for IPv4, with all message types."
    website: https://www.rfc-editor.org/rfc/rfc792
  - title: "RFC 4890 — Recommendations for Filtering ICMPv6 Messages in Firewalls"
    description: "Which ICMPv6 messages must pass and which can be blocked, with tables by type and code."
    website: https://www.rfc-editor.org/rfc/rfc4890
  - title: "RFC 1191 — Path MTU Discovery"
    description: "The mechanism that uses ICMP fragmentation needed messages to discover the MTU along the path."
    website: https://www.rfc-editor.org/rfc/rfc1191
  - title: "RFC 8201 — Path MTU Discovery for IP version 6"
    description: "PMTUD in IPv6, where routers do not fragment and Packet Too Big is mandatory."
    website: https://www.rfc-editor.org/rfc/rfc8201
---

## Why it matters

`ping` is the most used network command, and **ICMP** is the protocol that carries it. But ICMP is not
only for checking whether a host replies: it is the channel the network uses to report errors and
abnormal conditions (destination unreachable, expired TTL, packet too large). That is why "paranoid"
firewalls that drop all ICMP cause weird symptoms: connections that hang only on certain packets,
websites that half-load, IPv6 that refuses to work.

At the same time, ICMP is a handy vehicle for an attacker: it helps with reconnaissance (host
discovery), can hide a command-and-control channel, and in some setups can alter routing. The right
answer is neither "block everything" nor "allow everything", but filtering by type.

## How it works

ICMP travels directly inside IP (protocol 1; ICMPv6 is next header 58). Every message has a `type` and
a `code`. The most important ones:

| Type (IPv4) | Meaning | Should it pass? |
|---|---|---|
| 0 / 8 | Echo reply / request (`ping`) | Only if needed, with a rate limit |
| 3 | Destination unreachable (code 4 = *fragmentation needed*) | **Yes**, needed for PMTUD |
| 11 | Time exceeded (`traceroute`) | Usually yes |
| 5 | Redirect | **No** on hosts, changes routing |

The thing that breaks most often is **Path MTU Discovery** (RFC 1191): the sender transmits packets
with the DF (*don't fragment*) bit set; a router that cannot forward them replies with ICMP type 3
code 4 carrying its link MTU. If a firewall drops that message, the sender will never learn that large
packets are not getting through: the classic *PMTUD black hole*.

```mermaid
sequenceDiagram
    participant C as Client (MTU 1500)
    participant R as Router (link MTU 1400)
    participant S as Server
    C->>R: TCP segment 1500 B, DF=1
    R-->>C: ICMP type 3 code 4 (next-hop MTU 1400)
    Note over C: lowers the MSS
    C->>R: segment 1400 B, DF=1
    R->>S: forwarded
    Note over C,R: if a firewall drops the ICMP, the client retransmits forever
```

In IPv6 the problem is more serious: routers **never fragment**, so `Packet Too Big` (type 2) is
essential (RFC 8201), and ICMPv6 is also used for Neighbor Discovery (see
[IPv6 security and RA Guard]({{< relref "post/ipv6-security-ra-guard" >}})). Blocking it means turning
off IPv6.

## The attack

**Reconnaissance.** A `ping sweep` finds live hosts before moving on to
[port scanning]({{< relref "post/port-scanning-nmap-detection" >}}):

```bash
nmap -sn -PE 192.0.2.0/24        # echo request across the whole subnet
hping3 --icmp -c 3 192.0.2.10    # single echo with control over fields
```

**ICMP tunneling.** An echo request carries an arbitrary data field. Tools like `ptunnel` or `icmpsh`
encapsulate a TCP stream (a shell, SSH) inside ping payloads: where ping is the only outbound traffic
allowed, the tunnel gets out. Just like [DNS tunneling]({{< relref "post/dns-tunneling-detection" >}}),
the traffic gives itself away through its anomalies. A normal `ping` sends 56 bytes of payload and gets
56 bytes back; a tunnel sends large, variable payloads with a steady request/reply ratio and a high
rate.

A simple heuristic for flow analysis is the average data volume per ICMP packet: if $B$ is the observed
payload bytes and $n$ is the number of echo packets in a window,

$$\bar{p} = \frac{B}{n}, \qquad \bar{p} \gg 56 \;\Rightarrow\; \text{sospetto}$$

**Redirect.** An ICMP *Redirect* (type 5) message tells a host "use this other gateway": an attacker on
the same LAN can send it while spoofing the router to divert traffic through themselves, a MITM similar
to [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}).

## The defense

Start by turning off what you do not need on Linux hosts:

```bash
sysctl -w net.ipv4.conf.all.accept_redirects=0
sysctl -w net.ipv4.conf.all.send_redirects=0
sysctl -w net.ipv6.conf.all.accept_redirects=0
sysctl -w net.ipv4.icmp_echo_ignore_broadcasts=1
```

Then the firewall filters by type, letting through what the network needs and rate-limiting the rest
(the conntrack logic is in [stateful firewalls with nftables]({{< relref "post/stateful-firewalls-nftables" >}})):

```nft {hl_lines=[5,6,8,9]}
table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;
        # before established: from the second ping onward the flow is already "established"
        icmp type echo-request limit rate over 5/second burst 10 packets drop
        icmpv6 type echo-request limit rate over 5/second burst 10 packets drop
        ct state established,related accept
        icmp type { destination-unreachable, time-exceeded, parameter-problem } accept
        icmpv6 type { destination-unreachable, packet-too-big, time-exceeded, parameter-problem, nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert } accept
        icmp type redirect drop
        icmp type echo-request accept
        icmpv6 type echo-request accept
    }
}
```

The highlighted lines are the core of the filter: PMTUD and Neighbor Discovery keep working (RFC 4890),
redirects are dropped, and `ping` is allowed under a cap that slows down sweeps and noisy tunnels. To
block quieter tunnels, add a size check such as `meta length > 128 icmp type echo-request drop` (also
before `established`), and watch flows with [Zeek]({{< relref "post/zeek-network-security-monitoring" >}}),
which logs every echo in `conn.log` and lets you compute $\bar{p}$ per host.

## Lab

With two containers on the same bridge (see [roadmap]({{< relref "post/network-security-roadmap" >}})):

1. Load the nftables policy above on the target. From another container run `ping -c 20 -i 0.05 <target>`: how many packets get through?
2. Try `ping -s 1000 -c 3 <target>` with the `meta length > 128 ... drop` rule active: what happens?
3. Put a Linux router between the two containers, lower the MTU on its link toward the target (`ip link set eth1 mtu 1400`), and send `ping -M do -s 1472 <target>`: which ICMP message do you get back and why shouldn't you block it?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>With 20 packets spaced 50 ms apart (about 20/s), the 5/s limit with a burst of 10 drops the excess: roughly 15 packets get through (the 10 in the burst plus 5 per second), and the rest are lost.</li>
<li>An echo with a 1,000-byte payload exceeds the 128-byte rule and is dropped: <code>ping</code> receives no reply. Standard 56-byte pings (84-byte IP packets) keep going through.</li>
<li>With DF set and a 1,500-byte packet on a 1,400-byte link, the router replies with <code>Frag needed and DF set (mtu 1400)</code>, ICMP type 3 code 4. That is the exact message that drives PMTUD: if you drop it, connections carrying large packets stall.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

ICMP is a control protocol, not an optional extra: dropping it wholesale breaks PMTUD and IPv6, while
leaving it wide open hands out reconnaissance and covert channels. The right balance is filtering by
type: allow the errors the network needs, drop redirects, rate-limit echo requests, and monitor payload
sizes.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
