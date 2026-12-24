---
title: "Key exchange and forward secrecy"
description: "Diffie-Hellman lets two parties agree on a shared secret while talking over a public channel, without ever transmitting it. With ephemeral keys you get forward secrecy: stealing today's key doesn't decrypt yesterday's sessions. The mechanism that really protects conversations over time."
slug: "scambio-chiavi-forward-secrecy"
date: 2026-09-15T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - Diffie-Hellman
    - Forward Secrecy
keywords:
    - key exchange
    - Diffie-Hellman
    - ECDH
    - forward secrecy
    - ephemeral
math: true
image: "cover-en.jpg"
toc: true
links:
  - title: "Diffie-Hellman — RFC 7919"
    description: "Standard parameters for Diffie-Hellman key exchange."
    website: https://www.rfc-editor.org/rfc/rfc7919
  - title: "Curve25519"
    description: "The reference curve for modern ECDH key exchange."
    website: https://cr.yp.to/ecdh.html
---

## Why it matters

[Asymmetric cryptography]({{< relref "post/crittografia-asimmetrica" >}}) can deliver a session key by
encrypting it with the recipient's public key. It works, but it has a serious flaw: if one day the private key
leaks, an attacker who had *recorded* all past traffic can now decrypt *all of it*, retroactively. The
**Diffie-Hellman** key exchange offers a better way to agree on a secret and, in its ephemeral form, removes
exactly this risk.

## Diffie-Hellman: a secret that never travels

The idea is counter-intuitive: two parties agree on a shared secret *while talking over a public channel*,
without ever transmitting the secret. The colour metaphor:

```mermaid
flowchart TD
    A[Alice: secret<br/>colour a] -->|mixes with public<br/>base| AM[Sends A = mix]
    B[Bob: secret<br/>colour b] -->|mixes with public<br/>base| BM[Sends B = mix]
    AM --> S[Alice computes:<br/>B mixed with a]
    BM --> S2[Bob computes:<br/>A mixed with b]
    S --> SEG[Same shared secret]
    S2 --> SEG
    style SEG fill:#fde2e4,stroke:#e63946
```

Each one combines their own secret with the public value received from the other and arrives at the *same*
result. An observer sees the public values exchanged but can't rebuild the secret: the discrete logarithm
problem protects it. In mathematical form, with base $g$ and prime modulus $p$:

$$ (g^a \bmod p)^b \equiv (g^b \bmod p)^a \equiv g^{ab} \bmod p $$

Alice and Bob compute the same $g^{ab}$; the observer only has $g^a$ and $g^b$ and can't derive it. The
elliptic curve version, **ECDH** (with Curve25519), does the same with short, fast keys and is the one used
today.

## The real prize: forward secrecy

Here's the leap. If the keys $a$ and $b$ are **ephemeral** (generated fresh for every session and thrown away
right after) you get **forward secrecy** (or perfect forward secrecy):

```text {hl_lines=[3]}
Static delivery key (RSA):        I record traffic today, steal the key in 2 years → I decrypt EVERYTHING
EPHEMERAL Diffie-Hellman (ECDHE): every session has a new secret, already destroyed
  → stealing today's key does NOT decrypt past sessions: their secrets no longer exist
```

Forward secrecy breaks the link between a future compromise and past conversations. That's why modern
[TLS]({{< relref "post/tls-deep-dive" >}}) (1.3) uses *only* ephemeral exchanges (ECDHE): recording encrypted
traffic today in the hope of **stealing the server key tomorrow** becomes pointless. The only exception is
session resumption with a pre-shared key only (`psk_ke`), which almost nobody uses.

Watch out for an important limit, though: forward secrecy **does not protect against quantum computers**.
Whoever recorded the exchange has seen the two public values, and a large enough quantum computer would derive
the secret from them. For that you need the hybrid exchanges of the
[post-quantum chapter]({{< relref "post/crittografia-post-quantum" >}}).

## Does DH authenticate? No, and you need to know it

Diffie-Hellman agrees on a secret, but **doesn't authenticate** who is on the other side. On its own it's
vulnerable to man-in-the-middle: an attacker in the middle runs a DH exchange with each party and bridges them.
That's why DH has to be *combined* with authentication: the
[digital signatures]({{< relref "post/firme-digitali" >}}) of the next chapter, which in TLS prove the server's
identity while ECDHE establishes the secret. Key exchange and authentication are two distinct jobs, and you
need both.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if forward secrecy is so important, why did the static key model without it exist for so long (and partly still does)? Where is the trade-off?</summary>
<p>The static key model didn't survive out of stupidity, but because of a series of concrete trade-offs that
mattered at the time and partly still do, and it's useful to understand them to see why the wind has changed for
good. First, computational cost: generating a new ephemeral key pair at <em>every</em> handshake costs CPU, and
when servers were less powerful and HTTPS traffic was growing, the temptation to reuse a static key (no
per-session generation, the option of encrypting the session key with RSA once) was a real saving. With
hardware acceleration and with ECDHE on Curve25519, which is extremely fast, this cost is negligible today, and
the argument has collapsed. Second, and less obvious, <em>visibility</em>: many corporate networks and data
centres had built security and debugging tools that passively decrypted TLS traffic by holding the server's
private key: inspection, IDS, troubleshooting. Forward secrecy deliberately breaks this ability: precisely
because no static key decrypts the sessions, those passive tools stop working, and this generated resistance
from those who relied on them. The right answer was to move those functions to a different model (explicit TLS
termination on a proxy that takes part in the handshake, not passive interception), but the transition had
friction. Third, state complexity: ephemeral keys have to be generated with good entropy and handled correctly
per session, and a sloppy implementation can introduce bugs. All that said, today the trade-off is clearly in
favour of forward secrecy, and not out of fashion: the "harvest now, decrypt later" threat has become concrete.
Adversaries with resources record encrypted traffic today, betting they can decrypt it tomorrow. If the bet is
on stealing the key, the static key is a disaster (a future theft opens the whole past) and ephemeral keys
neutralise it at the root. If it's on quantum computers, instead, ECDHE alone isn't enough: you need a hybrid
post-quantum exchange. That's why TLS 1.3 <em>removed</em> the exchanges without forward secrecy, rather than
just discouraging them: the small remaining cost no longer justifies the huge retroactive risk. The trade-off
existed, but developments (fast hardware, efficient curves, long-term threats) have resolved it in a single
direction.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Diffie-Hellman lets you agree on a secret over a public channel without ever transmitting it, and ECDHE
(ephemeral, on Curve25519) adds forward secrecy: compromising a future key doesn't open past sessions. But DH
doesn't authenticate: it has to be combined with a mechanism that proves *who* is on the other side, by signing
with the private key something anyone can verify with the public one. Those are digital signatures, next
chapter.
