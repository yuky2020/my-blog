---
title: "MACsec: encrypting layer 2 link by link with IEEE 802.1AE"
description: "TLS and IPsec protect data end to end, but leave the links between switches exposed. How MACsec (802.1AE) works, why sniffing on a cable or a TAP is trivial, and how to configure it on Linux with ip macsec."
slug: "macsec-layer2-encryption"
date: 2026-11-02T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Linux
    - Attacks
keywords:
    - MACsec
    - 802.1AE
    - MKA
    - layer 2
    - cifratura
    - GCM-AES
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "IEEE 802.1AE — MAC Security (MACsec)"
    description: "Official IEEE 802.1 page for the MAC-level security standard."
    website: https://1.ieee802.org/security/802-1ae/
  - title: "ip-macsec(8) — manuale iproute2"
    description: "Command syntax to create MACsec interfaces and configure transmit and receive SAs on Linux."
    website: https://man7.org/linux/man-pages/man8/ip-macsec.8.html
  - title: "IEEE 802.1X — Port-Based Network Access Control"
    description: "The standard that also defines MKA (MACsec Key Agreement) for key distribution."
    website: https://1.ieee802.org/security/802-1x/
---

## Why it matters

The encryption we usually talk about is end to end: [TLS]({{< relref "post/tls-deep-dive" >}}) between browser and
server, [IPsec or WireGuard]({{< relref "post/ipsec-vs-wireguard" >}}) between sites. But inside a campus or a
datacentre there are links where traffic travels in clear text: the backbone between two switches, the cable
running through a duct, the fibre in a shared building. Anyone with physical access can insert a passive TAP
or a SPAN port on the path and read everything that isn't already encrypted at the application level,
including ARP, DHCP, LLDP, DNS and legacy protocols.

**MACsec** (IEEE 802.1AE) encrypts and authenticates Ethernet frames **hop by hop**, directly on the link. It
doesn't replace TLS or IPsec: it complements them, protecting what sits below layer 3 too and adding
line-rate encryption (it is implemented in hardware in NICs and switch ASICs).

## How it works

MACsec adds two elements to every frame: a **SecTAG** after the MAC addresses and an **ICV**
(Integrity Check Value) at the end. The standard cipher is GCM-AES-128 (or 256), an AEAD cipher that
provides confidentiality and integrity together; MAC addresses stay in clear, the payload is encrypted.

```mermaid
sequenceDiagram
    participant A as Switch A
    participant B as Switch B
    Note over A,B: 802.1X authenticates the peers (EAP) and produces the CAK
    A->>B: MKA hello (EAPOL)
    B->>A: MKA hello, key server elected
    A->>B: SAK distributed, wrapped with the KEK derived from the CAK
    A->>B: Encrypted frames (EtherType 0x88E5)
    B->>A: Encrypted frames (EtherType 0x88E5)
    Note over A,B: Periodic rekey of the SAK before the PN runs out
```

Keys are managed with **MKA** (MACsec Key Agreement, defined in 802.1X): from the master key
(**CAK**, obtained from EAP or preconfigured) you derive the session keys, **SAKs**, which MKA
distributes and rotates. Each traffic direction is a **Secure Association** (SA) with a packet
counter, the *packet number* (PN), used as the GCM nonce and therefore **never reusable** with the same
key. With a 32-bit PN the space runs out after $2^{32}$ frames; at 10 Gb/s with minimum-size frames
($\approx 14{,}88 \cdot 10^6$ packets/s) the time before a mandatory rekey is

$$t_{\max} = \frac{2^{32}}{14{,}88 \cdot 10^{6}\ \text{pkt/s}} \approx 289\ \text{s}$$

That is why MKA renews the SAK well before the threshold, and for fast links there is the **XPN**
extension (802.1AEbw) with a 64-bit PN. The bandwidth cost is fixed: an 8-byte SecTAG (16 with explicit SCI)
plus a 16-byte ICV, so 24-32 bytes per frame, to be accounted for in the MTU.

## The attack

Without MACsec, intercepting a link is almost trivial for anyone with access to the cable. A passive TAP
copies the traffic without altering it; on a host in the middle of the path a transparent Linux bridge is
enough to watch and even modify frames:

```bash
ip link add br0 type bridge
ip link set eth0 master br0 && ip link set eth1 master br0
ip link set br0 up
tcpdump -i br0 -nn -w capture.pcap   # all traffic not encrypted by the application
```

The bridge is invisible to the endpoints (it has no IP) and, unlike an ARP attack, generates no anomalous
traffic for an IDS to notice. On an unprotected link an attacker can also **inject** crafted frames,
for example DHCP replies or BPDUs, as in the attacks on
[STP]({{< relref "post/stp-attacks-bpdu-guard" >}}) or [DHCP]({{< relref "post/dhcp-snooping-dynamic-arp-inspection" >}}).
With MACsec a tampered frame fails the ICV check and is dropped; a captured and resent frame (replay)
fails the PN check.

## The defence

On Linux MACsec is a virtual interface built on top of a physical one. An example with static keys (useful
for the lab; in production the keys come from MKA, for example with `wpa_supplicant`):

```bash {hl_lines=[2,3,5,7]}
# on host A (MAC 52:54:00:aa:00:01), peer B (MAC 52:54:00:bb:00:02)
ip link add link eth0 macsec0 type macsec encrypt on
ip macsec add macsec0 tx sa 0 pn 1 on key 01 0123456789abcdef0123456789abcdef
ip macsec add macsec0 rx port 1 address 52:54:00:bb:00:02
ip macsec add macsec0 rx port 1 address 52:54:00:bb:00:02 sa 0 pn 1 on key 02 fedcba9876543210fedcba9876543210
ip link set macsec0 up
ip addr add 10.10.0.1/24 dev macsec0
```

The highlighted lines are the core: the interface with `encrypt on` (without it MACsec only
authenticates), the transmit SA with its key and the receive SA for the peer. On B you configure the
same keys with the roles swapped. A few operational notes:

- **Static keys don't scale and don't rotate**: use them only for testing; in production 802.1X + MKA. There is also a
  cryptographic risk: if after a reboot the counter restarts from `pn 1` with the same key, the AES-GCM nonces
  repeat and the protection collapses.
- Set `replay protect on window 0` if you want to reject every out-of-order frame, at the cost of
  compatibility with switches that reorder.
- MACsec protects the **single link**: inside the switch the traffic is in clear. To protect a path
  with several hops you need MACsec on every segment, or an overlay such as IPsec/WireGuard.
- Check the state with `ip -s macsec show` and watch the `InPktsNotValid` counters: growing values
  indicate tampered frames or mismatched keys.

## Lab

With two namespaces or two containerlab nodes connected by a `veth`:

1. Configure MACsec with `encrypt on` as above and `ping` between the two `macsec0` IPs.
2. On a third node bridged into the middle of the link, run `tcpdump -i eth0 -nn -X icmp`. What do you see?
3. Change a single character of the RX key on B and try the ping again. Which counter of
   `ip -s macsec show` grows?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>The ping works: the <code>macsec0</code> interface shows normal ICMP traffic at the endpoints.</li>
<li>The node in the middle sees no ICMP packets: <code>tcpdump</code> shows only frames with EtherType
<code>0x88e5</code> and encrypted payload. The <code>icmp</code> filter captures nothing, because the real type
is hidden. Only the MAC addresses remain readable.</li>
<li>With different keys the ICV doesn't match and the frames are dropped: the ping fails and the invalid
packet counters grow (<code>InPktsNotValid</code> / <code>InPktsUnknownSCI</code> depending on the case),
the same effect as a frame tampered with in transit.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

MACsec fills an often ignored gap: protecting the links that end-to-end encryption doesn't see.
It offers confidentiality, integrity and replay protection at line rate, with keys managed by MKA and
tied to 802.1X identity (see [802.1X and NAC]({{< relref "post/nac-8021x" >}})). There are three limits to
remember: it protects one hop at a time, it needs support on both ends and it has to be accounted for in the MTU.
Use it where physical access to the cabling is not under your control.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
