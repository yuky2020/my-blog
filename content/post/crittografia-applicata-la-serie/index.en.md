---
title: "Applied cryptography: the series"
description: "Nine chapters to understand the cryptography you use every day without noticing: symmetric encryption and AEAD, hashing, HMAC, passwords, asymmetric keys, key exchange, signatures, PKI and the post-quantum future. Practical, not math for its own sake."
slug: "crittografia-applicata-la-serie"
date: 2026-08-04T09:00:00+02:00
lastmod: 2026-08-04T09:00:00+02:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - TLS
    - PKI
keywords:
    - crittografia applicata
    - AES
    - RSA
    - TLS
    - serie
image: "cover-en.jpg"
weight: 2
toc: true
links:
  - title: "Cryptographic Right Answers"
    description: "Sensible default cryptographic choices, kept up to date over time."
    website: https://www.latacora.com/blog/2018/04/03/cryptographic-right-answers/
  - title: "NIST Cryptographic Standards"
    description: "Reference cryptographic standards from NIST."
    website: https://csrc.nist.gov/projects/cryptographic-standards-and-guidelines
---

## Why this series

You use cryptography hundreds of times a day without thinking about it: every HTTPS site, every encrypted
message, every stored password, every signed update. When it works, it is invisible. When it is
implemented badly (and it is easy to get wrong), data leaks silently, and no functional test ever notices.
This **9-chapter** series explains *applied* cryptography: not mathematical proofs,
but *which* primitive to use, *why*, and which mistakes to avoid.

## The golden rule

Before anything else, one rule that matters more than any chapter:

> **Do not roll your own crypto, and do not implement primitives by hand.** Use established,
> audited libraries and their secure defaults.

Cryptography fails silently: a reused nonce, a non-constant-time comparison,
mishandled padding. Understanding *how* it works is for using it well and spotting mistakes, not for
rewriting it. The whole series is written with that in mind.

## The map

```mermaid
flowchart TD
    SYM["Symmetric<br/>AES, AEAD"] --> HASH["Hashing<br/>integrity"]
    HASH --> MAC["HMAC<br/>authenticity"]
    MAC --> PW["Password<br/>hashing"]
    PW --> ASYM["Asymmetric<br/>RSA, ECC"]
    ASYM --> KEX["Key exchange<br/>forward secrecy"]
    KEX --> SIG["Digital<br/>signatures"]
    SIG --> PKI["PKI<br/>chain of trust"]
    PKI --> PQC["Post-quantum"]
    style SYM fill:#fde2e4,stroke:#e63946
    style PKI fill:#e8f0fe,stroke:#4361ee
```

We start with the simplest building blocks (encrypting data and verifying integrity) and work up to how TLS,
software signing and PKI combine them. The final chapter looks ahead: what changes when
quantum computers arrive.

## The three goals of cryptography

Everything revolves around three properties, and mixing them up is the most common conceptual mistake:

- **Confidentiality**: nobody reads the message except the recipient. → encryption.
- **Integrity**: the message has not been altered. → hashes, MACs.
- **Authenticity**: the message really comes from who it claims. → MACs, signatures.

Encrypting does *not* guarantee integrity; a hash does *not* guarantee authenticity. Most of this series is about
learning which tool gives which guarantee, and how to combine them without leaving gaps.

## Who this is for

People who write software and need to choose how to encrypt data, store passwords and verify signatures, without
being cryptographers. We assume the basics (bytes, encodings, a bit of arithmetic); everything else
we build from scratch. This series is the natural companion to topics already covered here like
[TLS]({{< relref "post/tls-deep-dive" >}}) and [Certificate Transparency]({{< relref "post/certificate-transparency" >}}).

Let's start with the most widely used building block of all: symmetric encryption, in the next chapter.
