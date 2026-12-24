---
title: "Post-quantum cryptography: getting ready now"
description: "A large enough quantum computer would break RSA and ECC, but not symmetric cryptography. The 'harvest now, decrypt later' threat makes this a current problem even though the machine does not exist yet. What the NIST post-quantum algorithms are and why the hybrid migration has already started."
slug: "crittografia-post-quantum"
date: 2026-10-06T09:00:00+02:00
lastmod: 2026-10-06T09:00:00+02:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - Post-Quantum
    - Future
keywords:
    - post-quantum
    - PQC
    - Kyber
    - ML-KEM
    - harvest now decrypt later
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST Post-Quantum Cryptography"
    description: "The standardisation process for post-quantum algorithms."
    website: https://csrc.nist.gov/projects/post-quantum-cryptography
  - title: "ML-KEM — FIPS 203"
    description: "The standard for post-quantum key encapsulation (formerly Kyber)."
    website: https://csrc.nist.gov/pubs/fips/203/final
---

## Why it matters

All the [asymmetric cryptography]({{< relref "post/crittografia-asimmetrica" >}}) in this series (RSA,
ECC, Diffie-Hellman, signatures) rests on problems that classical computers cannot solve:
integer factorisation and discrete logarithms. A large enough **quantum computer**, however, would
solve them using Shor's algorithm, shattering RSA and ECC. A machine at that scale does not exist yet.
Still, the problem is *already here today*, and this chapter closes the series by explaining why and
what to do about it.

## What breaks and what does not

A crucial distinction that often gets muddled:

```text {hl_lines=[2,4]}
Crittografia ASIMMETRICA (RSA, ECC, DH, firme)
  → algoritmo di Shor: ROTTA da un computer quantistico grande
Crittografia SIMMETRICA (AES) e HASH (SHA-2/3)
  → algoritmo di Grover: solo DIMEZZA la sicurezza → AES-256 resta solido (= 128 bit post-quantum)
```

Quantum computing does not "break everything". Against symmetric crypto, Grover's algorithm only
halves the effective key strength: doubling the key size (using AES-256) keeps you safe. What
falls is **asymmetric** cryptography, the exact mechanisms that establish keys and prove identity. That is where we need
new math.

## "Harvest now, decrypt later"

Why worry if the machine does not exist? For one reason that makes the threat *present*:

```mermaid
flowchart LR
    T1["Today"] -->|adversary records<br/>encrypted traffic| STORE[("Archive<br/>2026 traffic")]
    STORE --> T2["In N years:<br/>quantum computer"]
    T2 -->|retroactively decrypts<br/>what was exchanged with ECC/RSA| LEAK["2026 data<br/>exposed"]
    style LEAK fill:#fde2e4,stroke:#e63946
```

A well-resourced adversary can **record encrypted traffic today** and store it, waiting for the
machine that will decrypt it tomorrow. Anything that needs to stay secret *for many years* (state secrets,
medical records, intellectual property) is already at risk today, even if quantum computers arrive
ten years from now. That is why migration cannot wait until the threat is operational.

## The new algorithms

NIST has standardised the first **post-quantum (PQC)** algorithms, based on mathematical problems
(mostly lattices) believed to be hard even for quantum computers:

- **ML-KEM** (formerly **Kyber**, FIPS 203): for key exchange/encapsulation, replacing
  (EC)DH.
- **ML-DSA** (formerly **Dilithium**, FIPS 204) and **SLH-DSA** (SPHINCS+, hash-based): for signatures,
  replacing ECDSA/RSA.

Their keys and messages are larger than their elliptic-curve predecessors, which adds overhead to bandwidth and handshakes.
That makes migration an engineering effort, not a simple library swap.

## The hybrid migration has already started

The transition is not waiting: it is **already underway**, in hybrid form. The cautious approach combines the
old and the new in a single exchange:

```text {hl_lines=[2]}
Scambio di chiavi ibrido:  ECDHE (classico)  +  ML-KEM (post-quantum)
  → il segreto deriva da ENTRAMBI: sei sicuro se almeno uno regge
  → protegge dal quantistico futuro E da eventuali debolezze dei nuovi algoritmi (ancora giovani)
```

Browsers and TLS libraries are already deploying hybrid key exchanges: that way, the forward secrecy from the
[key exchange chapter]({{< relref "post/scambio-chiavi-forward-secrecy" >}}) also becomes
*post-quantum*, and traffic recorded today stays protected tomorrow. What you can do: use
**AES-256** where longevity matters, favour libraries that support hybrid exchanges, and know *where* you use
asymmetric cryptography (crypto-agility) so you can update it when the time comes.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if quantum computers capable of breaking RSA do not exist yet and may still be many years away, is investing in post-quantum migration now just premature alarmism?</summary>
<p>It only looks premature if you stare at the date when the machine becomes operational; it becomes obviously
urgent as soon as you look at the three timelines that have to be <em>added together</em>, an argument known as
"Mosca's theorem". The right question is not "when will the quantum computer arrive?" but "for how many years
does my data need to stay secret, and how long will it take me to migrate?". Call X the years of
confidentiality required for the data I encrypt today, Y the years my organisation needs to actually
migrate all its cryptography (historically very long: think of how long it took to drop
SHA-1), and Z the years remaining until a useful quantum computer exists. If X + Y > Z, you are already late: the data
you are protecting right now will still be sensitive when the machine arrives, yet you will have migrated too
late. And this is where the "harvest now, decrypt later" threat comes in and dismantles the alarmism argument:
the attack does not require a quantum computer to exist <em>now</em>, it only requires an adversary to record
encrypted traffic <em>now</em> and keep it. Capture happens today, decryption happens tomorrow, so
for any data that must remain confidential past the machine's estimated arrival, the risk window is
<em>already open</em>, not opening in the future. For an ephemeral message that stops mattering in an
hour, ignoring post-quantum is reasonable; for state secrets, medical records, long-lived keys and
intellectual property, the exposure is real right now. There is also an engineering-prudence argument that makes
migration sensible regardless of dates: adopting <em>hybrid</em> exchanges today (classical + post-quantum together)
carries almost no downside. If the new algorithms turn out to have weaknesses, the classical one still protects you;
if the classical one falls to quantum computers, the new one protects you. Meanwhile you build <em>crypto-agility</em>,
the ability to know where you use cryptography and swap it quickly, which is valuable on its own regardless of quantum
hardware. In short: it is not alarmism, it is planning calibrated to data longevity. Anyone handling only short-lived
data can wait; anyone handling long-term secrets who knows how slow a real migration is should have
started already, because the adversary may have already started collecting.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A quantum computer would break asymmetric cryptography (RSA, ECC, DH, signatures) but not strong symmetric crypto
(AES-256): the "harvest now, decrypt later" threat makes the problem current, and the answer is
NIST's post-quantum algorithms (ML-KEM, ML-DSA) deployed in hybrid form, starting today. That wraps up the
**Applied cryptography** series: from the building blocks (encrypting, verifying, authenticating) up to trust and
the future. The common thread stays the same as in chapter one: do not invent your own crypto, pick the
right primitives, and understand them well enough to spot when something is off.
