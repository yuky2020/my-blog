---
title: "Proving a secret without saying even a piece of it"
description: "Zero-knowledge proofs look impossible until you do one. A coin, twenty rounds and a prime number are enough."
slug: "moda-conoscenza-zero"
date: 2026-12-24T08:54:00+01:00
lastmod: 2026-12-24T08:54:00+01:00
categories:
    - Cryptography
tags:
    - "Zero-knowledge"
    - "Cryptography"
    - "Python"
keywords:
    - "zero-knowledge proof"
    - "Schnorr"
    - "prova interattiva"
    - "zk"
image: "cover-en.jpg"
toc: true
links:
  - title: "Zero-knowledge proof"
    description: "The history of the idea, from the 1980s."
    website: https://en.wikipedia.org/wiki/Zero-knowledge_proof
---

## The problem: "trust me, I know it"

Anna knows a secret number. Bruno wants proof. If Anna reveals it, the secret is finished. If she doesn't reveal it, how can Bruno believe her?

A **zero-knowledge proof** convinces Bruno, and at the end he knows **nothing** more. He can't even tell Carla about it in a credible way.

## The cave

The classic explanation is a ring-shaped cave with a locked door at the back. Anna says she has the key. She goes in alone and takes a side at random. Bruno comes to the entrance and shouts: "come out on the right!".

If Anna has the key, she can always obey. If she is bluffing, she only manages it when by luck she was already on the right side: one time in two. After twenty rounds without a mistake, luck is no longer an explanation.

```mermaid
sequenceDiagram
    participant A as User Anna
    participant B as User Bruno
    A->>B: 1. commitment R
    B->>A: 2. coin: 0 or 1
    A->>B: 3. response s
    Note over B: checks,<br/>and start again
```

The order is everything. Anna commits **before** she knows the coin. If she knew it, she could prepare the right answer without having the secret.

## Lab

The cave made of numbers. Anna knows `segreto`, everyone knows `pubblico`, and going from the second to the first, with big enough numbers, is infeasible. The impostor tries to guess the coin. Our numbers are small: they are there to understand, not to
protect. Save it as `grotta.py`:

```python
import random
import secrets

P = 2**127 - 1                       # a prime number
G = 3
ORDINE = P - 1

segreto = secrets.randbelow(ORDINE)  # only Anna knows it
pubblico = pow(G, segreto, P)        # everyone knows it

def controlla(R, sfida, s):
    return pow(G, s, P) == R * pow(pubblico, sfida, P) % P

def anna(rng):
    r = secrets.randbelow(ORDINE)
    R = pow(G, r, P)                              # 1. commitment
    sfida = rng.randrange(2)                      # 2. the verifier's coin
    return R, sfida, (r + sfida * segreto) % ORDINE   # 3. response

def impostore(rng):
    scommessa = rng.randrange(2)                  # has to guess the coin beforehand
    s = secrets.randbelow(ORDINE)
    R = pow(G, s, P) * pow(pubblico, -scommessa, P) % P
    return R, rng.randrange(2), s

rng = random.Random(9)
print("giri   Anna convince   l'impostore convince")
for giri in (1, 5, 10, 20):
    N = 2000
    a, b = (sum(all(controlla(*chi(rng)) for _ in range(giri))
                for _ in range(N)) / N for chi in (anna, impostore))
    print(f"{giri:4}   {a:13.0%}   {b:20.2%}   (teoria {0.5 ** giri:.4%})")

# If Anna reuses the same r with two different challenges, the secret comes out
r = secrets.randbelow(ORDINE)
s0, s1 = r, (r + segreto) % ORDINE
print("\nstesso r usato due volte, segreto ricavato:", (s1 - s0) % ORDINE == segreto)
```

Run it with `python3 grotta.py`:

```text
giri   Anna convince   l'impostore convince
   1            100%                 50.35%   (teoria 50.0000%)
   5            100%                  2.55%   (teoria 3.1250%)
  10            100%                  0.10%   (teoria 0.0977%)
  20            100%                  0.00%   (teoria 0.0001%)

stesso r usato due volte, segreto ricavato: True
```

Anna always convinces. The impostor one time in two with one round, three in a hundred with five, and with twenty rounds none of the two thousand trials. In theory one in a million.

## Why Bruno learns nothing

Here is the most beautiful argument. Look at the `impostore` function: when it gets the coin right, it produces a **perfectly valid conversation without knowing the secret**.

So a transcript of the conversation contains no information about the secret, because anyone could manufacture an identical one by choosing the coin themselves. What convinces Bruno isn't the text. It is the fact that he tossed the coin himself, live.

## The fatal mistake

The last line shows what happens if Anna uses the same random number twice. Two responses, one subtraction, and the secret comes out. It is the same mistake you see in
[Two signatures, one private key]({{< relref "post/rompere-ecdsa-nonce" >}}).

## What it is for

- **Digital signatures.** Replace the coin with a cryptographic hash, which nobody can steer, and the conversation becomes a single message. Schnorr signatures, used in the chapter on passkeys, are born this way.
- **Delegated computation.** "I ran this huge program and the result is 7, here is a short proof". It is the part people talk about most, especially in blockchains. The techniques are far more complicated, but the game is the same.
- **Identity.** "I am over eighteen", without envelopes and without a recognisable signature. It is the way past the limits seen in the previous chapter.

A proof demonstrates exactly the written sentence, nothing more. "I know the secret for this key" doesn't mean "I am Anna". The most serious mistakes in these systems are often in the sentence being proved, not in the maths.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So is it a hundred percent true?</summary>
<p>No: there remains a probability of cheating, which you choose. With twenty rounds it is one in a million, with a hundred and twenty-eight it is so small that it makes more sense to worry about the computer breaking.</p>
</details>
{{< /rawhtml >}}

## Conclusion

To prove something you usually show your cards. Here you prove that you can win, every time, whatever card comes out.

The series ends here. Ten buzzwords, and underneath almost always a simple idea: sign a challenge, keep a journal, accept a small error. Fashion passes, those stay.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
