---
title: "Predicting the next code: 624 numbers and randomness is over"
description: "Python's random module looks random, but after 624 outputs you can copy its state and know all the following ones. The lab guesses a thousand out of a thousand."
slug: "rompere-numeri-casuali"
date: 2026-12-23T18:10:00+01:00
lastmod: 2026-12-23T18:10:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - Mersenne Twister
    - random numbers
    - Python secrets
    - CSPRNG
image: "cover-en.jpg"
toc: true
links:
  - title: "Python: random"
    description: "With the warning not to use it for security."
    website: https://docs.python.org/3/library/random.html
  - title: "Python: secrets"
    description: "The right module for tokens and passwords."
    website: https://docs.python.org/3/library/secrets.html
---

## The problem: a code that looks random

A site has to generate password recovery codes. Someone writes `random.getrandbits(32)` and looks at the
result: `7ae92876`, `4e0fe584`, `8f0cdb8a`. No visible pattern, no repeats. Looks done.

An attacker requests 624 codes for their own account. From that moment they know all the following ones,
including the one the site is about to send to you.

## Random doesn't mean unpredictable

Python's `random` module uses an algorithm from 1997, the **Mersenne Twister**. It's excellent for simulations
and games: uniform distribution, fast, and a period so long it will never repeat.

But it's a machine with no surprises. It has an internal state of 624 32-bit numbers. On each request it takes
one, scrambles it and hands it over. Once the 624 are used up, it computes the next ones from the old ones.
Whoever knows the state knows the future.

```mermaid
flowchart LR
    ST["ico:ingranaggi Internal state<br/>624 numbers"] -- "scramble" --> U["ico:documento Visible<br/>code"]
    U -- "scramble in reverse" --> C["ico:attaccante Copy<br/>of the state"]
    C --> F["ico:orologio Future codes"]
    style C fill:#fde2e4,stroke:#e63946
```

## The scrambling can be undone

Before coming out, every number goes through four shift-and-XOR operations. They're there to improve the
distribution, not to hide anything, and none of them loses information.

Take `y = x ^ (x >> 18)`. The top 18 bits of `y` are identical to those of `x`, because the shift only brought
zeros there. Knowing those you get the next bits, and so on. The same goes for the other three steps.

So every code seen gives back one exact number of the state. With 624 consecutive codes the state is complete.

## Lab

Save as `dadi.py`:

```python
import random


def annulla_destra(y, s):
    x = y
    for _ in range(32 // s + 1):
        x = y ^ (x >> s)
    return x


def annulla_sinistra(y, s, maschera):
    x = y
    for _ in range(32 // s + 1):
        x = y ^ ((x << s) & maschera)
    return x


def stato_da(uscita):
    """Ripercorre al contrario i quattro passaggi finali del generatore."""
    y = annulla_destra(uscita, 18)
    y = annulla_sinistra(y, 15, 0xEFC60000)
    y = annulla_sinistra(y, 7, 0x9D2C5680)
    return annulla_destra(y, 11)


# The site: generates a 32-bit code for every request. We don't know the seed.
sito = random.Random()


def nuovo_codice():
    return f"{sito.getrandbits(32):08x}"


# The attacker requests 624 codes for themselves
visti = [int(nuovo_codice(), 16) for _ in range(624)]

# ...and rebuilds the internal state
copia = random.Random()
copia.setstate((3, tuple(stato_da(v) for v in visti) + (624,), None))

previsti = [f"{copia.getrandbits(32):08x}" for _ in range(1000)]
veri = [nuovo_codice() for _ in range(1000)]
print("previsto:", previsti[:3])
print("vero:    ", veri[:3])
print("indovinati:", sum(a == b for a, b in zip(previsti, veri)), "su 1000")
```

Run it with `python3 dadi.py`:

```text
previsto: ['5f384a30', '20b65fe6', 'e0007c93']
vero:     ['5f384a30', '20b65fe6', 'e0007c93']
indovinati: 1000 su 1000
```

A thousand out of a thousand. It isn't an estimate: it's the same generator, in two synchronised copies. The
seed was never searched for, so choosing a better one wouldn't have helped.

## The fix

```python
import secrets

codice = secrets.token_urlsafe(32)
```

The `secrets` module asks the operating system for numbers, and it uses a **cryptographic** generator: even
after seeing billions of outputs, you can't work back to the state. The rule is simple. If someone gains
something by guessing the number, use `secrets`.

In other languages the name changes, the trap doesn't: `Math.random()` in JavaScript should be replaced with
`crypto.getRandomValues()`, `java.util.Random` with `SecureRandom`.

## What is simplified

- **The codes are consecutive and complete.** On a real site other users consume numbers in between. The attack
  gets more laborious, not impossible.
- **Each code shows the full 32 bits.** If only part of it is visible, you need more samples and a system of
  equations.
- **32 bits are few anyway** for a recovery code, even with a perfect generator.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> is it enough to reseed the generator often with the current time?</summary>
<p>No, it makes it worse. The time of a request is known to a good approximation. A day has about 86 million
milliseconds: trying them all as seeds is a quick job for an ordinary computer. Before you needed 624 codes,
this way one is enough.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

A statistical generator answers the question "are these numbers well distributed?". For a secret the question is
a different one: "can whoever has seen them compute the next one?".

In the [next chapter]({{< relref "post/rompere-ecdsa-nonce" >}}) the random number is excellent, but it gets
used twice. That alone is enough to lose a private key.
