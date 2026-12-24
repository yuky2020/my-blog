---
title: "Stealing a token with a stopwatch"
description: "A comparison that stops at the first wrong character reveals the secret through response time. The lab steals a token and shows what changes with compare_digest."
slug: "rompere-cronometro"
date: 2026-12-23T18:50:00+01:00
lastmod: 2026-12-23T18:50:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - timing attack
    - compare_digest
    - constant time
image: "cover-en.jpg"
toc: true
links:
  - title: "Python: hmac.compare_digest"
    description: "The function and its limits."
    website: https://docs.python.org/3/library/hmac.html
  - title: "Remote timing attacks are practical"
    description: "Brumley and Boneh, 2003."
    website: https://crypto.stanford.edu/~dabo/papers/ssl-timing.pdf
---

## The problem: a diligent comparison

An API receives a token and compares it with the correct one, one character at a time. At the first wrong
character it stops, because carrying on would be wasted work.

It's the most natural way to write a comparison. It's also a way of telling the attacker how many characters
they got right: the more are correct, the longer the program takes to say no.

## From time to token

A token of 16 hex digits has 16¹⁶ combinations, a twenty-digit number. But if each character can be checked on
its own, 16 attempts per position are enough.

```mermaid
flowchart LR
    P["ico:attaccante Try<br/>9a______"] --> C{"1st character<br/>right?"}
    C -- "no" --> V["ico:orologio Fast<br/>response"]
    C -- "yes" --> D{"2nd character<br/>right?"}
    D -- "no" --> L["ico:orologio Slightly<br/>slower response"]
    style L fill:#fde2e4,stroke:#e63946
```

The difference is a few billionths of a second, far less than the noise of a computer that's busy with other
things. So the measurement is repeated hundreds of times and you take the **median**, which ignores absurd
values. Also, the sixteen candidates are tried in rotation. If the computer slows down for a moment, it slows
down for all of them.

## Lab

The program steals a token from three different comparisons: the naive loop, the `==` operator and
`hmac.compare_digest`. Save as `cronometro.py`:

```python
import hmac
import secrets
from statistics import median
from time import perf_counter_ns

ALFABETO = "0123456789abcdef"
SEGRETO = secrets.token_hex(8)


def ingenuo(a, b):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x != y:
            return False  # exits at the first mismatch
    return True


def tempi(confronta, tentativi, giri):
    """Alterna i tentativi: un rallentamento li colpisce tutti."""
    misure = {t: [] for t in tentativi}
    for _ in range(giri):
        for t in tentativi:
            t0 = perf_counter_ns()
            for _ in range(20):
                confronta(t, SEGRETO)
            misure[t].append(perf_counter_ns() - t0)
    return {t: median(m) for t, m in misure.items()}


def attacca(confronta, giri=300):
    noto = ""
    while len(noto) < 16:
        prove = [(noto + c).ljust(16, "_") for c in ALFABETO]
        if len(noto) == 15:  # the last one comes from the yes/no
            noto = next((p for p in prove if confronta(p, SEGRETO)), noto + "?")
            break
        t = tempi(confronta, prove, giri)
        noto = max(t, key=t.get)[:len(noto) + 1]
    return noto


print("segreto:       ", SEGRETO)
for nome, f in [("ingenuo", ingenuo), ("==", str.__eq__), ("compare_digest", hmac.compare_digest)]:
    trovato = attacca(f)
    giusti = next((i for i in range(16) if trovato[i] != SEGRETO[i]), 16)
    print(f"{nome:15}", trovato, f"primi {giusti} giusti")
```

Run it with `python3 cronometro.py`:

```text
segreto:        7288a4660a1cf3c1
ingenuo         7288a4660a1cf3c1 primi 16 giusti
==              4237f599d4d523b? primi 0 giusti
compare_digest  44bd76ba83f39dc? primi 0 giusti
```

The naive loop hands over the whole token in a fraction of a second. The other two don't: the attack is already
guessing at random on the first character.

## Be careful reading the second result

It would be easy to conclude that `==` is fine. The program doesn't prove it. It proves that *this* attack, on
*this* computer, with sixteen characters, sees no difference.

The `==` operator compares memory blocks with very fast instructions that work on several bytes at once. With
longer strings, another processor or better measurements the result can change. Nobody promises otherwise.
`compare_digest` is the only one of the three written specifically not to depend on the content.

## The fix

```python
import hmac

if hmac.compare_digest(ricevuto.encode(), atteso.encode()):
    ...
```

It always goes through everything, even if the first character is wrong. Every language has an equivalent:
`crypto.timingSafeEqual` in Node.js, `subtle.ConstantTimeCompare` in Go, `hash_equals` in PHP.

The length can still leak. That's why people often compare the HMACs of the two values, which are always the
same length. The full reasoning is in
[HMAC and message authentication]({{< relref "post/hmac-autenticazione-messaggi" >}}).

## What is simplified

- **There's no network.** The attacker measures inside the same program. Across the Internet the noise is
  huge, and a difference of a few nanoseconds is often out of reach. Not always, though: in 2003 Brumley and
  Boneh recovered a web server's private key by measuring timings over a local network.
- **Nobody limits the attempts.** A request limit makes the attack much slower, but doesn't fix the
  comparison.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> and if I add a random delay to every response?</summary>
<p>Random noise is removed with statistics. If the delay always has the same distribution, it adds the same
amount on average to every attempt, and the difference is still underneath. The attacker will have to take more
measurements. Meanwhile you've slowed the service down for all the honest users.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

The program only answered "no", and it was the right answer. The information was in *when* it gave it.

In the [last chapter]({{< relref "post/rompere-unicode-sosia" >}}) nothing is measured. You look at the screen,
and the screen lies.
