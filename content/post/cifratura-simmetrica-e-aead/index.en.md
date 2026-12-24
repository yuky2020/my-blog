---
title: "Symmetric encryption and AEAD"
description: "AES is everywhere, but 'using AES' is not enough: the mode of operation decides everything. Why ECB is broken, why a reused nonce in GCM is catastrophic, and why today there is almost always one right answer: AEAD, encryption and authentication in a single shot."
slug: "cifratura-simmetrica-e-aead"
date: 2026-08-11T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - AES
    - AEAD
keywords:
    - cifratura simmetrica
    - AES
    - AEAD
    - GCM
    - nonce
image: "cover-en.jpg"
toc: true
links:
  - title: "AES-GCM — NIST SP 800-38D"
    description: "The standard for authenticated GCM mode."
    website: https://csrc.nist.gov/pubs/sp/800/38/d/final
  - title: "ChaCha20-Poly1305 — RFC 8439"
    description: "The AEAD alternative to AES, fast even without hardware acceleration."
    website: https://www.rfc-editor.org/rfc/rfc8439
---

## Why it matters

This [series]({{< relref "post/crittografia-applicata-la-serie" >}}) starts with the most widely
used building block: **symmetric encryption**, where the same key encrypts and decrypts. It is fast
and protects almost all data at rest and in transit. Still, "I use AES" is an incomplete and often
dangerous statement: AES is a *block cipher*, and how you apply it (the **mode of operation**)
decides whether the system is secure or completely broken.

## The mode problem: ECB

AES encrypts 16-byte blocks. Real messages are longer: how do you chain the blocks together? The
most naive mode, **ECB**, encrypts every block independently. The result is a disaster: identical
plaintext blocks produce identical ciphertext blocks.

```text {hl_lines=[3]}
Plaintext with repeating patterns (e.g. an image, structured data)
  ECB  → same blocks → same ciphertexts → the pattern SHOWS THROUGH
  (the famous "ECB penguin": you encrypt the image and can still see it)
→ ECB does not hide structure. NEVER use ECB.
```

The broader lesson: confidentiality does not depend on the cipher alone, but on how you use it.
Identical plaintexts must produce *different* ciphertexts, which you get by introducing a variable
value into every encryption.

## Nonce and IV: the value that changes everything

Secure modes use a **nonce** (or IV, initialization vector): a value that makes every encryption
unique even with the same key and the same plaintext. The iron rule:

> **Never** reuse a nonce with the same key.

Reusing a nonce breaks security in severe, mode-specific ways; in GCM, as we will see, it is
catastrophic. The nonce is not secret (it travels in the clear alongside the message), but it must
be *unique*.

Two clarifications: a CBC IV must also be **unpredictable**, meaning random; and with GCM's random
96-bit nonces you should rotate keys before $2^{32}$ messages to keep the collision risk negligible.

## AEAD: encrypting and authenticating together

Here is the most common historical mistake: encrypting *without* authenticating. An unauthenticated
ciphertext can be **tampered with** by an attacker without you noticing: flipping bits, truncating,
reordering. Confidentiality does not imply integrity. The modern solution is **AEAD**
(Authenticated Encryption with Associated Data): it encrypts *and* authenticates in one operation.

```mermaid
flowchart LR
    PT["Plaintext"] --> E["AEAD<br/>e.g. AES-GCM"]
    K["Key"] --> E
    N["Unique nonce"] --> E
    AD["Associated data<br/>(header, plaintext<br/>but authenticated)"] --> E
    E --> CT["Ciphertext"]
    E --> TAG["Authentication tag"]
    style E fill:#fde2e4,stroke:#e63946
```

The **tag** guarantees that the ciphertext (and the *associated data*, data that travels in
plaintext but must be protected from tampering, like a header) has not been altered. On decryption,
if the tag does not match, the operation *fails* instead of returning tampered data. Encryption and
integrity in one shot, without having to bolt them together by hand (which is where mistakes
happen).

## The right answer today

```text {hl_lines=[2,3]}
I need to encrypt data symmetrically. What do I use?
  AES-GCM                → if you have AES hardware acceleration (almost all modern servers/CPUs)
  ChaCha20-Poly1305      → if you do not (mobile, embedded): fast in software, no timing leaks
  both are AEAD: encryption + authentication. Unique nonce per message.
→ NOT: ECB (broken), CBC without a MAC (malleable), roll-your-own.
```

GCM and ChaCha20-Poly1305 are the two default choices. Both are AEAD, both are standards, and both
share the same non-negotiable rule: **unique nonce**.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why is reusing a nonce in AES-GCM "catastrophic" rather than just a minor weakness like in other modes?</summary>
<p>Because in GCM, nonce reuse does not gradually weaken security; it tears it down on two fronts at
once. First, confidentiality, which is the mechanism shared by all stream ciphers: GCM derives a
keystream from the key and nonce, and encrypts by XORing the plaintext with that keystream. If you
use the same nonce with the same key for two messages, you generate the <em>same</em> keystream for
both; XORing the two ciphertexts cancels out the keystream and leaves you with the XOR of the two
plaintexts, from which a bit of analysis recovers the messages. So far, that is the classic
"two-time pad" disaster, shared with CTR and every stream cipher. But GCM adds a second collapse
that is specific to it and even worse: <em>authentication</em>. The GCM tag is computed with a
function (GHASH) using a derived authentication key, and two tags produced under the same nonce give
an attacker enough information to recover that secret authentication key. Once they have it, they
cannot just read anymore: they can <em>forge</em> valid tags for arbitrary messages of their
choosing, meaning GCM's entire integrity guarantee vanishes, not just for the two offending messages
but for that key in general. That is what puts GCM nonce reuse in a category of its own: in CBC a
predictable or reused IV weakens confidentiality in annoying but bounded ways; in GCM you lose
confidentiality <em>and</em> the ability to authenticate, and the latter permanently compromises the
authentication key. That is why "unique nonce" in GCM is not just one good practice among many; it
is the condition without which the mode has no security properties at all. In systems where
guaranteeing uniqueness is hard (many instances encrypting in parallel without coordination, risk of
restarts resetting a counter), standard practice is to generate nonces randomly with ample headroom,
or use variants designed to survive reuse like AES-GCM-SIV, which degrades much more gracefully if
uniqueness fails.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Symmetric encryption protects confidentiality, but the mode of operation decides everything: ECB is
broken, encrypting without authentication is malleable, and the modern answer is AEAD (AES-GCM or
ChaCha20-Poly1305), with a unique nonce as a sacred rule. AEAD has already given us a taste of
*integrity* through the tag. Integrity, however, has its own building block, even more fundamental
and used everywhere, even outside encryption: hash functions, next chapter.
