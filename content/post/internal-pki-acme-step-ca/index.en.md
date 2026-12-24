---
title: "Internal PKI with ACME and step-ca: short-lived certificates for private services"
description: "How to build a private CA with step-ca and the ACME protocol (RFC 8555): offline root, online intermediate, Name Constraints, automatic renewal and CA hardening, with a lab and solution."
slug: "internal-pki-acme-step-ca"
date: 2026-12-15T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Hardening
    - Linux
    - Zero Trust
keywords:
    - PKI
    - ACME
    - step-ca
    - RFC 8555
    - Name Constraints
    - certificati a vita breve
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 8555 — Automatic Certificate Management Environment (ACME)"
    description: "The protocol that automates certificate issuance and renewal."
    website: https://www.rfc-editor.org/rfc/rfc8555
  - title: "RFC 5280 — Name Constraints (section 4.2.1.10)"
    description: "How an intermediate CA can be limited to certain domain names."
    website: https://www.rfc-editor.org/rfc/rfc5280#section-4.2.1.10
  - title: "step-ca — official documentation (Smallstep)"
    description: "Installing and configuring a private CA with an ACME provisioner."
    website: https://smallstep.com/docs/step-ca/
---

## Why it matters

Inside a corporate network almost every service speaks TLS: dashboards, internal APIs, [mTLS between microservices]({{< relref "post/mtls-service-to-service" >}}), brokers, databases. Public CAs do not issue certificates for `db01.corp.internal`, so people fall back to a private CA. The classic problem is not cryptographic but operational: 5-year certificates issued by hand, private keys copied onto ten servers, nobody who remembers where they are. When one expires, an incident starts; when a key leaks, there is no practical way to revoke it (see [revocation and OCSP stapling]({{< relref "post/certificate-revocation-ocsp-stapling" >}})).

The modern answer is the same as on the public web: **ACME** (RFC 8555) with short-lived certificates. If a certificate lasts 24 hours, revocation becomes almost superfluous: the exposure window of a stolen key matches the remaining lifetime.

## How it works

A healthy internal PKI has two levels: an **offline root** (the key never touches the network) and an **online intermediate** that signs the leaf certificates. The ACME client proves it controls the requested name through a *challenge*.

```mermaid
sequenceDiagram
    participant C as Client ACME (certbot / step)
    participant CA as step-ca (intermediate)
    participant S as Server for the name (app.corp.internal)
    C->>CA: newOrder(app.corp.internal)
    CA-->>C: challenge http-01 + token
    C->>S: publishes /.well-known/acme-challenge/token
    CA->>S: GET /.well-known/acme-challenge/token
    S-->>CA: token.thumbprint(accountKey)
    C->>CA: finalize(CSR)
    CA-->>C: certificate (24 h)
    Note over C,CA: automatic renewal at 2/3 of lifetime
```

If the certificate lasts $T$ hours and the client renews once a fraction $f = 2/3$ of it has elapsed, the number of yearly issuances per service and the maximum exposure of a compromised key are:

$$N = \frac{8760}{f \cdot T} \qquad E_{\max} = T$$

With $T = 24$ h: $N = 8760 / 16 = 547$ issuances a year per service, $E_{\max} = 24$ h. With a 5-year certificate the exposure rises to $43\,800$ h. The price is a negligible signing load on the CA, as long as renewal is automatic.

## The attack

The CA is the most valuable target on the network: whoever gets a signing key can impersonate **any** service. The typical vectors:

- **Unconstrained intermediate**: a private CA can sign a valid certificate for `www.google.com`. If its key leaks, clients that trust the root can be intercepted everywhere, not only inside `corp.internal`.
- **Overly permissive ACME provisioner**: if any host can request any name, a compromised service gets another service's certificate (identity confusion).
- **Hijackable http-01 challenge**: whoever controls the traffic towards the server (for example with [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) or a manipulated DNS) answers the challenge in place of the legitimate owner.

Checking what a CA can sign is simple:

```bash
# What does the intermediate say about permitted names?
openssl x509 -in intermediate_ca.crt -noout -text | \
  grep -A6 "Name Constraints"

# How long does the issued certificate last?
step certificate inspect app.crt --short | grep -E "Validity|Not After"
```

Without the `X509v3 Name Constraints` extension, the intermediate is in effect a universal CA for every client that trusts the root.

## The defence

**1. Offline root, constrained intermediate.** The root signs the intermediate once, then stays on disconnected media (ideally an HSM or a YubiKey). The intermediate receives Name Constraints (RFC 5280, §4.2.1.10) that limit it to the internal domain:

```bash
step certificate create "Corp Intermediate CA" intermediate_ca.crt intermediate_ca.key \
  --ca root_ca.crt --ca-key root_ca.key \
  --not-after 43800h \
  --template nameconstraints.tpl
```

The `nameconstraints.tpl` template contains:

```json
{
  "subject": {{ toJson .Subject }},
  "keyUsage": ["certSign", "crlSign"],
  "basicConstraints": { "isCA": true, "maxPathLen": 0 },
  "nameConstraints": {
    "critical": true,
    "permittedDNSDomains": ["corp.internal"]
  }
}
```

**2. ACME provisioner with short lifetimes and constrained names.** In `ca.json` you set the maximum lifetime and enable only what you need:

```json {hl_lines=[8,9,10,11,12]}
{
  "root": "/etc/step-ca/certs/root_ca.crt",
  "crt": "/etc/step-ca/certs/intermediate_ca.crt",
  "key": "/etc/step-ca/secrets/intermediate_ca.key",
  "address": ":9000",
  "dnsNames": ["ca.corp.internal"],
  "authority": {
    "provisioners": [{
      "type": "ACME",
      "name": "internal-acme",
      "challenges": ["http-01", "tls-alpn-01"],
      "claims": { "maxTLSCertDuration": "24h", "defaultTLSCertDuration": "24h" }
    }]
  }
}
```

**3. Automatic renewal.** A systemd timer renews at 2/3 of the lifetime:

```bash
step ca renew --daemon --expires-in 8h app.crt app.key   # 24h × 1/3 ≈ 8h left
```

**4. Hardening the CA.** Intermediate key in a KMS/HSM, `nftables` allowing port 9000 only from the server subnets, logs of every issuance sent to the [SIEM]({{< relref "post/siem-log-correlation" >}}) and a periodic comparison with the inventory to catch anomalous issuances. The public [Certificate Transparency]({{< relref "post/certificate-transparency" >}}) logs do not see certificates from a private CA: they are still useful for noticing if someone obtains a public one for your domains. The same principle applies to SSH: [SSH Certificates]({{< relref "post/ssh-certificates-ca" >}}). To distribute identity to workloads, see also [SPIFFE and SPIRE]({{< relref "post/spiffe-e-spire" >}}).

## Lab

Goal: start `step-ca` in a container, get a certificate for `app.corp.internal` and verify that it is constrained.

1. Initialise the CA: `step ca init --name "Corp CA" --dns ca.corp.internal --address :9000 --provisioner admin`.
2. Add the provisioner: `step ca provisioner add internal-acme --type ACME`.
3. Request a certificate with `certbot` pointing at the ACME directory (`https://ca.corp.internal:9000/acme/internal-acme/directory`).
4. Questions: (a) how long does the issued certificate last? (b) what happens if you request `www.example.com`? (c) how many issuances a year for a service with $T=12$ h and $f=2/3$?

{{< rawhtml >}}
<details>
<summary>Solution</summary>

<p>(a) The lifetime is that of the <code>defaultTLSCertDuration</code> claim (24 h with the configuration above); <code>step certificate inspect app.crt</code> shows <em>Not After</em> 24 h after <em>Not Before</em>.</p>
<p>(b) With Name Constraints on the intermediate the CA may even sign the certificate, but clients reject it: the chain fails validation because <code>www.example.com</code> does not fall under <code>corp.internal</code>. Better still, restrict the allowed names in the provisioner too (step-ca <code>allow</code> policy), so the request is rejected at issuance.</p>
<p>(c) $N = 8760 / (\tfrac{2}{3} \cdot 12) = 8760 / 8 = 1095$ issuances a year.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A well-built internal PKI is not glamorous: a root sleeping in a drawer, an intermediate constrained to internal names, 24-hour certificates and automatic renewal. In return you eliminate the "expired certificate" category of incidents and reduce revocation to a rare case. The mistake to avoid is issuing long certificates by hand "because it's only internal": it is precisely the private CA that, if compromised, gives access to everything.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
