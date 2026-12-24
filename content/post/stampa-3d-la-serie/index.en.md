---
title: "3D printing in practice: the series"
description: "Nine chapters to get from model to printed object without frustration: how FDM works, printer anatomy, materials, slicing, the first layer, calibration, supports, design and troubleshooting defects. Practice, not theory."
slug: "stampa-3d-la-serie"
date: 2026-07-28T09:00:00+02:00
lastmod: 2026-07-28T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - FDM
    - Making
keywords:
    - 3d printing
    - FDM
    - slicing
    - calibration
    - series
image: "cover-en.jpg"
weight: 2
toc: true
links:
  - title: "Teaching Tech — Calibration"
    description: "The reference guide for calibrating an FDM printer."
    website: https://teachingtechyt.github.io/calibration.html
  - title: "RepRap Wiki"
    description: "The historic knowledge base on open source 3D printing."
    website: https://reprap.org/wiki/RepRap
---

## Why this series

3D printing has gone from niche hobby to a tool at home, in the office, in the lab. But the
jump from "I bought a printer" to "I print what I want, well, on the first try" is full of
frustration: a first layer that won't stick, thin strings everywhere, parts coming loose, supports
you can't remove. Almost all of these problems have an understandable cause and a precise
solution. This **9-chapter** series is the route to understanding them.

## The scope: FDM

We focus on **FDM** (Fused Deposition Modeling), the melted filament technology: it is the most
widespread, cheap and versatile, the one used by the vast majority of desktop printers.
**Resin** printing (SLA/MSLA) is a different and complementary world, which we'll mention where
useful but it isn't the focus: it would deserve a series of its own.

## The map

```mermaid
flowchart LR
    HW[Understanding the machine<br/>FDM, anatomy] --> MAT[Materials<br/>filaments]
    MAT --> SW[Software<br/>slicing, G-code]
    SW --> BASE[The basics<br/>first layer, calibration]
    BASE --> ADV[Advanced<br/>supports, design]
    ADV --> FIX[Fixing<br/>troubleshooting]
    style HW fill:#fde2e4,stroke:#e63946
    style FIX fill:#e8f0fe,stroke:#4361ee
```

You start by *understanding the machine* (how it lays down plastic, what parts it's made of), move on
to the *materials* and the *software* that turns a model into instructions, then to the *basics* that
decide 90% of the results (first layer and calibration), then to the *advanced* techniques (supports,
designing with printing in mind) and finally to systematic *troubleshooting* of defects.

## The philosophy: understand, don't guess

The common thread is turning 3D printing from unpredictable magic into an understandable process. Every
defect is a symptom with a physical cause: plastic too hot or too cold, too fast or
too slow, too much or too little. Someone who understands *why* a part comes out badly stops changing
ten parameters at random and changes *one*, the right one. It's the same practical spirit as the other
series on this blog, applied to the workshop instead of the data centre.

## Who it's for

For anyone who has (or is about to buy) an FDM printer and wants to stop wasting filament on failed
attempts. No prerequisites: we start from how plastic becomes an object. We start exactly
there, in the first chapter: how FDM works.
