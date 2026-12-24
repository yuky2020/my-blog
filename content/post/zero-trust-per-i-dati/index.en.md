---
title: "Zero Trust for data"
description: "In the end what the attacker wants is the data. Protecting identity and network isn't enough if the data is in the clear and accessible to too many. Classification, encryption, data access control and DLP: Zero Trust applied to the final target."
slug: "zero-trust-per-i-dati"
date: 2026-09-15T09:00:00+02:00
lastmod: 2026-09-15T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Hardening
keywords:
    - data security
    - classificazione dati
    - cifratura
    - DLP
    - data-centric security
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Protecting Resources"
    description: "Protecting resources, data included, as the ultimate goal of Zero Trust."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

The whole series ([identity]({{< relref "post/identita-il-nuovo-perimetro" >}}),
[network]({{< relref "post/microsegmentazione-nello-zero-trust" >}}),
[workloads]({{< relref "post/service-mesh-e-zero-trust" >}})) serves one purpose: protecting what the
attacker really wants, the **data**. It's the mistake of many Zero Trust programmes: stopping at access
and leaving data in the clear, accessible to anyone who passes one check. **Data-centric** Zero Trust
puts data at the centre: classify it, encrypt it, control access at the level of the data itself, and
detect it leaking. Because if the data is protected, a breach elsewhere does far less damage.

## Start from the data: classification

You can't protect what you don't know. The first step is to **classify**: what data exists, where it
is, how sensitive it is.

```mermaid
flowchart LR
    D[(Data)] --> C{Classification}
    C --> P[Public]
    C --> I[Internal]
    C --> R[Confidential]
    C --> CR[Critical / regulated]
    CR -->|maximum controls| POL[Proportionate policy]
    R --> POL
    style CR fill:#fde2e4,stroke:#e63946
```

Classification drives everything else: critical data (personal data, secrets, financial) deserves
strong encryption, JIT access and tight monitoring; public data doesn't. Applying the same control to
everything is waste where it's not needed and not enough where it is.

## Encryption: at rest, in transit, and beyond

Zero Trust assumes breach, so data should be encrypted at every stage:

- **In transit**: already covered by [TLS]({{< relref "post/tls-deep-dive" >}}) and
  [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}) between services.
- **At rest**: encrypted disks, databases and backups, so that stolen storage reveals nothing.
- **In use / end to end**: where needed, data stays encrypted and readable only by whoever has the key,
  not by every system it passes through.

The Zero Trust point is that **the key is the real access control**: whoever manages the keys decides
who reads. Key management (KMS, rotation, separation of duties) becomes as critical as IAM.

## Access control at the data level

Protecting the network and the application isn't enough if, once inside, the data is a buffet. Zero
Trust carries [explicit verification]({{< relref "post/zero-trust-i-cinque-principi" >}}) all the way
to the data:

```text {hl_lines=[2,3]}
# fine-grained control, not "has access to the DB → sees everything"
row:     the user sees only the rows relevant to them (row-level security)
column:  sensitive fields are masked unless explicitly authorised
```

Row-level security, dynamic masking, tokenisation of sensitive fields: access to data is a decision
based on identity and context, like every other access in the series.

## DLP: detecting the leak

**Data Loss Prevention** watches data moving outwards (email, uploads, copies) and blocks or flags the
transfer of sensitive data. It's the safety net for when legitimate access is abused (an insider, or a
compromised account exfiltrating). It ties into
[telemetry]({{< relref "post/telemetria-e-analytics-zero-trust" >}}): an unusual volume of critical data
going outwards is a top-tier risk signal (think of
[DNS tunneling]({{< relref "post/dns-tunneling-detection" >}}) as an exfiltration channel).

## Why this is the chapter that matters most

The previous layers reduce the **probability** of a breach and the attacker's movement; Zero Trust on
data reduces the **impact** when the breach happens anyway, which is the starting assumption. Classified
data, encrypted with well-managed keys and accessible at a fine grain, means that "they got in" doesn't
mean "they took everything".

## Lab

With a database and basic tools:

1. Encrypt a volume/DB at rest and verify that a raw copy of the files doesn't reveal the data.
2. Implement row-level security on a table: two users see different subsets of the same rows.
3. Mask a sensitive column (e.g. the card number) except for an authorised role.
4. Configure a simple DLP rule (pattern of sensitive data going out) and watch it fire on a test
   transfer.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I encrypt everything and put fine-grained controls on every piece of data, don't applications and queries become unmanageable and slow?</summary>
<p>The fear is legitimate, and the answer is: you don't encrypt and control "everything" the same way,
you do it in proportion to <em>classification</em>. That's why classification is the first step, not a
bureaucratic detail: critical data gets strong encryption, separate keys and fine-grained access; internal
or public data gets light controls or none. Applying maximum controls everywhere is precisely the mistake
that makes the system slow and hated, <em>and</em> still leaves critical data exposed if classification
wasn't done. On the technical side, many of these protections are now cheap and transparent: encryption at
rest is almost free on modern hardware, row-level security is native in serious databases, masking is
applied at the view level. The real cost isn't performance, it's <em>organisational</em>: knowing what
data you have and how much it's worth. Once that work is done, controls go where they're needed and the
system stays usable.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Data is the ultimate goal: protecting identity and network serves to protect it. Data-centric Zero
Trust classifies it, encrypts it at every stage with keys that are the real access control, exposes it
at a fine grain and watches for leaks with DLP. It's the layer that reduces the impact of the breach we
assumed from the start. We have all the pieces: the last chapter puts them together into a realistic
migration path.
