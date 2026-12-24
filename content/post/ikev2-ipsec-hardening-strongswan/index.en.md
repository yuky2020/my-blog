---
title: "IKEv2 and IPsec hardening: PSKs, cookies and proposals with strongSwan"
description: "How an IPsec VPN gets attacked (offline-crackable PSKs, IKEv1 aggressive mode, half-open SA flood, algorithm downgrade) and how to lock down IKEv2 with certificates, cookies, strict proposals and PFS in strongSwan, with lab and solution."
slug: "ikev2-ipsec-hardening-strongswan"
date: 2026-12-17T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - VPN
    - Attacks
    - Hardening
    - Linux
keywords:
    - IKEv2
    - IPsec
    - strongSwan
    - PSK
    - ike-scan
    - perfect forward secrecy
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 7296 — Internet Key Exchange Protocol Version 2 (IKEv2)"
    description: "The IKEv2 standard: message exchange, anti-DoS cookies, authentication."
    website: https://www.rfc-editor.org/rfc/rfc7296
  - title: "RFC 8247 — Algorithm Implementation Requirements and Usage Guidance for IKEv2"
    description: Recommended and deprecated algorithms for IKEv2.
    website: https://www.rfc-editor.org/rfc/rfc8247
  - title: "RFC 8784 — Mixing Preshared Keys in IKEv2 for Post-quantum Security"
    description: How to add a PSK to the key exchange to resist quantum computers.
    website: https://www.rfc-editor.org/rfc/rfc8784
  - title: "strongSwan documentation"
    description: Official documentation for strongSwan and the swanctl.conf format.
    website: https://docs.strongswan.org/docs/latest/
---

## Why it matters

IPsec is still the dominant site-to-site VPN: firewalls, routers and cloud gateways all speak it. The [comparison with WireGuard]({{< relref "post/ipsec-vs-wireguard" >}}) shows that its complexity is the price of flexibility, and flexibility is paid for in attack surface: a great many real configurations use a weak **pre-shared key (PSK)**, obsolete encryption proposals (3DES, DH group 2) or IKEv1 *aggressive mode* for compatibility with old kit.

The IPsec control plane is **IKE** (UDP 500, and 4500 with NAT-T). If IKE gives way, the ESP tunnels are no use: the attacker gets the key or prevents the negotiation. This article looks at IKEv2 (RFC 7296) from the point of view of whoever attacks it and whoever has to configure it properly.

## How it works

IKEv2 establishes two kinds of SA: the IKE SA (protects the negotiation) and the CHILD SAs (ESP, the user traffic). The minimum is four messages:

```mermaid
sequenceDiagram
    participant I as Initiator
    participant R as Responder
    I->>R: IKE_SA_INIT (proposal, KE, Ni)
    Note over R: under load: replies with COOKIE
    R->>I: IKE_SA_INIT (choice, KE, Nr)
    Note over I,R: SKEYSEED from Diffie-Hellman, encrypted channel
    I->>R: IKE_AUTH (ID, AUTH, proposal CHILD_SA)
    R->>I: IKE_AUTH (ID, AUTH, CHILD_SA)
    Note over I,R: ESP up
```

The first two messages are in the clear and serve to choose the algorithms and exchange the Diffie-Hellman values ([key exchange and forward secrecy]({{< relref "post/scambio-chiavi-forward-secrecy" >}})). The `AUTH` payload proves knowledge of the key: a **signature** with a certificate, or a MAC computed with the PSK over the `IKE_SA_INIT` messages.

The weak point of the PSK is mathematical. If `AUTH` is a MAC over the PSK, whoever captures it can try candidate passwords offline. For a random PSK of $L$ characters over an alphabet of $A$ symbols, with a cracker trying $R$ guesses per second, the average time is

$$t \approx \frac{A^{L}}{2R}$$

With $A=62$, $R=10^{10}$ H/s (a small GPU cluster) and $L=8$ you get $t \approx 62^8 / (2\cdot 10^{10}) \approx 1{,}1\cdot 10^{4}$ s, about three hours. With $L=20$ you go past $10^{18}$ years. A human PSK ("Azienda2024!") falls in seconds to a dictionary: the real entropy is far lower than $\log_2 A^L$.

## The attack

**1. IKEv1 aggressive mode.** In IKEv1 aggressive mode the responder immediately replies with the hash that depends on the PSK, without the initiator having authenticated: anyone can harvest the hash. `ike-scan` automates it:

```bash
# find IKE gateways and supported modes
ike-scan -M 203.0.113.1

# aggressive mode with a candidate group ID, saves the hash for cracking
ike-scan --aggressive --id=vpn-clients --pskcrack=hash.txt 203.0.113.1

# offline cracking
psk-crack -d /usr/share/wordlists/rockyou.txt hash.txt
```

**2. Rogue responder with IKEv2.** In IKEv2 the responder reveals nothing before the initiator sends its own `AUTH`. But an attacker who hijacks the traffic (rogue AP, [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}), DNS) and poses as the gateway receives an `AUTH` computed with the PSK and can crack it offline. With **certificates** this scenario doesn't exist: a signature can't be attacked with a dictionary.

**3. Half-open SA flood.** Every `IKE_SA_INIT` with a spoofed IP makes the gateway allocate state and do an expensive Diffie-Hellman computation: same logic as a [SYN flood]({{< relref "post/syn-flood-syn-cookies" >}}). You can check it with `scapy`:

```python
from scapy.all import *
pkt = IP(src=RandIP(), dst="203.0.113.1")/UDP(sport=500, dport=500)/Raw(
    load=open("ike_sa_init.bin", "rb").read())   # captured IKE_SA_INIT
send(pkt, loop=1, inter=0.001)
```

**4. Algorithm downgrade.** If the gateway accepts weak proposals (DH group 2, 3DES, SHA-1, `null` encryption), an active attacker can push towards the least secure one. You check it with `ike-scan --trans=...` trying the combinations.

## The defence

**1. Certificates instead of a PSK**, issued by an [internal CA]({{< relref "post/internal-pki-acme-step-ca" >}}); if a PSK is unavoidable, at least 20+ random characters and a different PSK for each peer.

**2. Strict proposals and PFS.** Allow a single modern set (RFC 8247) and enforce Perfect Forward Secrecy on the CHILD SAs too, so that compromising one key doesn't open up past traffic. To resist a future quantum attacker, see [post-quantum cryptography]({{< relref "post/crittografia-post-quantum" >}}) and RFC 8784.

```text {hl_lines=[4,5,9,10,13]}
# /etc/swanctl/swanctl.conf (strongSwan)
connections {
  site-a {
    version = 2
    proposals = aes256gcm16-prfsha384-x25519
    local_addrs = 203.0.113.1
    remote_addrs = 198.51.100.7
    dpd_delay = 30s
    local  { auth = pubkey; certs = gw-a.pem }
    remote { auth = pubkey; id = "C=IT, O=Example, CN=gw-b" }
    children {
      net {
        esp_proposals = aes256gcm16-x25519
        local_ts  = 10.1.0.0/16
        remote_ts = 10.2.0.0/16
        start_action = start
        dpd_action = restart
      }
    }
  }
}
```

**3. Anti-DoS cookies.** strongSwan replies with a `COOKIE` (RFC 7296 §2.6) when half-open SAs exceed a threshold: no state is allocated until the initiator proves it receives the packets. You tune it in `strongswan.conf`:

```text {hl_lines=[3,4]}
charon {
  dos_protection = yes
  cookie_threshold = 10
  block_threshold = 5
  init_limit_half_open = 1000
}
```

**4. Network filter.** UDP 500/4500 and the ESP protocol (50) should be open only to known peers, with a rate limit on the rest ([rate limiting]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}})):

```bash
nft add rule inet filter input ip saddr @vpn_peers udp dport { 500, 4500 } accept
nft add rule inet filter input ip saddr @vpn_peers ip protocol esp accept
nft add rule inet filter input udp dport { 500, 4500 } limit rate 10/second accept
```

**5. Avoid IKEv1 and aggressive mode**: `version = 2` and disable IKEv1 on gateways where possible; an unstable tunnel to debug doesn't justify a PSK in aggressive mode.

## Lab

Goal: check what a test strongSwan gateway exposes. In [containerlab]({{< relref "post/network-security-roadmap" >}}) create `gw`, `peer` and `attacker` and load the configuration above with a PSK of `pass1234`.

1. From `attacker` run `ike-scan -M gw`: which transforms does it see?
2. Reconfigure the gateway with `auth = psk` and try to capture the `AUTH` against a fake responder: how long does a dictionary take to find the key?
3. How long would a brute force on a random 10-character alphanumeric PSK take at $10^{10}$ H/s?

{{< rawhtml >}}
<details>
<summary>Solution</summary>

<p>(1) None: <code>ike-scan</code> speaks IKEv1, and with <code>version = 2</code> the gateway doesn't complete the handshake (at most it replies with an error notification). The experimental <code>--ikev2</code> option proposes old algorithms and receives <code>NO_PROPOSAL_CHOSEN</code>. A gateway that still accepted IKEv1 would instead show the chosen transform, for example 3DES/SHA-1.</p>
<p>(2) <code>pass1234</code> is in any wordlist: cracking takes seconds. By moving to certificates (<code>auth = pubkey</code>) there is no secret left to attack offline.</p>
<p>(3) $t \approx 62^{10} / (2\cdot 10^{10}) \approx 4{,}2\cdot 10^{7}$ s, about 1.3 years on average: acceptable, but with $L=20$ the problem disappears. The PSK must still be random and not a word.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A secure IPsec VPN is mostly a matter of choices, not exotic algorithms: IKEv2, certificates, a single modern proposal with PFS, cookies on and UDP 500/4500 open only to peers. The PSK is the first weak link to remove; for lightweight unencrypted tunnels such as [GRE and IP-in-IP]({{< relref "post/gre-ipip-tunnel-security" >}}), IPsec remains the standard protection.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
