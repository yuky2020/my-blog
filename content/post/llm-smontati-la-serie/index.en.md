---
title: "LLMs taken apart: the series"
description: "From pieces of words to attention: the ten cogs of a language model, rebuilt in miniature and with no libraries."
slug: "llm-smontati-la-serie"
date: 2026-12-24T08:02:00+01:00
lastmod: 2026-12-24T08:02:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Python"
    - "Neural Networks"
keywords:
    - "come funziona un LLM"
    - "transformer"
    - "attention"
    - "Python"
image: "cover-en.jpg"
toc: true
---

## Why this series

People say language models are just statistics, or that they think. Both sentences have the same flaw: they avoid
looking inside.

Here we look. Each chapter takes one cog, rebuilds it in a few lines and shows what it solves and what it doesn't. You don't need
university maths: multiplications, additions and a bit of patience are enough.

```mermaid
flowchart LR
    T["ico:documento Text<br/>ch. 1, 2"] --> E["ico:globo Map<br/>ch. 4"]
    E --> A["ico:lente Attention<br/>ch. 5, 6"]
    A --> P["ico:ok Next word<br/>ch. 7, 10"]
    P -- "error" --> G["ico:ingranaggi Training<br/>ch. 3, 8, 9"]
    G --> E
```

## The chapters

- 01 — [Why a model can't count letters]({{< relref "post/llm-tokenizer" >}})
- 02 — [A language model in ten lines]({{< relref "post/llm-indovinare" >}})
- 03 — [Nine knobs that adjust themselves]({{< relref "post/llm-imparare" >}})
- 04 — [Where the word "cat" lives]({{< relref "post/llm-parole-mappa" >}})
- 05 — [What does 'it' refer to?]({{< relref "post/llm-attenzione" >}})
- 06 — [Dog bites man, man bites dog]({{< relref "post/llm-posizione" >}})
- 07 — [Guessing is compressing]({{< relref "post/llm-comprimere" >}})
- 08 — [Teaching a trade by changing 1% of the numbers]({{< relref "post/llm-lora" >}})
- 09 — [The teacher who says "59% cat"]({{< relref "post/llm-distillazione" >}})
- 10 — [Why a model makes things up instead of saying "I don't know"]({{< relref "post/llm-inventa" >}})

## How to try them

All you need is Python 3.11 or later, with nothing to install. The models are tiny, and each chapter says what changes in the
real ones. The first six are best read in order.

The outputs in the articles come from real runs.

To use them on your own computer there is [A model on your PC]({{< relref "post/modello-in-locale-la-serie" >}}).
