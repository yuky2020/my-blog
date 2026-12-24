---
title: "Slicing: from model to G-code"
description: "The printer doesn't understand 3D models: it understands G-code, a list of movements. The slicer translates one into the other, and its settings (layer height, walls, infill, speed) decide quality, strength and time. The choices that really matter and how to read what they produce."
slug: "slicing-e-gcode"
date: 2026-08-25T09:00:00+02:00
lastmod: 2026-08-25T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - Slicing
    - G-code
keywords:
    - slicing
    - G-code
    - altezza layer
    - infill
    - perimetri
image: "cover-en.jpg"
toc: true
links:
  - title: "PrusaSlicer"
    description: "Full-featured open source slicer, also great for learning the parameters."
    website: https://www.prusa3d.com/page/prusaslicer_424/
  - title: "OrcaSlicer"
    description: "Modern slicer with built-in calibration tools."
    website: https://github.com/SoftFever/OrcaSlicer
---

## Why it matters

A 3D model (an STL or 3MF file) describes a *shape*, but the [printer]({{< relref "post/anatomia-della-stampante" >}})
has no idea what to do with it: it only knows how to run movements and extrusions. The **slicer** is the program that bridges the
gap, "slicing" the model into layers and generating the **G-code**: the list of instructions
the machine executes. The slicer settings decide quality, strength and time more than
anything else after calibration.

## What the slicer does

```mermaid
flowchart LR
    STL[3D model<br/>STL / 3MF] --> SL[Slicer]
    SET[Settings:<br/>layer, walls,<br/>infill, speed] --> SL
    PROF[Machine profile<br/>+ material] --> SL
    SL --> GC[G-code<br/>moves + extrusions]
    GC --> P[Printer]
    style SL fill:#fde2e4,stroke:#e63946
```

The slicer takes the model, the profile of your machine and material, and your settings, and
computes *every* movement: where to lay plastic, how much, at what speed and temperature. The result is
the G-code, specific to that print and that printer.

## G-code, briefly

You don't have to write it, but understanding it helps with diagnosis. It's text, one line per command:

```gcode {hl_lines=[2,4]}
G28              ; home: bring the axes to zero
M104 S210        ; set the nozzle to 210°C
G1 X50 Y50 Z0.2 F3000  ; move to this point at this speed
G1 X80 E5        ; move while extruding 5mm of filament (E = extruder)
M106 S255        ; fan at 100%
```

Each line is an elementary instruction: move, extrude, heat, turn on the fan. A print is
tens of thousands of these lines. When something goes wrong, being able to read the G-code (or its
preview in the slicer) reveals what the machine *thinks* it should be doing.

## The settings that matter

A few choices determine most of the result:

- **Layer height**: the thickness of each layer (e.g. 0.2 mm). Thinner = more detail and smooth
  surfaces, but much more time. Thicker = fast and strong, but with visible "stair steps".
- **Perimeters (walls)**: how many outlines the outer shell has. They're the main factor in the part's
  **strength**, more than infill. 3 perimeters give a much more solid part than 2.
- **Infill**: the internal structure, in percentage and geometry (gyroid, grid).
  15-20% is enough for almost everything; you need more only for heavily loaded parts.
- **Speed**: slower = more quality and adhesion, faster = more defects. The central
  trade-off of every print.
- **Supports and adhesion**: temporary structures for [overhangs]({{< relref "post/supporti-e-orientamento" >}})
  and aids for the [first layer]({{< relref "post/primo-layer-e-adesione" >}}).

## The quality-time-strength triangle

```text {hl_lines=[2]}
You can't maximise everything at once:
  thin layer + slow + many perimeters  → beautiful and strong, but VERY SLOW
  thick layer + fast + few perimeters   → quick, but ugly and/or weak
→ choose by the PURPOSE of the part: a quick prototype ≠ a final part ≠ a decorative object
```

There is no "best" profile: there's the right one for *that* part. A throwaway prototype wants
speed; an object on display wants thin layers; a mechanical part wants perimeters. Learning to
move these sliders on purpose is half the craft.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> to make a part stronger, the obvious thing is to raise the infill percentage. Why do people say to add perimeters instead?</summary>
<p>Because the intuition "fuller inside = stronger" hugely overestimates the contribution of infill and
underestimates that of the shell, and understanding why saves you time and filament while getting stronger
parts. Think about how a part breaks or flexes under load: the stress concentrates on the
<em>outer surface</em>, not in the core. In a bent beam, the most stressed fibres are those
farthest from the neutral axis, that is, the walls; the material in the middle contributes very little to
bending stiffness. It's the same principle that makes structural profiles hollow (tubes, I-beams) rather than solid:
almost all the strength is in the perimeter. In an FDM part the <em>perimeters</em> are exactly that
load-bearing shell, continuous dense filaments running along the walls, while the <em>infill</em> is a
sparse, discontinuous structure designed mainly to <em>support the upper layers</em> and give a bit of
stiffness to the fill, not to carry the main load. It shows in the numbers: going from 2 to 4
perimeters can increase bending strength far more markedly than going from 20% to 80%
infill, and the infill jump buys very little added strength for <em>much</em> more time
and filament; beyond a certain point filling more is almost wasted. There's also a practical side
effect: very high infill generates a lot of internal heat and can worsen quality and even
weaken the part through heat build-up, while generous walls distribute it better. The working
rule that follows: for a functional part, increase <em>perimeters</em> first (3-4, or more for
highly stressed thin walls) and keep infill in a moderate range (15-30%); raise infill only if
the part has large flat surfaces that must resist compression or local crushing, or to
support wide lids. And don't forget the lever worth more than both for directional
loads: print <em>orientation</em>, because even the thickest shell gives way if the stress
peels the layers apart. In short: the strength of an FDM part lives in its skin more than in its
guts; spend material on the walls, not in the centre.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The slicer translates the model into G-code, the list of movements the machine executes, and its
settings (layer height, perimeters, infill, speed) govern the
quality-time-strength triangle. But even perfect G-code fails if the *first layer* doesn't stick to the
bed: it's the foundation the whole print rests on, and the number one cause of failures. The first
layer and adhesion, next chapter.
