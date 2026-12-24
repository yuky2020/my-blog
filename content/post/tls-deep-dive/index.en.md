---
title: "TLS 1.3 in depth"
description: "How two strangers agree on a secret key in front of an attacker who hears everything. The TLS 1.3 handshake, the certificate chain and why 1-RTT and forward secrecy change the rules."
slug: "tls-deep-dive"
date: 2026-09-01T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Hardening
keywords:
    - TLS 1.3
    - handshake TLS
    - forward secrecy
    - ECDHE
    - PKI
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 8446 — TLS 1.3"
    description: "The TLS 1.3 standard, the current version of the protocol."
    website: https://www.rfc-editor.org/rfc/rfc8446
  - title: "The Illustrated TLS 1.3 Connection"
    description: "A real TLS 1.3 handshake, byte by byte, with commentary."
    website: https://tls13.xargs.org/
  - title: "SSL Labs Server Test"
    description: "Analyses the TLS configuration of a public server and grades it."
    website: https://www.ssllabs.com/ssltest/
---

## Why it matters

All the attacks in the previous chapters (ARP spoofing, rogue DHCP, man in the middle) share the
same weak point as a target: cleartext traffic. TLS is the answer. It solves a problem
that looks impossible: two machines that have never talked to each other must agree on a secret
key, while an attacker records every byte they exchange. And they must also be sure they are
talking to who they think, not to the man in the middle.

TLS 1.3 (RFC 8446, 2018) cleaned up twenty years of weaknesses. Let's see how it works.

## The key exchange problem

Symmetric encryption is fast but requires a shared key. How do you agree on it over a channel
the attacker is listening to? The answer is the **Diffie-Hellman** exchange, in TLS 1.3 in the
elliptic curve variant (**ECDHE**).

The idea, simplified: client and server each pick a private secret ($a$ and $b$) and
exchange a derived public value. Thanks to the mathematical property of the exchange, both
compute the same shared secret $S$ without ever transmitting it:

$$
S = g^{ab} \bmod p
$$

The attacker sees $g^a$ and $g^b$ go by, but to derive $S$ they would have to solve the discrete
logarithm problem, computationally prohibitive with the parameters used. The key never travels
on the wire: it is **computed** at both ends.

## The TLS 1.3 handshake

The most visible novelty of TLS 1.3 is speed: the handshake completes in **a single round trip**
(1-RTT), against the two of TLS 1.2. The client takes a guess at the parameters already in the first message.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: ClientHello (versions, ciphers, key_share g^a)
    Note over S: picks the parameters, computes S = (g^a)^b
    S->>C: ServerHello (key_share g^b)
    S->>C: {Certificate, CertificateVerify, Finished} (already encrypted)
    Note over C: computes S = (g^b)^a, verifies the certificate
    C->>S: {Finished} (encrypted)
    Note over C,S: encrypted channel established in 1-RTT
```

Right after the `ServerHello` **everything is already encrypted**, including the server certificate. In TLS 1.2 the
certificate travelled in cleartext.

## Authentication: the certificate chain

The ECDHE exchange protects against eavesdropping, but not against the man in the middle: an attacker could do
their own exchange with the client while pretending to be the server. You need **authentication**, and PKI provides it.

The server presents a **certificate** that binds its domain name to a public key,
signed by a **Certificate Authority (CA)**. The client verifies the signature walking up the chain
to a root CA it already trusts (they come preinstalled in the system).

```mermaid
flowchart TD
    Root["Root CA<br/>(preinstalled, trusted)"] -->|signs| Inter["Intermediate CA"]
    Inter -->|signs| Leaf["Server certificate<br/>esempio.it"]
    Leaf -.verified by.-> Client
```

In `CertificateVerify` the server signs the handshake with the private key matching the
certificate: it proves it holds the key, not just that it can show the certificate. A man in the middle
does not have that private key, so they cannot produce that signature.

## Two properties that matter

**Forward secrecy.** In TLS 1.3 every connection uses an **ephemeral** ECDHE pair, new each
time and deleted afterwards. If an attacker records the encrypted traffic today and a year from now steals the
server's private key, they can **not** decrypt that traffic: the session key was not derived
from the server's, and it is gone. TLS 1.2 allowed this only with the right ciphers; 1.3 makes it
mandatory.

**No weak ciphers.** TLS 1.3 removed from negotiation RC4, 3DES, CBC mode, MD5, static RSA key
exchange and renegotiation. Many historical attacks (BEAST, POODLE, downgrade) exploited precisely
those options: removing them from the protocol closes them by construction.

## Seeing it in the lab

With `openssl` you can inspect a real handshake:

```bash
# full handshake with a server, with details
openssl s_client -connect esempio.it:443 -tls1_3

# look at the certificate and its chain
openssl s_client -connect esempio.it:443 -showcerts </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

In the containerlab lab you can generate a test CA, issue a certificate for an internal server
and watch the chain verification, without touching the internet.

## The server-side configuration

```nginx {hl_lines=[2,3]}
# only TLS 1.2 and 1.3; no old versions
ssl_protocols TLSv1.2 TLSv1.3;
ssl_prefer_server_ciphers off;         # in 1.3 the cipher list is already safe
ssl_session_tickets off;               # tickets can weaken forward secrecy
```

The two highlighted lines are the minimum: disable obsolete versions and leave the choice of
ciphers to TLS 1.3, since they are all already strong.

## Lab

1. In the lab, create a test CA (`openssl req -x509 ...`) and issue a certificate for an
   internal server.
2. Start a TLS 1.3 server (`openssl s_server`) and connect with `openssl s_client`.
3. Observe which `key_share` and cipher the handshake ends up with.
4. Try forcing `-tls1_1`: the server must refuse. (On recent systems the client itself may already refuse: in that case the
   test says nothing about the server.)

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if everything is encrypted, is the IDS from chapter 05 still any use?</summary>
<p>Yes, but it sees less. With TLS, a passive IDS does not read the HTTP content: it sees only metadata:
IP addresses, packet sizes and timing, and the server name in the SNI extension (in cleartext
even in TLS 1.3, unless ECH is used). It can still spot patterns (scans, malware beaconing, destinations
known to be malicious), but not the payload. To inspect the encrypted content you would need
TLS decryption (a proxy that terminates and re-originates the connection), which however breaks end-to-end
forward secrecy and introduces a point where the traffic is in cleartext again. It is a serious
security trade-off, not a feature to switch on lightly.</p>
</details>
{{< /rawhtml >}}

## Conclusion

TLS 1.3 solves two distinct problems with two distinct mechanisms: ECDHE for secrecy
(nobody listens), PKI for authentication (you talk to who you think). Mandatory forward
secrecy and the removal of weak ciphers close by construction the attacks that
plagued earlier versions.

TLS protects the _transport_. But even before opening a connection, the client needs to know
which IP `esempio.it` has: it asks DNS. And DNS, by default, is in cleartext and
unauthenticated: the next target.

**Next in the series:** [07 · DNS security: DNSSEC and DoH]({{< relref "post/dns-security-dnssec-doh" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
