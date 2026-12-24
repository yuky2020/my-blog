---
title: "DANE and TLSA: anchoring TLS certificates to DNS with DNSSEC"
description: "Trust in TLS certificates relies on ~150 CAs, any one of which can issue for your domain. DANE moves the trust anchor into DNSSEC-signed DNS: how TLSA records work, how a client verifies them, and how to protect mail with Postfix."
slug: "dane-tlsa-dnssec"
date: 2026-10-22T09:00:00+02:00
lastmod: 2026-10-22T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - DNS Security
    - TLS
    - Hardening
    - Linux
keywords:
    - DANE
    - TLSA
    - DNSSEC
    - certificate pinning
    - Postfix
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 6698 - The DNS-Based Authentication of Named Entities (DANE)"
    description: "The DANE and TLSA record specification, including format and fields."
    website: https://www.rfc-editor.org/rfc/rfc6698
  - title: "RFC 7671 - DANE: Operational Considerations"
    description: "Operational guide to DANE, including certificate rotation with multiple TLSA records."
    website: https://www.rfc-editor.org/rfc/rfc7671
  - title: "RFC 7672 - SMTP Security via Opportunistic DANE TLS"
    description: "How SMTP uses DANE to authenticate the destination server without relying on public CAs."
    website: https://www.rfc-editor.org/rfc/rfc7672
  - title: "DNSSEC - dnssec-tools / IANA documentation"
    description: "Overview of how the DNSSEC signature chain that DANE relies on works."
    website: https://www.iana.org/dnssec
---

## Why it matters

The classic TLS trust model is "all browsers and operating systems accept around 150 Certificate
Authorities, and each one can issue a valid certificate for *any* domain". It only takes one CA being
compromised, coerced by a government, or simply making a validation mistake (which has happened more
than once, from DigiNotar in 2011 to several smaller incidents recorded in
[Certificate Transparency]({{< relref "post/certificate-transparency" >}}) logs) for an attacker to
get an illegitimate certificate for your name. Certificate Transparency helps you *find out afterward*,
but it does not stop a client from accepting that certificate in the meantime.

DANE (RFC 6698) tackles the problem from another angle: it publishes the trust anchor directly in DNS
as a `TLSA` record, and protects that record with [DNSSEC](https://www.iana.org/dnssec). Whoever
controls the DNSSEC signatures for your zone (you) decides which certificates are legitimate for your
name, regardless of how many CAs exist in the world.

## How it works

A `TLSA` record lives under a special name encoding port and protocol, in the form
`_porta._protocollo.host`. For HTTPS on `www.example.com`:

```
_443._tcp.www.example.com. IN TLSA 3 1 1 d2abde240d7cd3ee6b4b28c54df034b9...
```

Four fields follow the record type:

- **Usage** (0-3): `0`/`1` also validate through the public PKI (CA constraint / classic certificate
  pinning), while `2`/`3` ignore CAs and trust only DNS (`3` is the most common: *DANE-EE*, direct
  pinning of the end-entity certificate key).
- **Selector** (0-1): `0` pins the entire certificate, `1` pins only its public key
  (SubjectPublicKeyInfo), which is useful because the key can stay the same across a certificate
  renewal.
- **Matching type** (0-2): `0` raw data, `1` SHA-256, `2` SHA-512 of the selected field.
- **Certificate association data**: the hash (or raw data) to compare against what the server
  presents during TLS.

A DANE-aware client performs two independent checks:

```mermaid
sequenceDiagram
    participant C as Client
    participant R as DNSSEC Resolver
    participant S as TLS Server
    C->>R: TLSA _443._tcp.www.example.com?
    R-->>C: TLSA record + valid RRSIG signatures
    C->>S: TLS handshake
    S-->>C: presented certificate
    Note over C: compute hash(selector) of received certificate
    alt hash matches TLSA and DNSSEC chain is valid
        C->>C: trusted connection
    else hash differs or DNSSEC is invalid
        C->>C: reject connection
    end
```

Without DNSSEC the mechanism is worthless: an on-path attacker could forge both the certificate and
the TLSA record. That is why DANE is, in practice, an application of DNSSEC rather than an alternative
to it.

## The catch: where DANE falls short

DANE is not an "attack" you demonstrate with an exploit: it is a defense mechanism, and its weak spot
is operational, not an exploitable bug. The main issue is client-side adoption: no major browser
(Chrome, Firefox, Safari) checks TLSA for HTTPS, by design. After years of public debate, Chrome and
Firefox maintainers judged DNSSEC too fragile to serve as a sole trust factor at global scale. DANE
for HTTPS therefore remains a check that only dedicated tools (`openssl`, `kdig`, libraries like
`getdns`) actually verify.

Where DANE is widely deployed in practice is SMTP (RFC 7672): many major mail providers (including
several `.de` and `.nl` operators, as well as Mailbox.org and Posteo) publish TLSA records for their
MX hosts and, when a sender supports it, refuse cleartext delivery or delivery to a server presenting
a different certificate than the pinned one. That mitigates the downgrade attack that opportunistic
SMTP (`STARTTLS` without verification) is otherwise open to, where an on-path attacker can simply
strip the `STARTTLS` advertisement in transit.

To check whether an MX publishes TLSA, with no exploit needed, just query DNS:

```bash
# Mail server TLSA record, and verify the zone is signed (requires a DNSSEC-validating resolver)
kdig +dnssec TLSA _25._tcp.mx1.example.com
```

## The defense (or: how to turn it on)

**1. Sign the zone with DNSSEC.** An absolute prerequisite; without this step TLSA records are
useless and actually create a false sense of security. Most DNS hosts (Cloudflare, Route 53,
PowerDNS, BIND with `dnssec-policy`) enable it with a single command or checkbox.

**2. Generate and publish the TLSA record.** With OpenSSL, for the end-entity certificate used by an
MX:

```bash
openssl x509 -in /etc/ssl/certs/mail.crt -noout -pubkey \
  | openssl pkey -pubin -outform DER \
  | openssl dgst -sha256 -hex | awk '{print $2}'
# paste the resulting hash into:
# _25._tcp.mail.example.com. IN TLSA 3 1 1 <hash>
```

Using *selector 1* (public key, not the full certificate) and publishing **two** TLSA records (one
for the current key and one for the next renewal) prevents a service outage in the window between
certificate renewal and propagation of the new TLSA record (RFC 7671 covers this explicitly).

**3. Enable DANE verification in Postfix**, for outbound mail to domains that publish it:

```postfix {hl_lines=[2,3,5]}
# /etc/postfix/main.cf
smtp_dns_support_level = dnssec
smtp_tls_security_level = dane
smtp_tls_CAfile =
smtpd_tls_security_level = may
smtp_tls_loglevel = 1
```

The highlighted lines: `smtp_dns_support_level = dnssec` requires DNS responses used for TLS to be
DNSSEC-validated (otherwise Postfix never elevates the security level to `dane`);
`smtp_tls_security_level = dane` tells Postfix to look up a TLSA record for the recipient and, if one
is found, authenticate *only* through it (bypassing the public PKI). If the destination domain does
not publish TLSA, Postfix still falls back to opportunistic TLS, so turning it on does not break
delivery to domains that do not support DANE.

You can check the result in the logs with `postconf -n` plus `grep dane /var/log/mail.log`, or by
sending a test with `swaks --tls ... -s mx.example.com`.

## Lab

Goal: manually generate the TLSA record for a local certificate and verify it with `openssl`,
simulating what a DANE client would do.

1. Generate a self-signed test certificate:
   ```bash
   openssl req -x509 -newkey rsa:2048 -nodes -keyout test.key -out test.crt \
     -days 30 -subj "/CN=test.example.com"
   ```
2. Compute the SHA-256 hash of its public key (selector 1, matching type 1):
   ```bash
   openssl x509 -in test.crt -noout -pubkey | openssl pkey -pubin -outform DER \
     | openssl dgst -sha256 -hex
   ```
3. Start a TLS listener with that certificate:
   ```bash
   openssl s_server -accept 8443 -cert test.crt -key test.key -www
   ```
4. From another terminal, connect and retrieve the certificate actually presented, then compare its
   hash with the one computed in step 2: if they match, a DANE client with that TLSA record would
   accept the connection.

Question: conceptually, what happens if you renew the certificate (new key) without updating the TLSA
record before DNS propagates? And why does publishing *two* TLSA records solve the problem?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>As long as DNS is still serving the old TLSA record while the server is already presenting the new
certificate, the hash computed by the client no longer matches the published one: every DANE-aware
client rejects the connection, even if the certificate is completely valid under the public PKI. It
is a self-inflicted outage, not an attack. Publishing <em>two</em> TLSA records ahead of time (one
for the current key and one for the key that will be used after the next renewal) eliminates the
breakage window: whichever of the two certificates the server presents, one of the two TLSA records
always matches. RFC 7671 explicitly recommends this "overlapping rotation" pattern for anyone who
automates certificate renewals (for example with Let's Encrypt via ACME) and wants to run DANE in
production.</p>
</details>
{{< /rawhtml >}}

## Conclusion

DANE does not replace the public PKI or Certificate Transparency: it complements them, shifting the
final trust anchor from "any one of 150 CAs" to "whoever controls the zone's DNSSEC signatures". The
price is a heavy prerequisite (DNSSEC configured and maintained properly) and near-zero client
adoption for HTTPS. For SMTP, though, where TLS is often merely opportunistic and therefore easy for
an on-path attacker to downgrade, DANE is currently one of the few tools that makes such a downgrade
detectable and, for senders that enforce it, blocked.

**Related articles:** [Certificate Transparency]({{< relref "post/certificate-transparency" >}}) ·
[TLS in depth]({{< relref "post/tls-deep-dive" >}}) ·
[DNS tunneling detection]({{< relref "post/dns-tunneling-detection" >}})
