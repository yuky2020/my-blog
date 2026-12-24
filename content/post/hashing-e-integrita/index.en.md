---
title: "Hashing and integrity"
description: "A hash function turns data of any size into a fixed fingerprint. It sounds simple, but the properties that make it cryptographic (collision resistance, the avalanche effect) are subtle, and using the right hash for the right job avoids mistakes that cost dearly."
slug: "hashing-e-integrita"
date: 2026-08-18T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - Hashing
    - Integrity
keywords:
    - funzioni di hash
    - SHA-256
    - SHA-3
    - collisioni
    - effetto valanga
math: true
image: "cover-en.jpg"
toc: true
links:
  - title: "SHA-3 — NIST FIPS 202"
    description: "The standard for the SHA-3 (Keccak) hash family."
    website: https://csrc.nist.gov/pubs/fips/202/final
  - title: "SHA-256 — NIST FIPS 180-4"
    description: "The standard for the SHA-2 hash functions."
    website: https://csrc.nist.gov/pubs/fips/180-4/upd1/final
---

## Why it matters

The AEAD tag in the [previous chapter]({{< relref "post/cifratura-simmetrica-e-aead" >}}) gave us a first
taste of integrity. Now for the fundamental building block: the **cryptographic hash function**. It takes
data of any size and produces a fixed-length fingerprint, the *digest*. It's everywhere: download
verification, [SBOMs and software signing]({{< relref "post/firma-artefatti-sigstore" >}}), structures
like the Merkle trees of [Certificate Transparency]({{< relref "post/certificate-transparency" >}}),
deduplication, blockchains. It looks trivial; the properties that make it *cryptographic* are not.

## The three properties

A hash function is cryptographic if it satisfies three properties, in increasing order of difficulty:

```text {hl_lines=[2,3,4]}
Given a hash h = H(m):
  1. Preimage resistance        → given h, infeasible to find m
  2. Second preimage resistance → given m, infeasible to find m' ≠ m with H(m')=H(m)
  3. Collision resistance       → infeasible to find ANY pair m≠m' with H(m)=H(m')
```

**Collision** resistance is the strongest and the hardest to guarantee: you don't need to find a second
message for *a given one*, only *any pair at all* that collides, and here the birthday paradox works
against you.

## The birthday paradox

If the output has $n$ bits, there are $2^n$ possible values. Naively you'd think you need $2^n$ attempts
to get a collision. In fact, because of the birthday paradox, you only need about:

$$ 2^{n/2} $$

A 256-bit hash therefore gives about $2^{128}$ of security against collisions, not $2^{256}$. That's why
modern hashes use wide outputs (256+ bits): collision resistance is *half* the bit length. A 128-bit hash
would only have $2^{64}$ of margin, which is attackable today.

## The avalanche effect

A good hash function has the **avalanche effect**: changing a single bit of the input changes about *half*
of the output bits, unpredictably.

```text
SHA-256("crittografia")  = fc06e4498a55234c...
SHA-256("Crittografia")  = 40c05bb421be431c...   (only one bit changes between "c" and "C")
```

This makes it impossible to "get closer" to a digest by incremental attempts: there is no correlation
between the distance of the inputs and that of the outputs. It's what makes a hash useful as an unforgeable
fingerprint.

## Which hash to use

```text {hl_lines=[2,3,5]}
General purpose (integrity, signatures, SBOM):
  SHA-256 / SHA-512   → solid, standard, everywhere
  SHA-3 (Keccak)      → different construction (sponge), useful as an independent alternative
AVOID for cryptographic use:
  MD5, SHA-1          → PRACTICAL collisions demonstrated. Broken. Only for non-hostile checksums.
```

MD5 and SHA-1 are not "weak": they are **broken**. Collisions have been built in practice (two different
files with the same hash), so they offer no guarantee at all against an adversary. They must be removed
from every security context.

## The mistake to avoid: a hash does not authenticate

A hash proves that the data *has not changed by accident* or that it matches a known value. It does **not**
prove *who* produced it, nor protect it from an attacker who can change *both* the data *and* the hash. If
you publish `file + H(file)` and an attacker controls the channel, they replace both. To tie integrity to a
secret (authenticity) you need something else: HMAC, the next chapter. And watch out for one very wrong use
we'll cover later: **a plain hash must not be used for passwords**.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if SHA-256 is so solid, why not use it for passwords too instead of dedicated algorithms like Argon2?</summary>
<p>Because for passwords the property you want is the <em>opposite</em> of the one SHA-256 is designed for,
and it's exactly this inversion of goals that makes a general-purpose hash dangerous there. SHA-256 is
built to be <strong>fast</strong>: it has to fingerprint gigabytes of data in an instant and verify
signatures and integrity without slowing anything down. Speed is a virtue when the hash is there for
integrity. But when the hash protects a password, speed becomes the biggest gift you can give the attacker.
Think about what happens when a password database leaks: the attacker has the hashes and wants to recover
the passwords by trying candidates (dictionaries, common passwords, brute force on the short ones). Their
bottleneck is how many attempts per second they can make. With SHA-256, on modern hardware, and worse on
GPUs or purpose-built ASICs, we are talking about <em>billions</em> of hashes per second: a dictionary of
every plausible human password is exhausted in minutes or hours. You used an excellent hash and protected
almost nothing, because its speed works for the attacker. Password hashing algorithms such as Argon2,
bcrypt and scrypt make the deliberately opposite choice: they are <em>slow</em> and, in the case of Argon2
and scrypt, deliberately <em>memory-hard</em>. You can tune them so that a single hash takes, say, a tenth
of a second and needs tens of megabytes of RAM: for you, verifying one login, it's imperceptible, but for
an attacker who has to try billions of candidates it becomes prohibitive in time and hardware cost, and the
memory requirement neutralises exactly the advantage of GPUs, which have many cores but little memory per
core. These algorithms also build in a <em>salt</em>, to stop precomputed attacks (rainbow tables), and an
<em>adjustable cost</em>, to keep pace with improving hardware. In short: SHA-256 answers the question "is
this data intact?" as efficiently as possible; passwords ask the opposite question, "how expensive can I
make guessing?", and there the right answer is an algorithm designed to be slow and hungry for memory.
Using SHA-256 for passwords is not an optimisation, it's using a tool built for the wrong goal. We'll see
this in detail in the chapter on password hashing.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A cryptographic hash function gives a fixed fingerprint with preimage and collision resistance (reduced to
$2^{n/2}$ by the birthday paradox) and the avalanche effect: use SHA-256/SHA-3, never MD5 or SHA-1. But a
hash guarantees integrity, not *authenticity*: it doesn't say who produced the data. To tie it to a shared
secret you need to add a key to the hash. That's HMAC, the next chapter.
