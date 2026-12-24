---
title: "Two signatures, one private key"
description: "In ECDSA one repeated number is enough to compute the private key. It happened to the PlayStation 3. The lab recovers it from two signatures and forges a third."
slug: "rompere-ecdsa-nonce"
date: 2026-12-23T18:20:00+01:00
lastmod: 2026-12-23T18:20:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - ECDSA
    - reused nonce
    - RFC 6979
    - PlayStation 3
image: "cover-en.jpg"
toc: true
links:
  - title: "RFC 6979"
    description: "ECDSA with k derived from the message."
    website: https://www.rfc-editor.org/rfc/rfc6979
  - title: "Console Hacking 2010"
    description: "The talk at 27C3."
    website: https://media.ccc.de/v/27c3-4087-en-console_hacking_2010
  - title: "PuTTY: vuln-p521-bias"
    description: "The flaw in P-521 keys."
    website: https://www.chiark.greenend.org.uk/~sgtatham/putty/wishlist/vuln-p521-bias.html
---

## The problem: a perfect signature, used twice

At the end of 2010, at a conference in Berlin, a group of researchers showed how to sign software for the
PlayStation 3 as if they were Sony. They hadn't stolen the key. They had **computed** it, starting from
signatures anyone had.

The algorithm was ECDSA, the same one many TLS certificates still use today. It was sound. The mistake was in a
number that was supposed to change with every signature, and was always the same.

## The number nobody looks at

To sign a message, ECDSA uses the private key `d` and a random number `k`, new every time. The signature is a
pair of values:

- `r` depends only on `k`;
- `s = (h + r·d) / k`, where `h` is the hash of the message. The maths is done modulo a public prime `n`.

Whoever receives the signature knows `r`, `s` and `h`. `d` and `k` are missing: one equation, two unknowns. It
can't be solved.

Now let's sign a second message with the same `k`:

```text
s1 = (h1 + r·d) / k
s2 = (h2 + r·d) / k
```

Two equations, two unknowns. It's school algebra: subtract the second from the first and `d` disappears.

```text
k = (h1 − h2) / (s1 − s2)
d = (s1·k − h1) / r
```

```mermaid
flowchart LR
    F1["ico:documento Signature 1<br/>r, s1"] --> X["ico:lente Same r?"]
    F2["ico:documento Signature 2<br/>r, s2"] --> X
    X -- "yes" --> K["k"]
    K --> D["ico:chiave Private<br/>key"]
    style D fill:#fde2e4,stroke:#e63946
```

The clue is in plain sight: if two signatures from the same key have the same `r`, the damage is done.

## Lab

Save as `nonce.py`. The first functions are ECDSA on the P-256 curve, written from scratch. The actual attack is
two lines near the end:

```python
import hashlib
import secrets

# Curve P-256: public parameters
P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
G = (0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
     0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)


def somma(a, b):
    if a is None or b is None:
        return a or b
    if a[0] == b[0] and (a[1] + b[1]) % P == 0:
        return None
    if a == b:
        m = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, P) % P
    else:
        m = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (m * m - a[0] - b[0]) % P
    return x, (m * (a[0] - x) - a[1]) % P


def per(k, punto):
    r = None
    while k:
        if k & 1:
            r = somma(r, punto)
        punto, k = somma(punto, punto), k >> 1
    return r


def h(msg):
    return int.from_bytes(hashlib.sha256(msg).digest())


def firma(d, msg, k):
    r = per(k, G)[0] % N
    return r, pow(k, -1, N) * (h(msg) + r * d) % N


def verifica(Q, msg, r, s):
    w = pow(s, -1, N)
    return somma(per(h(msg) * w % N, G), per(r * w % N, Q))[0] % N == r


# The manufacturer: secret key d, public key Q
d = secrets.randbelow(N - 1) + 1
Q = per(d, G)

# The mistake: the same k for two signatures
k = secrets.randbelow(N - 1) + 1
m1, m2 = b"aggiornamento 1.0", b"aggiornamento 1.1"
r1, s1 = firma(d, m1, k)
r2, s2 = firma(d, m2, k)
print("firme valide:  ", verifica(Q, m1, r1, s1), verifica(Q, m2, r2, s2))
print("r identico:    ", r1 == r2)

# The attacker only has messages and signatures
k_trovato = (h(m1) - h(m2)) * pow(s1 - s2, -1, N) % N
d_trovato = (s1 * k_trovato - h(m1)) * pow(r1, -1, N) % N
print("chiave trovata:", d_trovato == d)

# And now signs whatever they like
falso = b"aggiornamento 6.6.6"
r, s = firma(d_trovato, falso, secrets.randbelow(N - 1) + 1)
print("falso accettato:", verifica(Q, falso, r, s))
```

Run it with `python3 nonce.py`:

```text
firme valide:   True True
r identico:     True
chiave trovata: True
falso accettato: True
```

Both signatures are valid, so no test would have noticed. After the attack the signature on the fake update is
valid too, and the verifier has no way to tell it apart.

## The fix

A good generator lowers the risk, but doesn't protect against a bug or a virtual machine restored from a
snapshot, which can repeat the same numbers. Better to take randomness out of the formula.

**RFC 6979** derives `k` from the private key and the message, with an HMAC. Different messages give different
`k` values, always. **Ed25519** follows the same idea from the start, and for a new project it's a good choice.

You don't even need an exact repeat. In 2024 it turned out that PuTTY, with P-521 keys, generated `k` with the
top 9 bits always zero. About 60 signatures were enough to recover the private key.

## What is simplified

- **The curve is written to be read.** It isn't constant time and doesn't check its input. For real code you
  use a library.
- **The repeated `k` is deliberate.** With proper random numbers, a repeat on P-256 doesn't happen.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I sign the same message twice with the same k, do I lose the key?</summary>
<p>No. The two signatures are identical, so the second equation is a copy of the first and adds nothing. That's
what happens with RFC 6979: same message, same <code>k</code>, same signature. The danger appears when
<code>k</code> stays the same and the message changes.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

The security of a 256-bit key depended on a second number, which looked like a detail in the code. How
signatures work when everything goes right is in
[Digital signatures]({{< relref "post/firme-digitali" >}}).

In the [next chapter]({{< relref "post/rompere-padding-oracle" >}}) you don't even need an equation: a server
that answers yes or no is enough.
