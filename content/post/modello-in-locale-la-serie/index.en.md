---
title: "A model on your PC: the series"
description: "How much memory you need, why it is slow, what is in the file: ten chapters to understand local models before buying a graphics card."
slug: "modello-in-locale-la-serie"
date: 2026-12-24T08:01:00+01:00
lastmod: 2026-12-24T08:01:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Hardware"
    - "Python"
keywords:
    - "LLM in locale"
    - "modelli in locale"
    - "GGUF"
    - "quantizzazione"
image: "cover-en.jpg"
toc: true
---

## Why this series

Running a model on your own computer today takes one command. Understanding why it won't start, why it crawls or why the
context is so short takes a few more ideas.

This series gives you the ideas, with the sums done. No model rankings: they go stale in a month. The divisions stay.

```mermaid
flowchart LR
    F["ico:disco The file<br/>ch. 1, 2, 5"] --> V["ico:orologio Speed<br/>ch. 3, 4, 6, 7"]
    V --> P["ico:documento Words<br/>ch. 8"]
    P --> C["ico:utente Using it at home<br/>ch. 9, 10"]
```

## The chapters

- 01 — [Will it fit on my graphics card?]({{< relref "post/locale-quanta-memoria" >}})
- 02 — [Removing three quarters of a model without breaking it]({{< relref "post/locale-quattro-bit" >}})
- 03 — [It isn't the GPU that is slow, it is the memory]({{< relref "post/locale-velocita-memoria" >}})
- 04 — [The notes a model takes while reading you]({{< relref "post/locale-cache-kv" >}})
- 05 — [What is inside a GGUF file]({{< relref "post/locale-dentro-gguf" >}})
- 06 — [Two models go faster than one]({{< relref "post/locale-due-modelli" >}})
- 07 — [Twenty-six billion parameters, eight at a time]({{< relref "post/locale-esperti" >}})
- 08 — [Bread, cereal or bolts: the temperature knob]({{< relref "post/locale-temperatura" >}})
- 09 — [Ten people, one graphics card]({{< relref "post/locale-dieci-persone" >}})
- 10 — [Is it really worth running a model at home?]({{< relref "post/locale-conviene" >}})

## How to try them

All you need is Python 3.11 or later. You don't have to download any model: the programs do sums and miniature simulations.
Measured timings change from one computer to another, and the articles say when.

The outputs in the articles come from real runs.

To see what happens inside the model there is [LLMs taken apart]({{< relref "post/llm-smontati-la-serie" >}}).
