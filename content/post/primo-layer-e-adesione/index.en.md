---
title: "The first layer and adhesion"
description: "Most failed prints die in the first few millimetres. The first layer is the foundation: if it does not stick well and evenly, everything else collapses. Bed levelling, nozzle height, surface cleaning and the anti-warping tricks that save a long print."
slug: "primo-layer-e-adesione"
date: 2026-09-01T09:00:00+02:00
lastmod: 2026-09-01T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - First Layer
    - Adhesion
keywords:
    - primo layer
    - livellamento piano
    - adesione
    - warping
    - brim
image: "cover-en.jpg"
toc: true
links:
  - title: "Teaching Tech — First Layer"
    description: "Guide to levelling and perfecting the first layer."
    website: https://teachingtechyt.github.io/calibration.html#firstlayer
  - title: "Prusa — Bed adhesion"
    description: "Solutions to bed adhesion problems."
    website: https://help.prusa3d.com/
---

## Why it matters

You have the right [filament]({{< relref "post/filamenti-e-materiali" >}}) and correct
[G-code]({{< relref "post/slicing-e-gcode" >}}), and yet the print fails. Where? Almost
always in the first few millimetres. The **first layer** is the literal foundation of the object: if it
does not stick well and evenly to the bed, everything above it is compromised. It is, without rival, the
number one cause of failed prints, and the good news is that it depends on a few things, all of them
controllable.

## The "right" first layer

A good first layer is squished just enough: the nozzle must be close enough to the bed to
*spread* the plastic, not to *lay it on top*.

```text {hl_lines=[2,3]}
Nozzle TOO HIGH      → round, separate lines that do not merge → the part comes off
Nozzle JUST RIGHT    → slightly squished lines, fused together, smooth surface
Nozzle TOO LOW       → scraped, translucent plastic, "elephant foot", or no extrusion
```

The difference between the three is a fraction of a millimetre. Finding that point is the purpose of levelling.

## Levelling the bed

```mermaid
flowchart TD
    A[Bed NOT level<br/>or wrong nozzle distance] --> A1[Patchy adhesion:<br/>one side sticks, the other does not]
    B[Levelled bed<br/>+ correct Z-offset] --> B1[Uniform first line<br/>across the WHOLE surface]
    style A1 fill:#fde2e4,stroke:#e63946
    style B1 fill:#e8f0fe,stroke:#4361ee
```

**Levelling** means making the nozzle-to-bed distance the same everywhere, then setting that distance
(Z-offset) to the right value. Two ways:

- **Manual**: first cold then hot, you adjust the corner screws with a sheet of paper
  as a feeler gauge until the resistance is uniform; then you fine-tune the Z-offset by printing a test.
- **Automatic (ABL)**: a probe measures the bed at several points and the firmware *compensates* for
  irregularities. Handy, but the Z-offset still has to be set properly by hand: ABL levels, it does not decide
  how much to squish.

## The surface: cleaning first

Often the problem is not the level but *grease*. Fingers leave an oily film that prevents
adhesion. Remedies, in order:

```text {hl_lines=[1]}
1. CLEANING: isopropyl alcohol on the bed (the most underrated and most effective trick)
2. Right bed temperature for the material (PLA ~60°C, PETG ~80°C, ABS ~100°C)
3. Suitable surface: textured PEI, glass, etc.
4. Slicer aids: brim (border), raft
```

Isopropyl alcohol on the bed solves a huge share of adhesion problems, and almost nobody does it
enough.

## Warping: when adhesion gives way later

Different from a first layer that does not stick: **warping** is the
[thermal shrinkage]({{< relref "post/come-funziona-fdm" >}}) that, on cooling, lifts the corners *after*
they have been printed. Typical of ABS and PETG on large parts. Countermeasures:

- **Heated bed** at the right temperature, and no cold drafts (for ABS, an enclosed chamber).
- **Brim**: a sacrificial border around the part that increases the adhesion area and holds down
  the corners.
- **Slower and hotter first layer**, and geometries that reduce stress (rounded corners).

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> I have a printer with automatic bed levelling (ABL): why is the first layer sometimes still wrong if the machine "levels itself"?</summary>
<p>Because ABL solves only <em>half</em> of the first layer problem, and the half it does not touch is exactly
the one that decides whether the plastic sticks. That is why "it levels itself" gives a false sense of security.
Let's separate the two things. ABL measures the <em>shape</em> of the bed: it probes several points and builds a
map of its irregularities (a bed is never perfectly flat, it bends with heat, it has high
and low points), then during printing the firmware raises and lowers the Z axis slightly to <em>follow</em>
that shape, so the nozzle-to-bed distance stays constant across the whole surface. This eliminates the
"one corner sticks and the other does not" problem. But ABL does <em>not</em> decide <em>what</em> that
constant distance should be: that is the <em>Z-offset</em>, the parameter that says "when the probe reads zero, the
nozzle must be at this height from the bed", and it is a separate, almost always manual, adjustment. If the
Z-offset is wrong, ABL faithfully maintains a <em>uniformly</em> wrong distance across the whole
bed: too high (round lines that do not merge, part coming off) or too low (scraped
plastic, no extrusion). It is uniform, thanks to ABL, but uniformly useless. So the
first thing to check if the first layer is ugly with ABL is the Z-offset: you fine-tune it by printing
a first layer test (or live "baby-stepping" during the first line) until the lines are
slightly squished and well bonded. There are other reasons ABL can disappoint: the probe may
have a <em>temperature offset</em> (it measures cold but the nozzle expands when hot), so it is best to
probe with the bed hot; the probe may be imprecise or dirty; and above all ABL <em>does nothing</em>
against the two other main causes of poor adhesion, which are independent of the level: the
<em>cleanliness</em> of the bed (finger grease defeats any perfect levelling) and the
bed <em>temperature</em> for that material. In short: ABL gives you uniformity but neither the
right distance nor a clean, warm bed. Z-offset calibration, isopropyl alcohol and correct
temperature remain your job. The automation levels, it does not excuse you from understanding the first layer.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The first layer is the foundation: nozzle at the right distance (squish, don't lay), levelled bed
with a tuned Z-offset, surface cleaned with alcohol and at the right temperature, plus brim and heated
bed against warping. With the first layer solved, the remaining defects (stringing, imperfect walls,
wrong dimensions) are removed by adjusting temperature, flow and retraction methodically. That is
calibration, next chapter.
