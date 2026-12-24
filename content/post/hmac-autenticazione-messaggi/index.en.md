---
title: "HMAC and message authentication"
description: "A hash proves integrity, not who produced the data. A MAC ties integrity to a secret key: only someone who holds it can generate or verify the tag. Why 'hash of key + message' is a trap, how HMAC avoids it, and why comparison must run in constant time."
slug: "hmac-autenticazione-messaggi"
date: 2026-08-25T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - HMAC
    - Authentication
keywords:
    - MAC
    - HMAC
    - length extension
    - timing attack
    - message authentication
image: "cover-en.jpg"
toc: true
links:
  - title: "HMAC - RFC 2104"
    description: "The original definition of HMAC."
    website: https://www.rfc-editor.org/rfc/rfc2104
  - title: "NIST SP 800-107"
    description: "Recommendations for using hash functions, including HMAC."
    website: https://csrc.nist.gov/pubs/sp/800/107/r1/final
---

## Why it matters

A [hash]({{< relref "post/hashing-e-integrita" >}}) proves that data has not changed, not *who*
produced it: an attacker who controls the channel can change the data and the hash together. A **MAC
(Message Authentication Code)** closes that gap by tying integrity to a **secret key**: only someone
who holds the key can generate a valid tag, and only someone who holds it can verify one. It is the
same authenticity guarantee you get from an AEAD tag, just as a standalone primitive, used everywhere
you see tokens, webhooks, signed APIs, and session cookies.

## Keyed hash: right idea, wrong implementation

The intuition is natural: to authenticate, mix the secret key with the message and hash them together.

```text {hl_lines=[3]}
Intuizione:  tag = H(chiave || messaggio)
# sounds reasonable: only someone with the key produces the right tag...
# ...but with SHA-2 family hashes it is VULNERABLE: length extension attack
```

The problem is a detail of how many hashes are *constructed* (Merkle-Damgård, like SHA-256): the
internal state is the digest itself. An attacker who sees `H(chiave || messaggio)` can **extend** the
message, appending extra data and computing a valid tag for `chiave || messaggio || extra` *without
knowing the key*. The intuition was right; the naive construction was not.

## HMAC: the right construction

**HMAC** solves length extension with two passes of the hash function and two derived keys:

```mermaid
flowchart LR
    K[Key] --> I["ipad ⊕ K"]
    K --> O["opad ⊕ K"]
    M[Message] --> H1["H(ipad⊕K ‖ M)"]
    I --> H1
    H1 --> H2["H(opad⊕K ‖ inner hash)"]
    O --> H2
    H2 --> TAG[HMAC tag]
    style H2 fill:#fde2e4,stroke:#e63946
```

The outer hash "seals" the inner one, making extension useless. The nice part is that HMAC takes any
hash function as a building block: **HMAC-SHA256** is the de facto standard. Do not implement it by
hand; every cryptographic library ships it ready to use.

## Comparison must be constant-time

A subtle and common mistake is verifying the tag with a normal string comparison.

```python {hl_lines=[2,5]}
# WRONG: '==' stops at the first differing byte → timing reveals how many bytes match
if tag_ricevuto == tag_atteso: ...

# RIGHT: constant-time comparison, independent of where they differ
if hmac.compare_digest(tag_ricevuto, tag_atteso): ...
```

A comparison that bails out early on the first differing byte takes a few nanoseconds less. By
measuring those timings over many attempts, an attacker can reconstruct the tag byte by byte (**timing
attack**). Libraries provide a *constant-time* comparison specifically for this: always use it for
secret data.

## MAC or signature?

A MAC is **symmetric**: the same key generates and verifies. Anyone who can verify can also *forge*.
That is completely fine when both sides trust each other and share the secret (your own app signing
its own tokens). When the verifier must *not* be able to generate tags (software distributed to the
public, messages between parties that do not trust each other), you need the asymmetry of digital
signatures, which come later in the series.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I already use AES-GCM, which is AEAD and authenticates, why should I care about HMAC? Isn't it redundant?</summary>
<p>It is not redundant because they solve the same need, authenticity and integrity, in different contexts,
and you often need one where the other does not apply. AES-GCM authenticates <em>what it encrypts</em>: it
is the right choice when you need to both hide and protect data. Plenty of real-world cases, though, require
authenticating something you <em>do not want to encrypt at all</em>, and that is where HMAC lives. Think of
a session token or a signed JWT: the payload is often readable on purpose (the client needs to know who it
is and when it expires), you only need to guarantee that nobody tampered with it, so you put an HMAC over
the content with no encryption. Think of webhooks: an external service sends you a plaintext event and
attaches an HMAC-SHA256 tag computed with a shared secret, so you can verify that the event really came
from them and was not altered in transit; encrypting it would make no sense since the receiver needs to
read it. Think of API request signing (AWS SigV4 style): you sign the headers and body with HMAC to prove
the call is authentic, while the content stays as is. In all of these cases you want <em>authenticity
without confidentiality</em>, and dragging in AEAD encryption just to get a tag would be clumsy and often
counterproductive. There is also the abstraction level: AES-GCM is an AEAD that gives you a tag as a
byproduct of encrypting, whereas HMAC is a pure authentication primitive, the one you also use as a building
block inside larger constructions like key derivation (HKDF is built on HMAC), challenge-response
mechanisms, and integrity checks on data already encrypted with something else. In short: if you need to
encrypt, use an AEAD and you get authentication included; if you need to authenticate data that stays in
cleartext (tokens, webhooks, requests, messages between parties sharing a secret), HMAC is the direct,
correct tool. Knowing both lets you pick the right one instead of bending one to do the other's job.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A MAC ties integrity and authenticity to a secret key; HMAC is the right construction to avoid length
extension, with HMAC-SHA256 as the standard, and it must be verified with a constant-time comparison.
Still, a MAC is symmetric: whoever verifies can forge. One special case of a "keyed hash" deserves a
chapter of its own because almost everyone gets it wrong: protecting passwords, next chapter.
