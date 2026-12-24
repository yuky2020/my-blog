---
title: "How FDM works"
description: "An FDM printer builds an object by melting a strand of plastic and laying it down layer by layer. Understanding this principle, along with its three natural enemies (layer adhesion, warping, and overhangs), explains almost every problem and choice you will run into ahead of time."
slug: "come-funziona-fdm"
date: 2026-08-04T09:00:00+02:00
lastmod: 2026-08-04T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - FDM
    - Fundamentals
keywords:
    - FDM
    - estrusione
    - layer
    - stampa 3d
    - adesione strati
image: "cover-en.jpg"
toc: true
links:
  - title: "Simplify3D - Print Quality Guide"
    description: "Illustrated guide to print defects and their causes."
    website: https://www.simplify3d.com/resources/print-quality-troubleshooting/
  - title: "All3DP - FDM Basics"
    description: "Introduction to the principles of fused filament printing."
    website: https://all3dp.com/
---

## Why it matters

This [series]({{< relref "post/stampa-3d-la-serie" >}}) starts with the physical principle, because
understanding it explains almost every problem you will face ahead of time. **FDM** builds an object in
a surprisingly simple way: it melts a strand of plastic and deposits it, layer after layer, until the
shape is complete. Everything else (materials, calibration, defects) flows from this idea and its natural
limits.

## The principle: layer by layer

```mermaid
flowchart TD
    F["Solid filament"] -->|"pushed into the"| HE["Hotend"]
    HE -->|"melts and exits the"| N["Nozzle ~0.4mm"]
    N -->|"lays down a line<br/>on the bed"| L1["Layer 1"]
    L1 -->|"bed lowers or<br/>head rises"| L2["Layer 2 on top"]
    L2 --> LN["...layer after layer"]
    style HE fill:#fde2e4,stroke:#e63946
```

A motor pushes the filament into a heated chamber (**hotend**) where it melts. The molten plastic comes
out of a **nozzle**, typically 0.4 mm wide, and is "drawn" onto the bed. Once a layer is finished, the
head moves up (or the bed moves down) by one layer height and the process repeats. The object is born as
a stack of 2D contours piled on top of one another. This sliced nature is the key to everything.

## The three natural enemies

Three structural weaknesses follow directly from this principle, and they come back in every chapter of
the series:

```text {hl_lines=[1,2,3]}
1. Adesione tra strati  → ogni layer deve FONDERSI col precedente, o il pezzo si delamina
2. Ritiro (warping)     → la plastica si contrae raffreddandosi → gli angoli si sollevano
3. Sbalzi (overhang)    → non puoi depositare plastica nel VUOTO → servono supporti o geometria furba
```

- **Layer adhesion**: an FDM part is inherently *anisotropic*, weaker along the Z axis (between layers)
  than in the horizontal plane. The right temperature fuses each layer into the one below it.
- **Thermal shrinkage**: hot plastic contracts as it cools. If cooling is uneven, the part deforms
  (*warping*), typically lifting its corners off the bed.
- **Overhangs**: you cannot deposit plastic into thin air. Past a certain angle, you need
  [supports]({{< relref "post/supporti-e-orientamento" >}}) or a design that avoids them.

Keep these three constraints in mind, and a lot of decisions become obvious.

## The parameters you will always touch

Three values show up in every print and every chapter:

- **Temperature**: nozzle temperature (for proper melting) and bed temperature (for adhesion and against
  warping).
- **Speed**: how fast the head moves. Faster means more risk (weaker adhesion, more vibration).
- **Flow**: how much plastic comes out. Too much or too little ruins walls and dimensions.

There is no universal "right" value: they depend on the material and the machine, which is why
[calibration]({{< relref "post/calibrazione-temperature-flow" >}}) gets a chapter of its own.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if FDM parts are weaker along Z because of layer adhesion, how do I print an object that has to withstand force in that direction?</summary>
<p>This is the question that separates printing trinkets from printing functional parts, and the answer is
not "you can't" but "design and orient with the load direction in mind". The starting point is accepting
the physics: an FDM part is a laminate, a stack of layers bonded together, and like any laminate it is
much stronger <em>in</em> the plane of the layers than in the direction that pulls them apart. A tensile
or bending load that tries to <em>peel</em> the layers apart only meets the strength of the inter-layer
bond, which is a fraction of the solid material's strength. Your strongest lever is therefore <em>print
orientation</em>: rotate the model in the slicer so the main stress runs along the layers, not across
them. The classic example is a hook or bracket: printed upright, it snaps at the base because the load
peels the layers apart; printed lying flat, the load runs along continuous strands and the part is much
stronger. The trade-off is often more supports or a rougher finish on some faces, which is the classic
compromise covered in the orientation chapter. The second lever is <em>infill and walls</em>: a part's
strength depends more on the number of <em>perimeters</em> (outer walls) than on infill percentage. Bumping
the walls to 3-4 perimeters often adds more structural strength than packing more plastic inside. The
third lever is <em>temperature</em>: printing a bit hotter with less cooling improves layer adhesion (at
the cost of crisp details), so for functional parts you trade cosmetics for better layer fusion. The
fourth is <em>material choice</em>: some polymers have inherently better layer adhesion or respond well to
post-processing (annealing certain materials improves cohesion). And if you truly need isotropic
properties or high loads in every direction, you are entering fiber-reinforced materials territory, or
accepting that FDM is not the right tool and reaching for a different process. For the vast majority of
household functional parts, though, smart orientation plus generous walls plus solid layer adhesion solves
the problem without anything exotic.</p>
</details>
{{< /rawhtml >}}

## Conclusion

FDM melts a strand of plastic and lays it down layer by layer. From that come its three limits (layer
adhesion, thermal shrinkage, overhangs) and the three parameters you will always touch: temperature,
speed, and flow. Now that you know *what* the machine does, the next step is learning *how it is built*:
the physical parts that make this process possible (and occasionally difficult). That is the anatomy of
the printer, up in the next chapter.
