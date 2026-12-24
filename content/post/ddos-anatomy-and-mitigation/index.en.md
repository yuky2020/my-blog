---
title: "Anatomy of a DDoS"
description: "Volumetric, protocol, and application-layer: the three families of availability attacks. Why amplification multiplies an attacker's power, and what you can actually mitigate on your own."
slug: "ddos-anatomy-and-mitigation"
date: 2026-09-15T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Firewall
keywords:
    - DDoS
    - amplificazione
    - SYN flood
    - mitigazione DDoS
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 4987 - TCP SYN Flooding Attacks and Mitigations"
    description: "The reference analysis of SYN floods and SYN cookies."
    website: https://www.rfc-editor.org/rfc/rfc4987
  - title: "CISA - Understanding and Responding to DDoS Attacks"
    description: "Operational guide to responding to DDoS attacks."
    website: https://www.cisa.gov/news-events/alerts
  - title: "MANRS"
    description: "Routing best practices that reduce spoofing at the source."
    website: https://www.manrs.org/
---

## Why it matters

Confidentiality and integrity are protected with cryptography. **Availability** is not: there is no
key that stops a million requests from saturating a server. A DDoS (Distributed Denial of Service)
attacks that third leg directly (threat T4 in the
[threat model]({{< relref "post/threat-modeling-networks" >}})) using brute force distributed across
thousands of machines.

It is also the chapter with an uncomfortable truth: against a large volumetric attack, there is
almost nothing you can do on your own. Understanding **why** is the first step to defending well.

## Three families, three targets

```mermaid
flowchart TD
    DDoS[DDoS] --> V["Volumetric<br/>saturate bandwidth"]
    DDoS --> P["Protocol<br/>exhaust state tables"]
    DDoS --> A["Application (L7)<br/>saturate server CPU/DB"]
    V --> V1["UDP/DNS/NTP flood<br/>amplification"]
    P --> P1["SYN flood<br/>half-open connections"]
    A --> A1["HTTP flood<br/>repeated 'expensive' requests"]
    style V fill:#fde2e4,stroke:#e63946
    style P fill:#fde2e4,stroke:#e63946
    style A fill:#fde2e4,stroke:#e63946
```

- **Volumetric**: fill up inbound bandwidth. Measured in Gbit/s or Tbit/s. Once the pipe is full, no
  local rule helps: legitimate traffic never even arrives.
- **Protocol**: no bandwidth needed, just exhausting a resource. A SYN flood fills the table of
  half-open connections.
- **Application**: few requests, but expensive ones (a complex search, a login). Hard to tell apart
  from real traffic.

## SYN floods and SYN cookies

When a client opens a TCP connection, it sends a SYN; the server replies with a SYN-ACK and
**allocates memory** for the half-open connection while waiting for the final ACK. A SYN flood sends
many SYNs, often with spoofed source IPs, and never finishes the handshake. The table fills up, and
real clients can no longer get in.

The defense is elegant: **SYN cookies**. The server does not allocate memory on a SYN. It encodes
the state inside the SYN-ACK sequence number (a cryptographic function of the connection
parameters). If the final ACK comes back, the server decodes it and reconstructs the state; if it
never comes back, as in a flood, nothing was wasted.

```bash
# enable SYN cookies in the Linux kernel
sysctl -w net.ipv4.tcp_syncookies=1
```

## Amplification: why a small attacker hurts

The largest volumetric attacks rely on **amplification**. The attacker sends a tiny query to a
public server (DNS, NTP, memcached), but spoofs the source IP to be the **victim's** address. The
server replies, to the victim, with a much larger packet.

The amplification factor is the ratio:

$$
F = \frac{\text{dimensione della risposta}}{\text{dimensione della richiesta}}
$$

For a DNS `ANY` query, a response can be dozens of times larger than the request; with misconfigured
memcached, factors above $10\,000$ have been seen. With $F = 50$, an attacker with 1 Gbit/s of
upload generates 50 Gbit/s toward the victim. The attacker's firepower is **multiplied** by
reflector servers.

Amplification depends on two flaws: public servers that answer anyone, and networks that let
packets leave with spoofed source IPs (lack of **BCP 38 / source address validation**). Both have to
be fixed by other people, not the victim, which is why DDoS is a collective problem.

## What you can mitigate yourself, and what you cannot

| Attack | Mitigable locally? | How |
|---|---|---|
| SYN flood | Yes, largely | SYN cookies, rate limiting on `new` |
| HTTP flood (L7) | Partly | per-IP rate limiting, CAPTCHA, caching |
| Small volumetric | Partly | rate limiting, router filters |
| Large volumetric | **No** | requires an upstream mitigation service (scrubbing) |

For large volumetric attacks the reality is simple: if your inbound pipe is full, filtering has to
happen **before** traffic reaches your link, meaning an upstream scrubbing provider or a CDN that
absorbs the attack on its own network. That is a service, not a configuration.

Locally, nftables rate limiting (from [chapter 04]({{< relref "post/stateful-firewalls-nftables" >}}))
helps against small attacks:

```nftables {hl_lines=[4]}
table inet filter {
    chain input {
        type filter hook input priority 0; policy accept;
        tcp dport 443 ct state new limit rate 50/second burst 100 packets accept
        tcp dport 443 ct state new drop     # above the threshold: drop new SYNs
    }
}
```

The highlighted line caps **new** connections at 50/s: already `established` connections are
untouched, so connected legitimate users keep working. The cap is **global**, though: during an
attack the attacker eats most of the available slots, locking out new legitimate users. Per-source-IP
rate limiting helps, except against spoofed sources.

## Lab

In the containerlab setup (contained traffic, this demonstrates the mechanism rather than a real
flood):

1. On the server node, enable `tcp_syncookies` and watch `netstat -s | grep -i syn`.
2. From the attacker node, generate a burst of SYNs with `hping3 -S --flood -p 443 <server>`.
3. Compare connection table usage with and without SYN cookies.
4. Add nftables rate limiting and measure how many new connections get through.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why is spoofing the source IP useful to an attacker in a volumetric flood, but not in an HTTP flood?</summary>
<p>In a volumetric or SYN flood the attacker does not need to receive replies: they just want to
flood. Spoofing the source IP hides the origin and, in amplification attacks, directs reflector
replies at the victim. In an HTTP flood, on the other hand, you have to complete the TCP handshake
and the TLS session to send real HTTP requests: that requires a real source IP that receives the
replies, so spoofing is not possible. That is why L7 attacks use botnets of real compromised
machines rather than spoofed packets.</p>
</details>
{{< /rawhtml >}}

## Conclusion

DDoS attacks availability, which cryptography cannot protect. Some forms can be mitigated on your
own (SYN cookies, rate limiting), while large volumetric attacks can only be stopped upstream, and
they exist because other networks allow spoofing and amplification. Defending well means both
protecting your own servers and not being part of the problem (no open resolvers, source address
validation).

We have worked through all the layers. In the next chapter we return to a concrete topic: how to
protect traffic crossing untrusted networks, comparing the two most widely used tunnels.

**Next in the series:** [09 · IPsec vs WireGuard]({{< relref "post/ipsec-vs-wireguard" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
