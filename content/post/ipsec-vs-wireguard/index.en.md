---
title: "IPsec versus WireGuard"
description: "Two ways of building an encrypted tunnel: the IPsec suite, powerful and complex, and WireGuard, minimal and fast. How they work, how they differ and when to choose one or the other."
slug: "ipsec-vs-wireguard"
date: 2026-09-22T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - VPN
    - TLS
keywords:
    - IPsec
    - WireGuard
    - VPN site-to-site
    - tunnel cifrato
image: "cover-en.jpg"
toc: true
links:
  - title: "WireGuard — whitepaper"
    description: "The original WireGuard paper, short and readable."
    website: https://www.wireguard.com/papers/wireguard.pdf
  - title: "RFC 4301 — Security Architecture for IP (IPsec)"
    description: "The IPsec architecture."
    website: https://www.rfc-editor.org/rfc/rfc4301
  - title: "RFC 7296 — IKEv2"
    description: "The IPsec key negotiation protocol."
    website: https://www.rfc-editor.org/rfc/rfc7296
---

## Why it matters

In the [TLS chapter]({{< relref "post/tls-deep-dive" >}}) we encrypted a single connection.
A VPN goes one step further: it encrypts **all** IP traffic between two points, creating a tunnel
across an untrusted network. It is used to connect two sites (site-to-site) or to let a remote
worker into the LAN, threat T6 of the
[threat model]({{< relref "post/threat-modeling-networks" >}}), which also required tracking who
connects.

The two dominant technologies are at opposite ends philosophically: IPsec is a complete suite,
configurable to excess; WireGuard is some fifty lines of concepts. We have already seen
[WireGuard in practice]({{< relref "post/wireguard-vpn" >}}); here we compare it with IPsec to
understand when to choose what.

## IPsec: a suite, not a protocol

IPsec is not one protocol but a set. It has two modes and two protection protocols, and a
separate key negotiation:

```mermaid
flowchart TD
    IPsec --> IKE["IKEv2<br/>negotiates keys and the SA"]
    IPsec --> ESP["ESP<br/>encrypts and authenticates packets"]
    IPsec --> Modes["Modes"]
    Modes --> Tunnel["Tunnel<br/>encapsulates the whole IP packet<br/>(site-to-site)"]
    Modes --> Transport["Transport<br/>protects only the payload<br/>(host-to-host)"]
```

- **IKEv2** establishes the Security Association (SA): the two parties authenticate (with pre-shared
  keys or certificates) and agree on keys and algorithms, with forward secrecy.
- **ESP** is what actually protects the packets: it encrypts and authenticates them.
- In **tunnel mode** the whole original IP packet is encapsulated in a new one: that is the mode
  used to connect two networks.

IPsec's strength is its universality: routers, firewalls and operating systems from every vendor
speak it, and it is the standard for enterprise interconnections. Its weakness is complexity: dozens of
parameters that have to match on both sides, and a failed negotiation that is hard to
diagnose.

## WireGuard: do less, better

WireGuard starts from the opposite idea: no algorithm negotiation, no options. It uses a fixed
set of modern cryptographic primitives (Curve25519, ChaCha20-Poly1305, BLAKE2s). If one of these
weakens some day, you change protocol version, you don't negotiate.

Authentication is dead simple: each peer has a key pair, like SSH. They know each other by
**public key**. The configuration of one side fits in a few lines:

```ini {hl_lines=[2,7]}
[Interface]
PrivateKey = <chiave privata locale>          # my identity
Address    = 10.9.0.1/24
ListenPort = 51820

[Peer]
PublicKey  = <chiave pubblica del peer>        # who I trust
AllowedIPs = 10.9.0.2/32                        # which IPs I accept/route from this peer
Endpoint   = peer.esempio.it:51820
```

The two highlighted lines are the heart of the model: **my private key** defines who I am,
**the peer's public key** defines who I trust. `AllowedIPs` does double duty: it is both a
routing rule (which IPs I send into the tunnel) and a security rule (which IPs I accept from that peer,
a form of cryptokey routing).

```bash
wg-quick up wg0          # brings up the tunnel
wg show                  # status: handshake, bytes transferred, last contact
```

A detail that matters for security: WireGuard is **silent**. It does not answer anyone who doesn't
present a valid key, so from outside the port looks closed. An attacker running a
scan finds nothing to latch onto.

## The comparison

| | IPsec | WireGuard |
|---|---|---|
| Nature | configurable suite | minimal protocol, fixed options |
| Lines of code (kernel) | ~tens of thousands | ~4,000 |
| Negotiation | IKEv2, many parameters | none: fixed primitives |
| Authentication | PSK or certificates (PKI) | key pairs, SSH style |
| Interoperability | universal (enterprise standard) | excellent between WireGuard systems |
| Performance | good | generally better, less overhead |
| NAT traversal | may require NAT-T | native, with keepalive |
| Troubleshooting | often complex | `wg show` tells almost everything |

## When to choose what

- **WireGuard** for road warriors, server-to-server links, labs, any case where you
  control both sides. Simpler means fewer configuration mistakes, and the small
  code surface is a security advantage in itself.
- **IPsec** when you need to interoperate with gear that only speaks IPsec (many enterprise firewalls
  and routers), or where policy and audit require certificates and negotiable algorithms.

WireGuard's simplicity is not a security shortcut: it is a design choice. Less code and
fewer options mean less surface for bugs and fewer ways to misconfigure it. But IPsec remains
irreplaceable where the other end is not yours.

## Tracking who connects (threat T6)

The threat model asked for VPN accesses to be logged. With WireGuard, `wg show` exposes for each
peer the last handshake and bytes transferred; exporting this data (or the kernel logs) to a
central system gives you the required traceability. With IPsec, IKEv2 logs the negotiated SAs.
In both cases the point is to **forward** that data to a centralised log, not just leave it
on the gateway.

## Lab

In the containerlab lab, two nodes simulating two sites separated by an "untrusted" network:

1. Generate the WireGuard key pairs (`wg genkey | tee priv | wg pubkey`).
2. Configure both sides and bring up the tunnel with `wg-quick`.
3. From one side, `ping` the other's internal IP and capture the traffic on the intermediate network:
   it must be unreadable (encrypted UDP).
4. `wg show`: look at the handshake and the counters.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why does WireGuard use UDP and not TCP?</summary>
<p>Because encapsulating TCP traffic inside a TCP tunnel creates the "TCP meltdown" problem: two
nested congestion controls and two nested retransmission mechanisms fighting each other, with performance that
collapses when the network loses packets. UDP has no congestion control or retransmission, so
the inner TCP handles its own end-to-end error recovery, as if the tunnel weren't there.
For the same reason most VPNs avoid TCP: IPsec uses ESP, which is an IP protocol of its own
(number 50), and encapsulates it in UDP 4500 only when there is a NAT in the middle.</p>
</details>
{{< /rawhtml >}}

## Conclusion

IPsec and WireGuard solve the same problem with opposite philosophies: universal configurability
versus minimalism. There is no absolute winner: WireGuard where you control both ends,
IPsec where you have to talk to the rest of the world. In both cases, a tunnel is only as secure as
the management of its keys and the tracking of who uses it.

We have been building defences for nine chapters. In the next one we put it all to the test from the side of the
investigator: analysing a packet capture and finding, inside the traffic, the attacks we
studied.

**Next in the series:** [10 · Packet analysis with Wireshark]({{< relref "post/packet-analysis-wireshark" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
