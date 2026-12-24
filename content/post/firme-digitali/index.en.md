---
title: "Digital signatures: authenticity and non-repudiation"
description: "Signing with the private key what anyone can verify with the public key gives you three guarantees at once: authenticity, integrity, and non-repudiation. Why you sign the hash and not the message, the difference between ECDSA and EdDSA, and why a predictable nonce has already destroyed real keys."
slug: "firme-digitali"
date: 2026-09-22T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - Digital Signatures
    - ECDSA
keywords:
    - digital signatures
    - ECDSA
    - EdDSA
    - Ed25519
    - non-repudiation
image: "cover-en.jpg"
toc: true
links:
  - title: "EdDSA — RFC 8032"
    description: "The standard for Edwards-curve signatures (Ed25519, Ed448)."
    website: https://www.rfc-editor.org/rfc/rfc8032
  - title: "FIPS 186-5 — Digital Signature Standard"
    description: "The NIST standard for digital signatures."
    website: https://csrc.nist.gov/pubs/fips/186-5/final
---

## Why it matters

[Key exchange]({{< relref "post/scambio-chiavi-forward-secrecy" >}}) agrees on a secret, but it does
not authenticate. [HMAC]({{< relref "post/hmac-autenticazione-messaggi" >}}) authenticates, but it is
symmetric: whoever can verify can also forge. A **digital signature** is *asymmetric* authentication:
you sign with the private key, anyone can verify with the public key, and the verifier **cannot**
create signatures. It is the mechanism behind TLS certificates, [software signing]({{< relref "post/firma-artefatti-sigstore" >}}),
signed commits, and verified updates.

## Three guarantees in one

```mermaid
flowchart LR
    M[Message] --> H["H(message)"]
    H --> S[Sign with<br/>PRIVATE key]
    S --> SIG[Signature]
    SIG --> V[Verify with<br/>PUBLIC key]
    M --> V
    V --> OK{Valid?}
    style S fill:#fde2e4,stroke:#e63946
```

A valid signature guarantees three things at the same time:

- **Authenticity**: it comes from whoever holds the private key matching that public key.
- **Integrity**: the message has not been altered (the signature would no longer match).
- **Non-repudiation**: the signer cannot deny having signed it. This is a property HMAC does *not*
  have, because with HMAC the verifier also knows the key and could have produced the tag.

Non-repudiation is what sets a signature apart from a MAC: with a signature, only *one* person in the
world could have produced it.

## Why you sign the hash

Normally you do not sign the entire message, but its **hash** (Ed25519 takes the message directly and hashes it internally):

```text {hl_lines=[2]}
firma = Sign(chiave_privata, H(messaggio))
# 1. efficiency: asymmetric crypto is slow → you sign a 32-byte hash, not a 2 GB file
# 2. signature security inherits from the hash's collision resistance
```

This is also why a broken hash ruins the signature: if an attacker finds two messages with the same
hash (a [collision]({{< relref "post/hashing-e-integrita" >}})), a signature valid for one is valid
for the other too. That is why signatures use SHA-256 or stronger, never SHA-1.

## ECDSA, EdDSA, and the nonce hazard

Elliptic-curve signature algorithms:

- **ECDSA**: the widespread standard. It has one fragile spot: it requires a random value ($k$, a
  nonce) for *every* signature, and that value must be unique and unpredictable.
- **EdDSA (Ed25519)**: designed specifically to eliminate that risk. It is deterministic (the nonce is
  derived from the key and the message), fast, and has short keys. **It is the preferred choice today.**

The nonce hazard in ECDSA is not theoretical:

```text {hl_lines=[2]}
Reused or predictable nonce k in ECDSA → the PRIVATE key can be recovered from signatures
  (this actually happened: game consoles, wallets, keys extracted from signatures with weak k)
→ one more reason to prefer Ed25519, which makes the nonce deterministic and safe by design.
```

Reusing, or even just poorly generating, the nonce $k$ lets an attacker compute the private key from
the public signatures. This has happened to real systems. EdDSA takes the gun out of the implementer's
hands.

## Signing is not encryption

There is a common misconception that signing equals encrypting with the private key. Conceptually,
they are distinct operations with opposite goals: encryption protects *confidentiality* (it hides
data), while signing protects *authenticity and integrity* (it hides nothing; a signed message is in
cleartext). Modern standards treat them as separate primitives. Use a library that exposes explicit
"sign" and "verify" operations, not hand-rolled constructions.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> does "non-repudiation" actually hold up in practice? If someone steals my private key, they can sign on my behalf, so how does a signature prove it was me?</summary>
<p>You have hit on the exact tension between the <em>cryptographic</em> property and the <em>legal/practical</em>
property of non-repudiation, and it is worth separating them because that is where misunderstandings start.
From a cryptographic standpoint, non-repudiation states something precise and true: a valid signature could
<em>only</em> have been produced by whoever held the private key, because nobody else (not even the verifier,
unlike with HMAC) is mathematically able to generate it. That is strong and real: the signature unforgeably
binds a message to a specific private key. But, and here is your point, it binds the message to the
<em>key</em>, not directly to the <em>person</em>. The bridge between "this key" and "this person" is not
cryptographic; it is organisational and rests entirely on the premise that the private key stayed under the
exclusive control of its owner. If that premise breaks (key stolen, copied, used by malware, poorly stored),
then the signature still proves "the key signed this", but no longer "the person intended to sign this".
That is why in practice non-repudiation is not a property that maths hands you on its own; it is the result
of a system built around the key: storage in non-exportable hardware (smartcard, HSM, Secure Enclave) so the
key never leaves the device; usage protection (PIN, biometrics) so holding the device is not enough; and
above all, <em>revocation</em> and <em>timestamping</em> mechanisms. Revocation is decisive: when you suspect
a compromise, you declare the key revoked as of a given date, and from that point on signatures are no longer
accepted; trusted timestamps let you establish whether a signature was produced <em>before</em> revocation
(valid) or after (to be rejected). It is the same PKI logic we will look at in the next chapter. So the
honest answer is: a signature provides robust cryptographic non-repudiation <em>conditional</em> on the
security of the private key, and turning that into reliable real-world non-repudiation requires protecting
the key so that "holding the key" truly coincides with "being the person", plus revocation infrastructure
to handle the cases where that coincidence breaks. That is not a flaw in signatures; it is the boundary
between what cryptography can guarantee (who has the key) and what the system has to guarantee (who the
person is).</p>
</details>
{{< /rawhtml >}}

## Conclusion

Digital signatures give you authenticity, integrity, and non-repudiation: you sign the hash with the
private key, verify with the public key, and Ed25519 is preferable to ECDSA because it removes the
nonce hazard that has already drained real keys. One question still remains from the asymmetric
chapter and from non-repudiation here: *which public key do I trust, and why?* Binding a key to an
identity is the job of PKI, in the next chapter.
