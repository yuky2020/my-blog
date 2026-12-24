---
title: "Port scanning with Nmap: how reconnaissance works and how to detect it"
description: "Before every attack there is a scan. How SYN scans, connect scans and UDP scans work, what Nmap sees in the responses, how long it takes and how to detect and slow down scanners with nftables and Suricata."
slug: "port-scanning-nmap-detection"
date: 2026-10-19T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Packet Analysis
    - Attacks
    - Firewall
    - Linux
keywords:
    - port scanning
    - Nmap
    - SYN scan
    - reconnaissance
    - nftables
    - T1046
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "Nmap Network Scanning — TCP SYN (Stealth) Scan"
    description: "The chapter of the official Nmap book explaining how it interprets responses to SYN, RST and ICMP."
    website: https://nmap.org/book/synscan.html
  - title: "RFC 9293 — Transmission Control Protocol (TCP)"
    description: "The TCP specification, the source of the open port and closed port responses every scan relies on."
    website: https://www.rfc-editor.org/rfc/rfc9293
  - title: "MITRE ATT&CK — T1046 Network Service Discovery"
    description: "The technique under which ATT&CK catalogues service scanning, with example tools and mitigations."
    website: https://attack.mitre.org/techniques/T1046/
  - title: "nftables wiki — Sets"
    description: "Dynamic sets with timeouts and per-element limits used to block scanners."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Sets
---

## Why it matters

Every intrusion starts from the same question: *what is listening, and where?* **Port scanning** answers
that question and is the first phase of reconnaissance (MITRE ATT&CK technique T1046). It is not an
attack in itself, but it is the earliest signal that someone is preparing the next step. Whoever
detects it has an advantage: the attacker has not done anything irreversible yet.

Understanding scanning serves two purposes: knowing what an attacker sees *of you* (your real attack
surface, see [port knocking and SPA]({{< relref "post/port-knocking-spa" >}}) to hide it) and
knowing how to recognise it in logs, for example with [Zeek]({{< relref "post/zeek-network-security-monitoring" >}})
or [Suricata]({{< relref "post/ids-ips-suricata" >}}).

## How it works

A scanner exploits the TCP behaviour defined in RFC 9293: a SYN to a listening port gets a
SYN/ACK, to a closed port gets an RST, and if a firewall discards the packet it gets nothing.
Each response classifies the port.

```mermaid
sequenceDiagram
    participant A as Scanner
    participant T as Target
    A->>T: SYN :22
    T-->>A: SYN/ACK (open)
    A->>T: RST (does not complete the handshake)
    A->>T: SYN :23
    T-->>A: RST/ACK (closed)
    A->>T: SYN :25
    Note over A,T: no response, then retry (filtered)
```

The main scan types:

- **SYN scan** (`-sS`): sends the SYN and does not complete the handshake. It is fast and, since it needs raw sockets, requires root.
- **Connect scan** (`-sT`): uses the operating system's `connect()`, so it completes the handshake and ends up in application logs.
- **UDP scan** (`-sU`): an open port often does not answer, a closed one answers with ICMP port unreachable; it is slow because ICMP is rate limited.
- **Version detection** (`-sV`): once it has found the port, it reads the banner and tries application probes.

The time needed depends on the number of ports $N$ and the rate $r$ in packets per second, plus the retries $k$:

$$T \approx \frac{N \cdot (1 + k)}{r}$$

Across all 65535 ports, with $r = 1000$ pkt/s and $k = 1$ for filtered ports, it takes about 130 seconds.
Slowing the scanner down to a few packets per second does not stop it, but turns it into an operation of hours,
much more visible.

## The attack

A typical scan first discovers hosts, then ports, then identifies services:

```bash
# 1. live hosts in the subnet, without port scanning
nmap -sn 192.0.2.0/24

# 2. SYN scan of all TCP ports on the target
sudo nmap -sS -p- --min-rate 1000 -oA scan_full 192.0.2.10

# 3. versions and default scripts only on the ports found
sudo nmap -sV -sC -p 22,80,443 192.0.2.10
```

The same job in "slow" mode, to get around simple thresholds, lowers the rate and randomises the order:

```bash
sudo nmap -sS -p- -T2 --scan-delay 500ms --randomize-hosts 192.0.2.10
```

On the wire, a SYN scan has a clear signature: a single source IP, many distinct destination
ports, SYN-only packets and many returning RSTs. In Wireshark the filter
`tcp.flags.syn==1 && tcp.flags.ack==0`, sorted by port, is enough.

## The defence

You cannot stop someone from sending a SYN, but you can **reduce what answers** (only the services
needed, `policy drop` on the rest) and **penalise whoever probes too much**. With nftables a dynamic set
collects the IPs that hit too many unserved ports and blocks them for a while:

```nft {hl_lines=[2,9,12]}
table inet filter {
    set scanners { type ipv4_addr; flags dynamic,timeout; timeout 10m; size 65535; }

    set conta    { type ipv4_addr; flags dynamic,timeout; timeout 1m; size 65535; }

    chain input {
        type filter hook input priority 0; policy drop;
        ct state established,related accept
        ip saddr @scanners drop
        tcp dport { 22, 443 } ct state new accept
        # arriva qui solo chi tocca porte non servite
        ct state new add @conta { ip saddr limit rate over 5/second burst 10 packets } add @scanners { ip saddr } log prefix "scan: " drop
    }
}
```

Legitimate ports are accepted first, so only packets to *unserved* ports feed the
counter. Whoever touches more than 5 per second ends up in `@scanners` and is dropped for ten minutes
(details on sets and conntrack in [stateful firewall with nftables]({{< relref "post/stateful-firewalls-nftables" >}})).

Watch out for SYNs with a spoofed source: anyone can get one of your customers' IPs into `@scanners`.
A short timeout and a list of addresses that are never blocked reduce the damage.

A rate threshold does not see a slow scan, though. For that you need a longer window: in
Suricata a rule with `threshold` counts SYNs per source and sends the alert to the
[SIEM]({{< relref "post/siem-log-correlation" >}}).

```suricata
alert tcp $EXTERNAL_NET any -> $HOME_NET any (msg:"Possibile port scan SYN"; flags:S,12; \
    threshold: type both, track by_src, count 30, seconds 60; sid:1000046; rev:1;)
```

Other measures: do not return informative banners, filter outbound ICMP port unreachable where it makes
sense, and scan your own network before others do, so you know your real surface.

## Lab

With [containerlab]({{< relref "post/network-security-roadmap" >}}) or two containers on the same bridge:
a target with the nftables policy above and an attacker with Nmap.

1. Run `nmap -sS -p- --min-rate 1000` from the attacker against the target with no rules: how many ports come out `open` and `closed`?
2. Load the nftables configuration. Repeat the scan: what changes in the output and in `nft list set inet filter scanners`?
3. Run it again with `-T2 --scan-delay 500ms`: does it get blocked? Why or why not?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>Without rules the unserved ports answer RST: Nmap counts them as <code>closed</code> and reports only the open ones (for example 22 and 443).</li>
<li>With the <code>drop</code> policy the unserved ports do not answer: after the first packets the IP goes into <code>@scanners</code> and the rest is dropped. Nmap sees almost everything as <code>filtered</code> and may even miss the open ports, because its SYNs to 22 and 443 are also dropped by the <code>ip saddr @scanners drop</code> rule.</li>
<li>At 2 packets per second the 5/s limit does not trigger: the scanner gets through. A slow scan needs a long window (Suricata/Zeek with a threshold over minutes or hours), not a simple rate limit.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

Port scanning is noisy by nature: a single IP probing many ports leaves obvious traces. An effective
defence combines a minimal surface (only what is needed answers), automatic penalties for fast
scanners and detection over long windows for slow ones. Reconnaissance is the moment when stopping
an attack is cheapest.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
