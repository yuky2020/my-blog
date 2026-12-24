---
title: "Packet analysis with Wireshark"
description: "A pcap file holds the truth about what happened on the network. A method for reading a capture, the filters that matter, and how to find ARP spoofing, port scans and DNS poisoning in the bytes."
slug: "packet-analysis-wireshark"
date: 2026-09-29T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Packet Analysis
    - Network Observability
keywords:
    - Wireshark
    - analisi pcap
    - tshark
    - display filter
image: "cover-en.jpg"
toc: true
links:
  - title: "Wireshark — User's Guide"
    description: "The official manual, with the full display filter syntax."
    website: https://www.wireshark.org/docs/wsug_html_chunked/
  - title: "Wireshark — Display Filter Reference"
    description: "The list of every filterable field, by protocol."
    website: https://www.wireshark.org/docs/dfref/
  - title: "Sample Captures (Wireshark Wiki)"
    description: "Sample captures, including many real attacks, to practise on."
    website: https://wiki.wireshark.org/SampleCaptures
---

## Why it matters

Every chapter so far has produced traffic: fake ARPs, scans, poisoned DNS queries, SYN floods. A
capture file, a **pcap**, contains all of them, byte by byte. Knowing how to read a pcap is
the skill that closes the loop: it is how you reconstruct what happened after an incident, and it
is the best way to **really understand** protocols, by watching them work instead of reading
descriptions of them.

Wireshark is the graphical tool; `tshark` is its command-line version, useful in the lab and
in scripts. All the captures in this chapter are produced in the containerlab lab by repeating the
attacks from the previous chapters.

## A method, not random clicking

Opening a pcap with 200,000 packets and scrolling around at random gets you nowhere. The method is
always the same, from general to specific:

```mermaid
flowchart TD
    A["1. Overview<br/>Statistics > Protocol Hierarchy"] --> B["2. Who talks to whom<br/>Statistics > Conversations"]
    B --> C["3. Isolate with a display filter<br/>cut down to what matters"]
    C --> D["4. Follow the stream<br/>Follow TCP/UDP Stream"]
    D --> E["5. Conclusion<br/>what happened, with evidence"]
```

1. **Protocol Hierarchy** tells you what kind of traffic the capture is made of: lots of ARP? A DNS spike? It is the
   first anomaly to look for.
2. **Conversations** lists host pairs and how much traffic they exchange: a host talking to
   everyone else is suspicious.
3. **Display filters** cut the noise. They are the real Wireshark skill.
4. **Follow Stream** reconstructs a whole conversation as an application would see it.

## Capture filters and display filters

Two different systems, often confused:

- **Capture filter** (BPF syntax, like tcpdump): decides what to **record**. Applied up front,
  it cannot be undone. E.g. `host 10.0.0.10`.
- **Display filter** (Wireshark syntax): decides what to **show** of what has already been captured.
  Change it as you like. E.g. `ip.addr == 10.0.0.10 && tcp.flags.syn == 1`.

Capture wide and filter narrow: better to have everything and hide it than to find out later you
did not record the packet you needed.

## Finding the attacks from the series

### ARP spoofing (chapter 02)

Wireshark has a built-in detector. The telltale sign is the same MAC announcing itself for two different IPs,
or an IP changing MAC:

```text
# display filter: all ARP replies
arp.opcode == 2
```

In the "Expert Information" panel you get the warning `duplicate IP address configured`: that is ARP
spoofing as seen by the analyser. In `tshark`:

```bash
tshark -r cattura.pcap -Y 'arp.duplicate-address-detected' -T fields -e arp.src.proto_ipv4 -e arp.src.hw_mac
```

### SYN port scan (chapters 04-05)

A single host sending lots of SYNs to different ports without completing the handshakes:

```text
tcp.flags.syn == 1 && tcp.flags.ack == 0
```

In Conversations you see one host with hundreds of connections, each of just a few packets: the signature
of a scan.

### DNS poisoning (chapter 07)

Two answers to the same query with different IPs, or an answer that arrives before the question to the
real server:

```text
dns.flags.response == 1 && dns.qry.name == "banca.it"
```

Comparing the IP in the answer with the expected one reveals the forgery.

## tshark in the lab

`tshark` makes the analysis reproducible and scriptable. Useful examples:

```bash
# the 10 largest conversations
tshark -r cattura.pcap -q -z conv,ip

# protocol hierarchy (the overview, from the command line)
tshark -r cattura.pcap -q -z io,phs

# extract all DNS queries with the answer IP
tshark -r cattura.pcap -Y 'dns.flags.response==1' \
  -T fields -e dns.qry.name -e dns.a
```

## A complete case

Let's put the method together on a capture produced in the lab during an ARP spoofing attack:

1. **Protocol Hierarchy**: a much higher share of ARP than normal. Suspicious.
2. **Conversations / ARP**: one MAC (the attacker) sends replies for two IPs, the gateway and the victim.
3. **Filter** `arp.opcode == 2`: you see the unsolicited replies, repeated every couple of seconds.
4. **Follow Stream** on one of the victim's TCP connections: the packets physically go through the
   attacker's MAC, even though they are addressed to the gateway.
5. **Conclusion**: ARP spoofing in progress from the host with that MAC, with evidence in the packets and the
   timestamps.

## Lab

1. In the lab, start a capture (`tshark -i <switch-port> -w caso.pcap`) and launch one of the
   attacks from chapters 02, 04 or 07.
2. Stop the capture and open it in Wireshark.
3. Apply the five-step method and write a three-line conclusion: who, what, with
   what evidence.
4. Do it again for a second attack without knowing in advance which one: it trains your pattern recognition.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> in a capture taken on a normal switch port, why might you not see the traffic between two other hosts?</summary>
<p>Because a switch, unlike a hub, forwards frames only to the destination's port: only your own
traffic reaches your port (plus broadcast and multicast). To capture other hosts'
traffic you need a <strong>mirror port</strong> (SPAN) configured on the switch, which copies the
traffic of other ports to yours. It is the same reason the IDS in
<a href="/p/ids-ips-suricata/">chapter 05</a> needs a mirror port in passive mode.
Paradoxically, during a successful MAC flooding attack (chapter 02) you would see <em>everything</em>, because the
degraded switch behaves like a hub: the same anomaly is both the attack and the symptom.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Packet analysis is the skill that ties the series together: every attack studied leaves a
recognisable trace in the pcap, and an orderly method (overview, conversations, filter, stream,
conclusion) finds it without drowning in data. It is also the most effective way to internalise
protocols: seeing them, not reading about them.

One last step remains: putting it all together in a permanent environment where you can keep
experimenting. The next and final chapter builds the complete homelab.

**Next in the series:** [11 · A security homelab]({{< relref "post/building-a-security-homelab" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
