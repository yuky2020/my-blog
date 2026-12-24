---
title: "SYN flood and SYN cookies: defending the TCP handshake"
description: "How an attacker exhausts the backlog queue with spoofed SYNs, why SYN cookies remove state from the server, and how to configure sysctl and nftables synproxy to protect an exposed service."
slug: "syn-flood-syn-cookies"
date: 2026-11-06T09:00:00+02:00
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
    - SYN flood
    - SYN cookies
    - synproxy
    - TCP handshake
    - backlog
    - DDoS
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 4987 — TCP SYN Flooding Attacks and Common Mitigations"
    description: "Description of the attack and a catalogue of countermeasures, SYN cookies included."
    website: https://www.rfc-editor.org/rfc/rfc4987
  - title: "RFC 9293 — Transmission Control Protocol (TCP)"
    description: "The current TCP specification, with the state machine and the three-way handshake."
    website: https://www.rfc-editor.org/rfc/rfc9293
  - title: "Linux kernel — IP sysctl"
    description: "Official documentation for tcp_syncookies, tcp_max_syn_backlog and tcp_synack_retries."
    website: https://www.kernel.org/doc/html/latest/networking/ip-sysctl.html
  - title: "nftables wiki — Synproxy"
    description: "Syntax and requirements of the synproxy rule in nftables."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Synproxy
---

A three-way handshake costs the attacker a single 60-byte packet. It costs the server memory, timers and an entry in a fixed-size table. This asymmetry is the heart of the **SYN flood**, one of the oldest DoS attacks (1996) and still around: it does not saturate bandwidth, it saturates *state*. In the article on the [anatomy of DDoS attacks]({{< relref "post/ddos-anatomy-and-mitigation" >}}) we mentioned it in one line; here we open it up.

## Why it matters

When a SYN arrives on a listening port, the kernel creates a **half-open connection** and replies with a SYN-ACK. If the client does not complete the handshake with the final ACK, the entry stays in memory until the SYN-ACK retransmits run out. If the source address is spoofed, the ACK will never arrive.

How long it stays is set by the retransmits with exponential backoff. With `tcp_synack_retries=5` (the Linux default) the attempts happen at 1, 2, 4, 8, 16 and 32 seconds, so:

$$T = \sum_{i=0}^{5} 2^i = 63\ \text{s}$$

By Little's law the average number of occupied entries is $N = \lambda T$, where $\lambda$ is the SYN rate. The queue is full when $N$ reaches the backlog $B$, that is at:

$$\lambda_{crit} = \frac{B}{T} = \frac{256}{63} \approx 4\ \text{SYN/s}$$

Four packets per second are enough to keep legitimate clients out of a service with a backlog of 256 and no SYN cookies. No botnet needed. (256 is an example value: current systems often start with larger queues and cookies enabled, but the reasoning is the same.)

## How it works

```mermaid
sequenceDiagram
    participant A as Attacker (IP spoofed)
    participant S as Server
    participant V as Spoofed victim host
    A->>S: SYN (src=V, seq=x)
    S->>V: SYN-ACK (seq=y, ack=x+1)
    Note over S: half-open entry in backlog for ~63 s
    V--xS: no ACK (V never opened anything)
    S->>V: SYN-ACK retransmit (1, 2, 4... s)
    Note over S: backlog full, new SYNs dropped
```

**SYN cookies** (D. J. Bernstein, 1996) take state out of the problem: when the backlog is saturated the server stores nothing, and instead encodes the information it needs *inside the sequence number* of the SYN-ACK. The classic scheme is:

- 5 bits: a time counter $t$ (changes every 64 s);
- 3 bits: the index of the MSS in a table of 8 values;
- 24 bits: a cryptographic hash of (source IP and port, destination IP and port, $t$, server secret).

If an ACK arrives, the server recomputes the hash: if $ack-1$ matches a valid cookie it rebuilds the connection, otherwise it drops it. An attacker guessing blindly has probability $2^{-24} \approx 6 \cdot 10^{-8}$ per attempt. The price: TCP options that are not encoded are lost (Linux partly recovers them from the timestamp, when enabled), which is why cookies only kick in when the backlog is full.

## The attack

With `hping3` one line is enough to generate a lab flood (run it **only** on a test network you control):

```bash
# SYN flood against 192.0.2.10:80 with random sources, 1000 pkt/s
sudo hping3 -S -p 80 --rand-source -i u1000 192.0.2.10

# On the target: count the half-open entries
ss -ant state syn-recv | wc -l
nstat -az TcpExtTCPReqQFullDrop TcpExtSyncookiesSent
```

With `tcp_syncookies=0` the `TcpExtTCPReqQFullDrop` counter climbs and real clients get timeouts. With cookies enabled `TcpExtSyncookiesSent` climbs and the service keeps answering. Beware of the false sense of security: cookies save memory, but the flood still consumes CPU and bandwidth, and a valid (non-spoofed) **ACK flood** gets past the scheme anyway.

## The defence

First layer, the kernel. The value `1` enables cookies only on overflow, `2` forces them always (useful for testing).

```bash
# /etc/sysctl.d/90-tcp-flood.conf
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_max_syn_backlog = 4096
net.ipv4.tcp_synack_retries = 3
net.core.somaxconn = 4096
```

Reducing retransmits to 3 lowers $T$ to $1+2+4+8=15$ s and quadruples $\lambda_{crit}$ for the same backlog. Second layer, nftables **synproxy**: the firewall completes the handshake with the client *on behalf of* the server and forwards the connection only after a valid ACK, so the application never sees the spoofed SYNs.

```nft {hl_lines=[4,10,11]}
table inet raw {
  chain prerouting {
    type filter hook prerouting priority raw; policy accept;
    tcp dport 80 tcp flags syn notrack
  }
}
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    tcp dport 80 ct state invalid,untracked synproxy mss 1460 wscale 7 timestamp sack-perm
    ct state invalid drop
    ct state established,related accept
  }
}
```

Line 4 (`notrack` on SYNs) stops conntrack from creating state for packets not yet validated; lines 10-11 handle the handshake and drop the rest. You also need `sysctl -w net.netfilter.nf_conntrack_tcp_loose=0`, otherwise conntrack accepts ACKs without a SYN and the proxy is bypassed.

## Lab

In a lab with two network namespaces (`ip netns add`) or with [containerlab]({{< relref "post/network-security-roadmap" >}}):

1. Start `python3 -m http.server 80` in the server namespace with `tcp_syncookies=0` and `tcp_max_syn_backlog=128`.
2. Launch `hping3 --flood` from the attacker and try `curl` from the client: measure the response time.
3. Re-enable cookies and repeat. What changes in `nstat`? Compute $\lambda_{crit}$ for the parameters you chose.

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>With <code>tcp_syncookies=0</code> and a backlog of 128, $\lambda_{crit}=128/63\approx 2$ SYN/s: <code>curl</code> times out after a few seconds of flood and <code>TcpExtTCPReqQFullDrop</code> grows. With <code>tcp_syncookies=1</code> <code>TcpExtSyncookiesSent</code> grows, the backlog stays saturated but legitimate connections complete, with a slight delay due to the CPU. Lowering <code>tcp_synack_retries</code> to 3 the lifetime drops from 63 s to 15 s and the threshold rises to $128/15\approx 8.5$ SYN/s: useful, but no substitute for cookies.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The SYN flood works because TCP allocates state before authenticating the peer. SYN cookies move that state into the packet, synproxy moves it onto the firewall, and timer tuning widens the margin. None of the three stops a volumetric attack: for that you need the upstream mitigation covered in [RTBH and Flowspec]({{< relref "post/rtbh-bgp-flowspec-ddos-mitigation" >}}), and filtering spoofed sources with [BCP 38]({{< relref "post/anti-spoofing-bcp38-urpf" >}}) removes the attack's premise at the root.

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
