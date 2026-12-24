---
title: "IDS and IPS with Suricata"
description: "The firewall decides who gets through, Suricata looks at what gets through. IDS and IPS modes, how to read and write a rule, and how to recognise the scan from the previous chapters."
slug: "ids-ips-suricata"
date: 2026-08-25T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - IDS/IPS
    - Network Observability
keywords:
    - Suricata
    - IDS
    - IPS
    - regole suricata
    - rilevamento intrusioni
image: "cover-en.jpg"
toc: true
links:
  - title: "Suricata — documentazione"
    description: The official Suricata manual, with the rule format.
    website: https://docs.suricata.io/
  - title: "Emerging Threats Open ruleset"
    description: A free, up-to-date rule set, the starting point of every installation.
    website: https://rules.emergingthreats.net/
---

## Why it matters

The [firewall]({{< relref "post/stateful-firewalls-nftables" >}}) decides **who** may talk to whom. But an
allowed connection (an HTTP request to the web server in the DMZ) can carry an exploit. The firewall doesn't
see it: to it, it's traffic on port 80, permitted. You need something that inspects the **content** and
recognises the patterns of an attack. That's an IDS/IPS, and Suricata is the reference open source tool.

## IDS or IPS: where it sits on the network

The same machine does two different jobs depending on where you put it.

```mermaid
flowchart LR
    subgraph IDS["IDS mode: observes"]
        T1[Traffic] --> SW[Switch<br/>port mirror] -.copy.-> S1[Suricata]
        T1 --> Dest1[Destination]
        S1 --> Alert1[Alert]
    end
    subgraph IPS["IPS mode: blocks"]
        T2[Traffic] --> S2[Suricata<br/>inline] --> Dest2[Destination]
        S2 --> Drop[Drops malicious packets]
    end
```

- **IDS (Intrusion Detection System)**: Suricata receives a **copy** of the traffic (from a switch mirror
  port) and raises alerts. It isn't in the packet path: it can't slow down or block anything. If it crashes,
  the network doesn't stop.
- **IPS (Intrusion Prevention System)**: Suricata is **inline**, that is, in the middle of the traffic. It
  can drop malicious packets, but every packet goes through it: it becomes a bottleneck and a possible point
  of failure.

The choice is a trade-off between security and operational risk. You often start in IDS to "listen", and
move to IPS only for the rules you trust.

## Installing Suricata in the lab

In the containerlab lab you add a node with Suricata. In IDS mode it listens on an interface; in IPS mode it
sits between two interfaces with `nfqueue` and an nftables rule that diverts the traffic.

```bash
# IDS: listens on eth1 and logs in EVE (JSON) format
suricata -i eth1 -l /var/log/suricata

# update the rules (Emerging Threats Open)
suricata-update
```

Alerts end up in `/var/log/suricata/eve.json`, one JSON line per event, ready to be read by tools such as
EveBox or shipped to a centralised log system, the topic of the chapter on observability.

## Anatomy of a rule

A Suricata rule has two parts: the **header** (action, protocol, who to whom) and the **options** in
parentheses (what to look for, how to report it).

```text
alert tcp any any -> 10.0.1.10 80 (msg:"Possibile SQL injection UNION SELECT"; \
    content:"UNION"; nocase; content:"SELECT"; nocase; distance:0; \
    flow:established,to_server; classtype:web-application-attack; sid:1000001; rev:1;)
```

Read piece by piece:

- `alert tcp any any -> 10.0.1.10 80`: raises an **alert** for TCP traffic from anyone to the web server
  (port 80). In IPS, `alert` becomes `drop`.
- `content:"UNION"; nocase;`: looks for the string `UNION` in the payload, ignoring case.
- `distance:0;` on the second `content`: `SELECT` must appear after `UNION`.
- `flow:established,to_server;`: only on already established connections, in packets going to the server. It
  reduces false positives.
- `sid:1000001;`: the unique identifier of the rule. Local sids start at 1000000.

The format is the same as Snort's, so most rules are interchangeable.

## Recognising the attacks from the previous chapters

Suricata doesn't see the ARP spoofing of
[chapter 02]({{< relref "post/layer2-attacks-arp-spoofing" >}}) with a content rule, because ARP is layer
2, and it has no check that reports when the same IP changes MAC: for that you add a dedicated tool such as
`arpwatch`. The `nmap -sS` scan, on the other hand, is recognised by its frequency:

```text
alert tcp any any -> $HOME_NET any (msg:"Possibile port scan SYN"; \
    flags:S; flow:to_server; \
    threshold:type both,track by_src,count 30,seconds 5; \
    classtype:attempted-recon; sid:1000002; rev:1;)
```

`threshold` is the key: it doesn't alert on a single SYN (normal), but on **30 SYNs in 5 seconds from the
same source**, which is the pattern of a scan. Without a threshold, a rule like this would generate thousands
of false positives.

## The real problem: false positives

An IDS that alerts on everything is an IDS nobody looks at. Running an IDS isn't about writing rules, it's
about **reducing noise**: raising thresholds, limiting rules to the traffic that matters, disabling the ones
that don't apply to your network. A full Emerging Threats ruleset has tens of thousands of rules: enabling
them all blindly buries the real alerts under the useless ones.

## Lab

1. Start Suricata in IDS mode on the node that receives the traffic.
2. From the `attacker` node, run `nmap -sS` against another node.
3. Add the `sid:1000002` rule in a `local.rules` file, reload and repeat the scan.
4. Read `eve.json` and find the `alert` event generated by the scan:
   `jq 'select(.event_type=="alert") | .alert.signature' /var/log/suricata/eve.json`.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why can't Suricata in IDS mode block the scan it detects?</summary>
<p>Because in IDS mode it only receives a <em>copy</em> of the traffic from a mirror port: the real packets
have already reached their destination by the time Suricata analyses them. It can only raise an alert after
the fact. To block you need IPS mode, where Suricata is inline and every packet has to cross it before going
on: only there does <code>drop</code> have an effect. The price is that Suricata becomes a critical point: if
it saturates or crashes, it blocks all traffic.</p>
</details>
{{< /rawhtml >}}

## Conclusion

An IDS/IPS is the second layer of defence in depth: it sees what the firewall lets through. But it's only as
good as its rules and the care you put into fighting noise. An IDS that is installed and forgotten produces
alerts nobody reads.

So far we've worked on plaintext packets. From the next chapter we move up to the application, where
cryptography comes in: how TLS protects a connection, and why not even an inline IPS can read inside a
properly encrypted stream.

**Next in the series:** [06 · TLS 1.3 in depth]({{< relref "post/tls-deep-dive" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
