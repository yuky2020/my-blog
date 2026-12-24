---
title: "How it breaks: the series"
description: "Six mistakes that look harmless, exploited all the way with a few lines of Python. Map of the chapters and instructions to try them."
slug: "rompere-per-capire-la-serie"
date: 2026-12-23T18:00:00+01:00
lastmod: 2026-12-23T18:00:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - cryptographic attacks
    - security lab
    - Python
image: "cover-en.jpg"
toc: true
---

## Why this series

"Don't reuse the nonce". "Compare secrets in constant time". "Don't use `random` for tokens". They are good
rules, and they're quickly forgotten, because almost nobody has seen what happens when you break them.

Here you see it. Each chapter takes a mistake that looks harmless, puts it in a tiny program and exploits it all
the way. At the end there's a stolen key, a cookie read or a code predicted.

## What an attack looks like

The six chapters are more alike than they seem. The attacker never breaks the algorithm. They watch a detail
nobody considered information.

```mermaid
flowchart LR
    A["ico:attaccante Attacker"] -- "question" --> S["ico:server Program<br/>with a secret"]
    S -- "harmless answer" --> A
    S -. "a yes, a length,<br/>a time" .-> I["ico:lente Clue"]
    I -- "repeated a thousand times" --> K["ico:chiave Secret"]
    style I fill:#fde2e4,stroke:#e63946
```

## The chapters

- 01 — [Predicting the next code: 624 numbers and randomness is over]({{< relref "post/rompere-numeri-casuali" >}})
- 02 — [Two signatures, one private key]({{< relref "post/rompere-ecdsa-nonce" >}})
- 03 — [Reading an encrypted cookie by asking only yes or no]({{< relref "post/rompere-padding-oracle" >}})
- 04 — [The length that gives away the secret]({{< relref "post/rompere-compressione" >}})
- 05 — [Stealing a token with a stopwatch]({{< relref "post/rompere-cronometro" >}})
- 06 — [Two identical names that are not equal]({{< relref "post/rompere-unicode-sosia" >}})

They can be read in any order.

## How to try them

You only need Python 3.11 or later, with nothing to install. Each program contains both the victim and the
attacker, runs locally and doesn't touch the network. The outputs in the articles come from real runs: yours
will have different secrets, because they're generated every time.

The victim is always a toy, and each chapter says what has been simplified. On systems that aren't yours these
tests require authorisation.

For the theory there's the series [Applied cryptography]({{< relref "post/crittografia-applicata-la-serie" >}}).
