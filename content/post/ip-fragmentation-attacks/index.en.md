---
title: "IP fragmentation: overlaps, IDS and firewall evasion and how to defend"
description: "How IP fragment reassembly works, why overlapping and tiny fragments fool firewalls and IDS, and how nftables, the Linux kernel and Suricata close the attack surface."
slug: "ip-fragmentation-attacks"
date: 2026-11-19T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Firewall
    - IDS/IPS
    - Packet Analysis
    - Linux
keywords:
    - IP fragmentation
    - overlapping fragments
    - tiny fragment attack
    - IDS evasion
    - RFC 8900
    - reassembly
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 791 — Internet Protocol"
    description: "Original definition of IPv4 fragmentation and reassembly."
    website: https://www.rfc-editor.org/rfc/rfc791
  - title: "RFC 1858 — Security Considerations for IP Fragment Filtering"
    description: "Tiny fragment and overlapping fragment attacks against packet filters."
    website: https://www.rfc-editor.org/rfc/rfc1858
  - title: "RFC 8900 — IP Fragmentation Considered Fragile"
    description: "Why fragmentation is fragile and should be avoided in modern protocols."
    website: https://www.rfc-editor.org/rfc/rfc8900
  - title: "RFC 5722 — Handling of Overlapping IPv6 Fragments"
    description: "IPv6 forbids overlapping fragments and requires the whole datagram to be discarded."
    website: https://www.rfc-editor.org/rfc/rfc5722
---

## Why it matters

An IP datagram larger than the path MTU gets split into **fragments**. Only the first one carries the layer 4 header (TCP/UDP ports, flags); the others are "pieces of payload" with no context. So a firewall or IDS that decides on a single packet sees a different reality from that of the destination host, which *reassembles* and interprets it. That gap is a classic **evasion** channel: [RFC 1858](https://www.rfc-editor.org/rfc/rfc1858) has described it since 1995 and [RFC 8900](https://www.rfc-editor.org/rfc/rfc8900) restates that fragmentation is "fragile". This ties into [IDS/IPS with Suricata]({{< relref "post/ids-ips-suricata" >}}) and [nftables]({{< relref "post/stateful-firewalls-nftables" >}}) filters.

## How it works

Every fragment carries `Identification` (the same value for the whole datagram), `Fragment Offset` (in units of 8 bytes) and the `MF` (*More Fragments*) flag. The receiver collects the pieces with the same four-tuple (src, dst, ID, protocol) and puts them back together. With payload $P$ and MTU $M$, and a 20-byte header, the number of fragments is

$$n = \left\lceil \frac{P}{8\,\lfloor (M-20)/8 \rfloor} \right\rceil, \qquad P = 4000,\ M = 1500 \Rightarrow n = 3$$

```mermaid
sequenceDiagram
    participant A as Attacker
    participant F as Firewall/IDS
    participant H as Host
    A->>F: Fragment 1 (offset 0, 8 bytes: partial TCP header)
    F->>H: forwards (no rule matched in the mini-header)
    A->>F: Fragment 2 (offset 1, overwrites the flags)
    F->>H: forwards
    H->>H: reassembles: TCP SYN to a blocked port
    Note over F,H: the filter decided on different data from what the host saw
```

## The attack

Two historic techniques. The **tiny fragment**: the first fragment is so small (8 bytes) that the TCP flags end up in the second, and a "stateless" filter that checks only the first one never sees them. The **overlapping fragment**: two fragments cover the same bytes; the filter sees one content, the host (depending on the OS: *first wins* or *last wins*) rebuilds another. In a lab with `scapy`, **only on networks you control**:

```python
from scapy.all import IP, TCP, Raw, send, fragment

DST = "10.0.0.1"   # lab host

# Fragment 1: "harmless" TCP header (ACK flag) to port 80
f1 = IP(dst=DST, id=4242, flags="MF", frag=0, proto=6) / bytes(
    TCP(sport=40000, dport=80, flags="A"))[:16]
# Fragment 2 (offset 1 = byte 8): overwrites the flags area with SYN
f2 = IP(dst=DST, id=4242, flags=0, frag=1, proto=6) / b"\x00" * 16
send([f1, f2], verbose=False)

# Alternative: fragment a real packet into 8 bytes per fragment
send(fragment(IP(dst=DST)/TCP(dport=22,flags="S")/Raw("A"*32), fragsize=8))
```

With `nmap -f` (8-byte fragments) or `-ff` (16 bytes) you get the same effect while scanning: see [Port scanning with Nmap]({{< relref "post/port-scanning-nmap-detection" >}}). There is also the opposite use, the **fragment flood** against reassembly memory: fragments that are never completed occupy buffers until the timeout (different from the old `teardrop`, which crashed the system with overlapping fragments).

## The defence

**1. Reassemble before filtering.** With `conntrack` the Linux kernel **defragments** packets before nftables, so the rules see complete datagrams. Remember to limit resources:

```bash {hl_lines=[2,3,4]}
# /etc/sysctl.d/91-frag.conf
net.ipv4.ipfrag_high_thresh = 4194304
net.ipv4.ipfrag_low_thresh  = 3145728
net.ipv4.ipfrag_time        = 15
```

**2. Drop what you don't need.** On a modern perimeter almost no legitimate traffic needs fragments (PMTUD and TCP MSS avoid fragmentation, see [ICMP]({{< relref "post/icmp-security-filtering" >}})):

```nft {hl_lines=[4,5,9]}
table inet filter {
  chain frammenti {
    type filter hook prerouting priority -450; policy accept;   # before defragmentation
    ip frag-off & 0x1fff != 0 ip protocol { tcp, udp } drop
    ip frag-off & 0x2000 != 0 ip frag-off & 0x1fff == 0 meta length < 120 drop
  }
  chain input {
    type filter hook input priority 0; policy drop;
    ct state invalid drop
    ct state established,related accept
  }
}
```

Line 4 drops non-initial fragments to TCP/UDP, line 5 first fragments too small to contain the L4 headers, line 9 out-of-state segments. The first two live in a `prerouting` chain with priority -450: conntrack reassembles packets at -400, so in `input` you no longer see fragments. Careful: dropping all UDP fragments can break large DNS responses and some tunnels; try `counter` instead of `drop` first. In IPv6 the equivalent rule works on the `frag` header; [RFC 5722](https://www.rfc-editor.org/rfc/rfc5722) requires discarding the whole datagram if fragments overlap.

**3. IDS with consistent reassembly.** Suricata has the `defrag` engine with a per-destination-OS policy; set the right one for each network:

```yaml
defrag:
  memcap: 64mb
  hash-size: 65536
  max-frags: 65535
  timeout: 30
host-os-policy:
  linux: [10.0.0.0/24]
  windows: [10.0.1.0/24]
```

If fragments are anomalous, a `decode-event` or `stream-event` rule raises an alert to send to the [SIEM]({{< relref "post/siem-log-correlation" >}}).

## Lab

1. On a containerlab node enable `nft` with the rules above minus lines 4–5, plus `tcp dport 22 drop`.
2. From the attacker send `nmap -f -sS -p 22 10.0.0.1`; watch with `tcpdump -ni eth0 'ip[6:2] & 0x3fff != 0'`.
3. Enable lines 4–5 and repeat. What changes? Compute $n$ for a 6000-byte payload with MTU 1500.

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>Without the rules, if the firewall is stateless and evaluates only the first fragment, the following fragments get through; with <code>conntrack</code> active the kernel reassembles and port 22 stays closed, so the test depends on the configuration. With lines 4–5, non-initial fragments and ones that are too small are dropped: <code>nmap -f</code> gets no answer. For the calculation: useful payload per fragment $8\lfloor 1480/8 \rfloor = 1480$ bytes, so $n = \lceil 6000/1480 \rceil = 5$.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Fragmentation is a leftover of 1980s design that today mostly serves attackers: the practical rule is to reassemble where you make decisions (conntrack, Suricata with per-OS policy), drop anomalous fragments and design protocols so they never fragment (MSS clamping, working PMTUD, DNS over TCP/short EDNS).

**Next in the series:** another deep dive on the network perimeter · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
