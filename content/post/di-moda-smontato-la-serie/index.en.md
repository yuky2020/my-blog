---
title: "Hype, taken apart: the series"
description: "Passkeys, WebAssembly, vector databases, Rust, zero-knowledge proofs: ten buzzwords boiled down to a program you can read in five minutes."
slug: "di-moda-smontato-la-serie"
date: 2026-12-24T08:04:00+01:00
lastmod: 2026-12-24T08:04:00+01:00
categories:
    - Software
tags:
    - "Python"
    - "Software"
keywords:
    - "passkey"
    - "WebAssembly"
    - "database vettoriali"
    - "CRDT"
    - "zero-knowledge"
image: "cover-en.jpg"
toc: true
---

## Why this series

Every year a fresh batch of buzzwords shows up that everyone uses and almost nobody explains. Usually
there is a simple idea underneath, buried under layers of marketing.

The method here is always the same: what the problem is, what the idea is, a small program that shows
it working, and when you do **not** need it.

```mermaid
flowchart TB
    M["ico:lente Ten buzzwords"] --> I["ico:utente Identity and proofs<br/>ch. 1, 8, 9, 10"]
    M --> D["ico:database Data<br/>ch. 2, 4, 6"]
    M --> P["ico:ingranaggi Programs<br/>ch. 3, 5, 7"]
```

## The chapters

- 01: [A password you cannot tell anyone]({{< relref "post/moda-passkey" >}})
- 02: [Two offline phones and a single shopping list]({{< relref "post/moda-local-first" >}})
- 03: [A 44-byte program that runs anywhere]({{< relref "post/moda-webassembly" >}})
- 04: [Finding almost everything while looking at almost nothing]({{< relref "post/moda-database-vettoriali" >}})
- 05: [The compiler that acts like a librarian]({{< relref "post/moda-rust-prestiti" >}})
- 06: [The database that is just a file]({{< relref "post/moda-sqlite" >}})
- 07: [Picking up from the exact point where the power went out]({{< relref "post/moda-esecuzione-durevole" >}})
- 08: [The signature hidden between the words]({{< relref "post/moda-filigrana" >}})
- 09: [Over 18 yes, date of birth no]({{< relref "post/moda-wallet" >}})
- 10: [Proving a secret without revealing a single piece of it]({{< relref "post/moda-conoscenza-zero" >}})

## How to run them

All you need is Python 3.11 or newer. For the final comparison in chapter 3 you also need Node.js.
The cryptography in the labs uses small numbers or toy keys: it is there to help you understand, not
to protect anything.

The outputs in the articles come from real runs.

To see what happens when these ideas are misused, check out [How it breaks]({{< relref "post/rompere-per-capire-la-serie" >}}).
