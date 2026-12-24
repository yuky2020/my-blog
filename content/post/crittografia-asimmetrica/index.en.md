---
title: "Asymmetric cryptography: RSA and ECC"
description: "Two mathematically linked keys: a public one you hand out, a private one you guard. It solves the problem of sharing a secret with someone you have never met. How RSA and elliptic curves work, why ECC wins on key size, and why asymmetric crypto does not replace symmetric crypto."
slug: "crittografia-asimmetrica"
date: 2026-09-08T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - RSA
    - ECC
keywords:
    - crittografia asimmetrica
    - RSA
    - curve ellittiche
    - chiave pubblica
    - trapdoor
math: true
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-56B — RSA"
    description: "Recommendations for public-key cryptography based on RSA."
    website: https://csrc.nist.gov/pubs/sp/800/56/b/r2/final
  - title: "SafeCurves"
    description: "Security criteria for choosing elliptic curves."
    website: https://safecurves.cr.yp.to/
---

## Why it matters

Everything in the series so far has relied on **shared keys**: to encrypt, verify or authenticate, both
parties already had to hold the same secret. But how do you share that secret with a server
you have never contacted, over a hostile network, *before* you have a secure channel? That is the key
distribution problem, and for decades it had no practical solution.
**Asymmetric cryptography** (public-key cryptography) solves it with a radical idea: two different
keys that are mathematically linked.

## Two keys, one pair

```mermaid
flowchart LR
    GEN["Generation"] --> PUB["Public key<br/>you share it with everyone"]
    GEN --> PRIV["Private key<br/>you guard it, secret"]
    PUB -->|encrypts / verifies signature| OP["Operations"]
    PRIV -->|decrypts / signs| OP
    style PRIV fill:#fde2e4,stroke:#e63946
```

The two keys are mathematically linked, yet in practice you cannot derive the private key from the public one. Two
mirror-image uses:

- **Encryption**: anyone encrypts with your *public* key; only you, with the *private* key, can decrypt.
- **Signing**: you sign with your *private* key; anyone can verify with the *public* key. (The chapter on signatures
  goes deeper into this.)

You could put your public key on a billboard: security depends entirely on keeping the private key secret.

## The trapdoor function

The mathematical core is a **trapdoor function**: easy to compute in one direction, infeasible
in reverse *unless* you hold a piece of secret information (the private key). RSA builds it
on integer factorisation:

$$ n = p \times q $$

Multiplying two large primes $p$ and $q$ is trivial; **factoring** $n$ to recover them is infeasible if
$n$ is large enough. The public key uses $n$; the private key relies on knowing $p$ and $q$. ECC
instead relies on the hardness of the *elliptic-curve discrete logarithm problem*: a different problem, same idea:
easy forward, infeasible backward.

## RSA versus ECC

```text {hl_lines=[2,3]}
Sicurezza equivalente a ~128 bit simmetrici:
  RSA  → chiave di ~3072 bit
  ECC  → chiave di ~256 bit   (curva P-256, o Curve25519)
→ ECC ottiene la stessa sicurezza con chiavi molto più piccole: meno banda, meno CPU.
```

At the same security level, ECC uses *much* shorter keys: faster operations, less data on the wire,
ideal for mobile devices and network traffic. That is why modern systems prefer elliptic curves
(Curve25519, P-256), leaving RSA to environments where it is already entrenched. Either way:
use adequate key sizes (RSA ≥ 3072 bits, well-known safe curves) and established libraries.

## Asymmetric does NOT replace symmetric

A common misconception. Asymmetric cryptography is **slow** and only suited to small payloads, and nobody
encrypts a file or a TLS stream with RSA. In practice, systems use a **hybrid** model:

```text {hl_lines=[2,3]}
Modello ibrido (quello reale, es. TLS):
  1. asimmetrica → concorda/consegna una CHIAVE di sessione simmetrica (piccolo dato)
  2. simmetrica  → cifra tutti i dati veri con AES-GCM (veloce)
→ l'asimmetrica risolve la distribuzione della chiave, la simmetrica fa il lavoro pesante.
```

Asymmetric crypto establishes the shared secret; then symmetric crypto takes over. The two worlds are
complementary, not competing, and that is exactly how
[TLS]({{< relref "post/tls-deep-dive" >}}) works.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the public key is all you need to encrypt, how does the recipient know it is really mine and not an impostor's in the middle?</summary>
<p>You have put your finger on the real limit of public-key cryptography: it brilliantly solves
<em>distributing</em> the secret, but on its own it does not solve the <em>authenticity</em> of the public key
itself, and without that the whole construction is vulnerable to a man-in-the-middle attack. The scenario is
exactly what you described: you want to encrypt a message for me, but on a hostile network an attacker intercepts the
exchange and hands you <em>their</em> public key, claiming it is mine. You happily encrypt
with it, they decrypt with their own private key, read (or alter) the message, re-encrypt it with my
real public key and forward it to me: neither of us notices a thing. The asymmetric math
worked flawlessly; it just protected a conversation with the wrong person. Notice that the problem is not
cryptographic, it is a <em>trust</em> problem: how do I bind a public key to a real identity I trust?
There are two families of answers, and both are covered in later chapters of this series.
The first is <strong>PKI</strong> (public key infrastructure): a trusted third party, the Certificate
Authority, signs a certificate stating "this public key belongs to this domain/identity";
you trust the key because you trust the CA that signed it, and the chain of trust leads back to
roots your system already knows. That is the model behind the web and TLS. The second is
<em>out-of-band</em> verification or distributed trust: manually comparing the key's fingerprint
over an independent channel (as you do, maybe without realizing it, when accepting an SSH host fingerprint
on first login) or web-of-trust models like classic PGP. Either way, the takeaway is that asymmetric cryptography
shifts the problem from "sharing a secret" to "authenticating a public key", which is a more
manageable problem but still not a trivial one, and must be solved explicitly with PKI or fingerprint verification. A
public key whose origin you cannot verify is not security yet: it is security waiting for a
trusted identity to anchor to.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Asymmetric cryptography uses two keys linked by a trapdoor function (RSA on factorisation,
ECC on the discrete logarithm problem): it solves secret distribution, with ECC preferred for its
shorter keys, and it is used in a hybrid model because it is slow. Encrypting with a public key, though, is not the best
way to agree on a shared secret: there is a cleaner mechanism that also gives you a
valuable property called forward secrecy. That is key exchange, in the next chapter.
