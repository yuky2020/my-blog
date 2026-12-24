---
title: "Encrypted Client Hello: hiding the site name inside TLS"
description: "Even with TLS 1.3 the SNI field travels in cleartext and tells anyone on the path which site you are visiting. Encrypted Client Hello (ECH) encrypts the whole ClientHello: how it works with HPKE and DNS HTTPS records, what changes for firewalls and IDS and how to configure it."
slug: "encrypted-client-hello"
date: 2026-10-10T09:00:00+02:00
lastmod: 2026-10-10T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - DNS Security
keywords:
    - Encrypted Client Hello
    - ECH
    - SNI
    - HPKE
    - SVCB
    - TLS 1.3
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 9849 — TLS Encrypted Client Hello"
    description: "The ECH specification: ClientHelloInner/Outer, HPKE and retry."
    website: https://www.rfc-editor.org/rfc/rfc9849
  - title: "RFC 9848 — Bootstrapping TLS Encrypted ClientHello with DNS Service Bindings"
    description: "How the server publishes the ECHConfig in DNS SVCB/HTTPS records."
    website: https://www.rfc-editor.org/rfc/rfc9848
  - title: "RFC 9460 — Service Binding and Parameter Specification via the DNS"
    description: "The SVCB and HTTPS records that carry the service parameters."
    website: https://www.rfc-editor.org/rfc/rfc9460
  - title: "RFC 9180 — Hybrid Public Key Encryption"
    description: "The public-key encryption scheme used by ECH."
    website: https://www.rfc-editor.org/rfc/rfc9180
---

## Why it matters

In the [chapter on TLS]({{< relref "post/tls-deep-dive" >}}) we saw that TLS 1.3 encrypts almost all of the
handshake. Almost. The **ClientHello** still travels in cleartext, and it contains the **SNI** extension
(Server Name Indication): the name of the site the client wants to reach. The server needs it to pick
the right certificate when it hosts thousands of domains on the same IP, but for anyone on the path
(ISP, public Wi-Fi, corporate firewall, an attacker) it is a readable label: `clinica-xyz.example`,
even though the content is encrypted.

[DoH and DoT]({{< relref "post/dns-security-dnssec-doh" >}}) hide the DNS query too, but SNI
repeats the same information a moment later. **Encrypted Client Hello (ECH)**, standardised
in RFC 9849, closes this hole by encrypting the whole ClientHello.

## How it works

The server publishes an **ECHConfig**: an HPKE public key (RFC 9180) and a `public_name`, the name
of the "front" (the *client-facing server*). The client gets it from DNS, in the `HTTPS` record
(RFC 9848 on top of RFC 9460), then builds two messages:

- **ClientHelloOuter**: in cleartext, with SNI = `public_name` (for example `cdn.example`);
- **ClientHelloInner**: the real one, with the actual SNI, encrypted with HPKE and wrapped in the
  `encrypted_client_hello` extension of the Outer.

```mermaid
sequenceDiagram
    participant C as Client
    participant D as DNS
    participant F as Client-facing server
    participant B as Backend (real site)
    C->>D: HTTPS record query for sito.example
    D-->>C: ech=ECHConfig (HPKE key, public_name)
    C->>F: ClientHelloOuter (SNI cdn.example) + encrypted Inner
    F->>F: decrypts with the HPKE private key
    F->>B: forwards ClientHelloInner (SNI sito.example)
    B-->>C: ServerHello, certificate of sito.example (encrypted)
```

To an observer, the connection looks like it is headed to `cdn.example`. The encryption key is derived
with an elliptic-curve KEM (typically X25519): if $sk_S$ is the server's private key and $pk_S$
the public one, the client generates an ephemeral pair $(sk_E, pk_E)$ and both get the same secret

$$
Z = \text{DH}(sk_E, pk_S) = \text{DH}(sk_S, pk_E)
$$

from which HPKE derives the AEAD key and nonce to encrypt the Inner. The anonymity set is the set of sites
behind the same client-facing server: the bigger it is, the more ECH protects.

## The attack (and what an observer sees)

Without ECH, monitoring SNI is trivial. A passive sensor reads it without decrypting anything:

```bash
# list the names requested in cleartext in the ClientHellos
tshark -r capture.pcap -Y 'tls.handshake.type == 1' \
  -T fields -e ip.dst -e tls.handshake.extensions_server_name | sort | uniq -c | sort -rn
```

It is the same data that many censorship filters and corporate web filters rely on: blocking a site
means dropping the packets with that SNI. With ECH the command returns only the `public_name`.

The flip side holds too: ECH **is not magic**. The destination IP address stays visible (if the site
is not behind a shared CDN, the IP identifies it anyway), as do packet sizes and timing
(traffic analysis), and the DNS query if it is not encrypted: ECH only makes sense together with DoH/DoT. Also, if
DNS can be tampered with, an attacker can strip the `ech` parameter and force a cleartext handshake:
you need DNSSEC or a trusted resolver.

To check what a domain publishes:

```bash
# the ech= parameter appears in the HTTPS record (type 65)
dig +short HTTPS crypto.cloudflare.com
# 1 . alpn=h3,h2 ipv4hint=... ech=AEX+DQBB...
```

## The defence

Whoever runs a server can publish ECH; whoever runs a network has to understand what they lose. On the server side,
for example with a front end that supports ECH (OpenSSL 4.0 has support for it; nginx and Apache depend
on the build), you generate the key and publish the record:

```bash {hl_lines=[2,5]}
# generate the ECHConfig (PEM format) for the public_name
openssl ech -public_name cdn.example -out sito.ech

# DNS record: enable ALPN h2/h3 and publish the config in base64
sito.example. 300 IN HTTPS 1 . alpn="h2,h3" ech="AEX+DQBB..."
```

Line 2 creates the key pair and the ECHConfig, line 5 the `HTTPS` record with the `ech` parameter that
browsers look for. Rotating the key periodically and keeping two versions active ($N$ and $N-1$) avoids
errors during rotation: if the key is wrong the server replies with `retry_configs` and the
client retries with the right one.

On the corporate network side, SNI-based controls stop working. There are three options: enforce
an **internal DNS resolver** policy that filters the `HTTPS` record (and so disables ECH
for domains that are not approved), use a **TLS inspection proxy** with a corporate CA (which terminates the session,
see [microsegmentation]({{< relref "post/network-microsegmentation" >}}) for the perimeter), or
move the control onto the **identity** of the device rather than the site name, as
[Zero Trust]({{< relref "post/zero-trust-architecture" >}}) proposes. Network detectors such as
[Suricata]({{< relref "post/ids-ips-suricata" >}}) lose the `tls.sni` rule: you make up for it with DNS
logging and JA4 fingerprinting.

## Lab

Goal: see with Wireshark the difference between a handshake with and without ECH.

1. Capture traffic to a site without ECH and read the SNI with `tshark`.
2. With Firefox (`network.dns.echconfig.enabled` and DoH on) visit a site that supports ECH: which
   name do you see in the ClientHello?
3. Why does ECH not protect you if the destination IP belongs to a single site?
4. What happens if a middlebox removes the `ech` parameter from the DNS record?

{{< rawhtml >}}
<details><summary>Solution</summary>

<ol>
<li>The <code>tls.handshake.extensions_server_name</code> filter shows the site name in cleartext.</li>
<li>You only see the <code>public_name</code> of the client-facing server (for example the CDN's), plus the <code>encrypted_client_hello</code> extension: the real name is inside the HPKE payload.</li>
<li>The anonymity set is 1: the IP address already identifies the site, so encrypting SNI adds no confidentiality. ECH is worth something when many domains share the same front end.</li>
<li>The client does not know the ECHConfig and does a classic handshake with cleartext SNI (downgrade). That's why you need an authenticated DNS channel (DNSSEC, DoH to a trusted resolver); if the client already has a config and the server rejects it, it gets <code>retry_configs</code> and carries on safely.</li>
</ol>

</details>
{{< /rawhtml >}}

## Conclusion

ECH removes from the ClientHello the last big piece of cleartext information, but it moves the problem:
privacy improves for the user, while whoever defends a network loses a simple signal and has to
rebuild visibility from DNS, identity and behaviour. As always in TLS, security lies in
the whole: ECH, DoH, DNSSEC and [verifiable certificates]({{< relref "post/certificate-transparency" >}})
work better together than alone.

**Next in the series:** the internal PKI for private services · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
