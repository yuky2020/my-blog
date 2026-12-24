---
title: "Certificate revocation: CRL, OCSP stapling, and Must-Staple"
description: "What happens when a TLS private key is compromised: CRL and OCSP, the soft-fail problem, OCSP stapling, Must-Staple, and short-lived certificates, with nginx and openssl configs."
slug: "certificate-revocation-ocsp-stapling"
date: 2026-11-20T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Hardening
    - Attacks
    - Linux
keywords:
    - OCSP stapling
    - CRL
    - Must-Staple
    - certificate revocation
    - soft-fail
    - RFC 6960
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 5280 — Internet X.509 PKI Certificate and CRL Profile"
    description: "Profile for X.509 certificates and Certificate Revocation Lists."
    website: https://www.rfc-editor.org/rfc/rfc5280
  - title: "RFC 6960 — Online Certificate Status Protocol (OCSP)"
    description: "Protocol for querying a certificate's status in real time."
    website: https://www.rfc-editor.org/rfc/rfc6960
  - title: "RFC 6066 — TLS Extensions: Extension Definitions"
    description: "Defines the status_request extension used for OCSP stapling."
    website: https://www.rfc-editor.org/rfc/rfc6066
  - title: "RFC 7633 — X.509v3 TLS Feature Extension"
    description: "The extension that implements Must-Staple inside a certificate."
    website: https://www.rfc-editor.org/rfc/rfc7633
---

## Why it matters

A TLS certificate stays valid for months, but its private key can be stolen the day after issuance (exposed backup, compromised server, a bug like Heartbleed). You need a way to tell clients "stop trusting this certificate": **revocation**. The problem is that, in practice, revocation works poorly: many clients check it opportunistically and, if the check fails, **keep going anyway**. Whoever stole the key can exploit that exact gap. This topic rounds out [TLS deep dive]({{< relref "post/tls-deep-dive" >}}), [PKI and trust]({{< relref "post/pki-e-fiducia" >}}), and [Certificate Transparency]({{< relref "post/certificate-transparency" >}}).

## How it works

There are two classic mechanisms. **CRLs** ([RFC 5280](https://www.rfc-editor.org/rfc/rfc5280)) are signed lists of revoked serial numbers, published periodically by the CA. **OCSP** ([RFC 6960](https://www.rfc-editor.org/rfc/rfc6960)) is a per-certificate query to a CA *responder*. Both have downsides: CRLs grow large, while OCSP tells the responder which sites you visit and adds a network dependency. **OCSP stapling** ([RFC 6066](https://www.rfc-editor.org/rfc/rfc6066), `status_request` extension) moves the query onto the server: the server fetches the signed response and attaches it to the handshake.

```mermaid
sequenceDiagram
    participant S as TLS Server
    participant O as OCSP responder (CA)
    participant C as Client
    S->>O: status request (periodic, cached)
    O-->>S: signed response (validity V)
    C->>S: ClientHello + status_request
    S-->>C: Certificate + "stapled" OCSP response
    C->>C: verify CA signature, thisUpdate/nextUpdate
    Note over C: without a valid response: soft-fail (accept) or hard-fail (reject)
```

The window during which a stolen certificate remains usable after revocation is bounded by the validity $V$ of the cached response. If the certificate is revoked at time $t_r$ and the server stapled a response $u$ earlier, the client can still accept it for at most

$$E_{\max} = V - u \le V, \qquad V = 7\,\text{giorni} \Rightarrow E_{\max} \le 168\ \text{ore}$$

With soft-fail, however, the window is not even bounded: if the attacker blocks the responder, $E$ becomes effectively unlimited (until the certificate naturally expires).

## The attack

The attacker has the stolen private key and sits in a man-in-the-middle position (see [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) or [DNS rebinding]({{< relref "post/dns-rebinding-attacks" >}})). They present the revoked certificate and, to stop the client from discovering the revocation, **drop or slow down** requests to the responder. You can observe it with:

```bash
# OCSP status as seen by a client (stapling included)
openssl s_client -connect example.org:443 -status -servername example.org </dev/null 2>/dev/null \
  | sed -n '/OCSP response/,/^---/p'

# Manual query to the responder listed in the certificate
openssl x509 -in cert.pem -noout -ocsp_uri
openssl ocsp -issuer chain.pem -cert cert.pem -url http://ocsp.example-ca.test \
  -CAfile chain.pem -no_nonce
```

With a firewall blocking port 80 to the responder, `openssl ocsp` times out and browsers that apply soft-fail still render the page. That is why "online" revocation alone is not a security guarantee.

## The defense

**1. Stapling on the server**, with chain verification and a reliable DNS resolver:

```nginx {hl_lines=[3,4,5,6]}
server {
    listen 443 ssl;
    ssl_stapling on;
    ssl_stapling_verify on;
    ssl_trusted_certificate /etc/ssl/chain.pem;
    resolver 10.0.0.53 valid=300s;
    ssl_certificate     /etc/ssl/fullchain.pem;
    ssl_certificate_key /etc/ssl/privkey.pem;
}
```

The server must be able to reach the responder outbound: if you enforce [egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}}), add an explicit allow rule for those hosts.

**2. Must-Staple.** The TLS Feature extension ([RFC 7633](https://www.rfc-editor.org/rfc/rfc7633)) in the certificate declares that the server **must** attach a valid OCSP response; a supporting client rejects the handshake if it is missing, turning soft-fail into hard-fail. For an internal CA with OpenSSL:

```ini {hl_lines=[3]}
[ v3_server ]
basicConstraints = CA:FALSE
tlsfeature = status_request
subjectAltName = @alt_names
```

Watch out: with Must-Staple, a server that fails to refresh its response goes **offline for clients**, so you need monitoring on the staple's age.

**3. Short-lived certificates.** If $L$ is the certificate lifetime, maximum exposure without any revocation is $L$. Going from 365 days down to 10 shrinks the window by a factor of $365/10 = 36{,}5$ and makes revocation far less critical. That is the idea behind automated CAs (ACME) and [SSH Certificates]({{< relref "post/ssh-certificates-ca" >}}). Worth noting: Let's Encrypt shut down its OCSP service on August 6, 2025 and now publishes CRLs only. With its certificates, stapling and Must-Staple **are no longer available**: the configs above apply to an internal CA or public CAs that still offer OCSP. Check what yours supports.

**4. Monitoring.** A simple check to run from cron and feed into your [SIEM]({{< relref "post/siem-log-correlation" >}}):

```bash
openssl s_client -connect example.org:443 -status </dev/null 2>/dev/null \
  | grep -q "OCSP Response Status: successful" || echo "ALERT: nessuno staple"
```

## Lab

1. Create a test CA with `openssl ca` and a server certificate with `tlsfeature = status_request`.
2. Start `openssl ocsp -index index.txt -port 2560 -rsigner ocsp.pem -rkey ocsp.key -CA ca.pem` and configure nginx with stapling.
3. Revoke the certificate (`openssl ca -revoke`), then block port 2560 with `nft` and retry with a soft-fail client and a Must-Staple client. What changes? Compute $E_{\max}$ with $V=4$ days and $u=1$ day.

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>When the responder is reachable and the revocation is recorded, the OCSP response returns <code>revoked</code> and the client rejects the connection. Once port 2560 is blocked, the soft-fail client accepts the certificate (no response = no proof of revocation), while the client honoring Must-Staple aborts the handshake if nginx does not have a fresh response. For the calculation: $E_{\max} = V - u = 4 - 1 = 3$ days.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Revocation is the historic weak spot of PKI: heavy CRLs, privacy-leaking OCSP, and soft-fail clients. Where the CA still offers OCSP, stapling and Must-Staple help; but the solution that holds up everywhere is short-lived certificates with automated renewal, because a certificate that expires soon barely needs to be revoked at all.

**Next in the series:** another deep dive on the network perimeter · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
