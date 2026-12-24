---
title: "Certificate Transparency: a public ledger against rogue certificates"
description: "A compromised CA can issue valid certificates for your domain without you knowing. Certificate Transparency makes every issuance public and verifiable: how the Merkle tree works, how to monitor it, and how to defend with CAA."
slug: "certificate-transparency"
date: 2026-10-09T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Attacks
keywords:
    - Certificate Transparency
    - CT log
    - SCT
    - Merkle tree
    - CAA
    - PKI
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 6962 — Certificate Transparency"
    description: "The original CT specification (v1): append-only logs, SCTs, and Merkle trees."
    website: https://www.rfc-editor.org/rfc/rfc6962
  - title: "RFC 9162 — Certificate Transparency Version 2.0"
    description: "The evolution of the protocol, obsoleting RFC 6962."
    website: https://www.rfc-editor.org/rfc/rfc9162
  - title: "RFC 8659 — DNS CAA Resource Record"
    description: "The DNS record a domain uses to declare which CAs may issue certificates for it."
    website: https://www.rfc-editor.org/rfc/rfc8659
---

## Why it matters

In the [chapter on TLS]({{< relref "post/tls-deep-dive" >}}) we took it for granted that a valid
certificate means "it really is me". Yet your browser trusts **hundreds of CAs**, and any one of
them can sign a certificate for *any* domain. All it takes is one compromised CA, one misissuance,
or one tricked validation (think of a DNS hijack, see [DNS security]({{< relref "post/dns-security-dnssec-doh" >}}))
for someone to get a legitimate certificate for `www.example.com` and pull off a flawless
man-in-the-middle attack. The weak point is that **nobody notices**: the domain owner cannot see
what CAs are issuing in their name.

**Certificate Transparency (CT)** solves the detection problem: every certificate must end up in a
public, append-only, verifiable ledger. It does not prevent abusive issuance, but it makes it
*visible*, and a visible attack does not last long.

## How it works

Before or right after issuing a certificate, a CA submits it to one or more **CT logs**. The log
replies with an **SCT** (Signed Certificate Timestamp): a signed promise to include the certificate
within a maximum merge delay (MMD). The browser only accepts the certificate if it carries SCTs
from recognized logs.

```mermaid
sequenceDiagram
    participant CA
    participant Log as CT Log
    participant S as Web server
    participant B as Browser
    participant M as Domain owner monitor
    CA->>Log: certificate (precertificate)
    Log-->>CA: signed SCT
    CA->>S: final certificate with embedded SCTs
    B->>S: TLS handshake
    S-->>B: certificate + SCTs
    B->>B: verify SCT signatures
    M->>Log: fetch new entries
    M->>M: look for unexpected names of mine
```

The log is a **Merkle tree**: the leaves are certificate hashes, and each internal node is the hash
of its children. With $n$ entries, a certificate's **inclusion proof** needs only $\lceil \log_2 n \rceil$ hashes:

$$
\text{root} = H\big(1 \parallel H(1 \parallel \ldots H(1 \parallel H(0 \parallel c) \parallel h_1)\ldots) \parallel h_k\big), \qquad k = \lceil \log_2 n \rceil
$$

The 0 and 1 prefixes are a single byte separating leaves from internal nodes: without them, someone
could pass an internal node off as a leaf. (At each level the sibling $h_i$ can be on the left or on
the right.)

With a billion certificates, roughly 30 hashes are enough to prove that one of them is in the log,
and a **consistency proof** proves the log has not rewritten history: the new tree contains the old
one as a prefix. A log cannot delete or alter an entry without monitors catching it.

## The attack (and what observers see)

CT is a double-edged sword: the logs are public, so **attackers read them too**. They are a free
reconnaissance source for finding "hidden" subdomains (staging, admin, VPN):

```bash
# all names issued for example.com, including internal subdomains
curl -s 'https://crt.sh/?q=%25.example.com&output=json' \
  | jq -r '.[].name_value' | sort -u
```

The second offensive angle is rogue issuance itself: an unauthorized certificate for your domain.
With CT it lands in the log within minutes, and a monitor catches it:

```bash
# inspect a suspicious certificate: issuer, SAN, embedded SCTs
openssl s_client -connect www.example.com:443 -servername www.example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -issuer -ext subjectAltName,ct_precert_scts
```

If no SCT shows up, the certificate did not come from a public CA: often it is
[TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}) on the network you are testing
from.

The takeaway for red teams is that internal names *do not belong* in public certificates; for blue
teams, any unexpected issuance is an alert.

## The defense

Two complementary layers: **prevent** with CAA, **detect** by monitoring the logs.

The **CAA** record (RFC 8659) states which CAs are allowed to issue for a domain. A compliant CA
must check it before signing:

```text {hl_lines=[2,3,4]}
; example.com zone
example.com.  IN CAA 0 issue "letsencrypt.org"
example.com.  IN CAA 0 issuewild ";"
example.com.  IN CAA 0 iodef "mailto:security@example.com"
```

Line 2 restricts issuance to a single CA, line 3 forbids wildcard certificates, and line 4 says
where to send violation reports. CAA only protects against honest CAs, and it should be signed with
DNSSEC, otherwise anyone who spoofs DNS spoofs the policy too.

For monitoring, you can poll the log continuously, for example with a script that alerts on names
missing from your inventory:

```bash {hl_lines=[3,7]}
#!/usr/bin/env bash
DOMAIN=example.com
KNOWN=/etc/ct/known-names.txt
SEEN=$(mktemp); trap 'rm -f "$SEEN"' EXIT
curl -s "https://crt.sh/?q=%25.${DOMAIN}&output=json" | jq -r '.[].name_value' | sort -u > "$SEEN"
# lines present in the log but not in the inventory
comm -13 <(sort "$KNOWN") "$SEEN" | tee /dev/stderr | grep -q . && echo "ALERT: certificati inattesi"
```

More robust options include free monitoring services and the alerting features offered by CAs. The
browser does its part too: it rejects certificates without valid SCTs, so a CA cannot issue "in
secret".

## Lab

Goal: in a lab with a test CA (such as `step-ca` or `openssl ca`), verify these concepts without
touching real domains.

1. Create a test CA and issue a certificate for `app.lab.test`.
2. Add a CAA record `0 issue "ca-sbagliata.test"` and explain why a compliant CA would refuse.
3. With $n = 2^{20}$ entries, how many hashes are needed for an inclusion proof?
4. Looking at `crt.sh` for your domain, which names expose internal infrastructure?

{{< rawhtml >}}
<details><summary>Solution</summary>

<ol>
<li>Use <code>openssl req -x509</code> to create the root; use <code>openssl ca</code> or <code>step ca certificate</code> to issue the certificate for <code>app.lab.test</code>.</li>
<li>Before signing, the CA resolves the CAA record for the FQDN (walking up toward the root) and sees that only <code>ca-sbagliata.test</code> is authorized: since it is not that CA, it must refuse issuance.</li>
<li>$\lceil \log_2 2^{20} \rceil = 20$ hashes: the proof grows logarithmically, which is why logs stay verifiable even with billions of entries.</li>
<li>Typically <code>staging.</code>, <code>vpn.</code>, <code>admin.</code>, <code>jenkins.</code>: names an attacker uses to map the attack surface. Countermeasure: wildcards or a private CA for internal services.</li>
</ol>

</details>
{{< /rawhtml >}}

## Conclusion

CT does not stop a CA from making mistakes, but it takes away the ability for a mistake to stay
hidden: trust shifts from "I trust the CA" to "I trust what I can verify". Combined with CAA,
DNSSEC, and an active monitor on your domain, it turns the public PKI from a leap of faith into an
auditable system. The trade-off is losing hostname secrecy, which is worth keeping in mind when
designing [segmentation]({{< relref "post/network-microsegmentation" >}}) for internal services.

**Next in the series:** internal certificates and private PKI · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
