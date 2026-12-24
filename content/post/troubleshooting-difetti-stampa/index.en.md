---
title: "Troubleshooting print defects"
description: "Every print defect is a symptom with a physical cause: stringing, under-extrusion, warping, layer shift, elephant foot. A diagnostic guide for reading a failed part and tracing it back to the cause, changing one parameter at a time instead of giving up. The end of the series."
slug: "troubleshooting-difetti-stampa"
date: 2026-09-29T09:00:00+02:00
lastmod: 2026-09-29T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - Troubleshooting
    - Defects
keywords:
    - troubleshooting stampa 3d
    - stringing
    - under extrusion
    - layer shift
    - elephant foot
image: "cover-en.jpg"
toc: true
links:
  - title: "Simplify3D — Troubleshooting Guide"
    description: "Illustrated catalogue of defects with causes and solutions."
    website: https://www.simplify3d.com/resources/print-quality-troubleshooting/
  - title: "Prusa — Print quality"
    description: "Diagnosing the most common quality problems."
    website: https://help.prusa3d.com/
---

## Why it matters

You have been through the series: you understand [FDM]({{< relref "post/come-funziona-fdm" >}}), the
[machine]({{< relref "post/anatomia-della-stampante" >}}), the
[materials]({{< relref "post/filamenti-e-materiali" >}}),
[slicing]({{< relref "post/slicing-e-gcode" >}}), the
[first layer]({{< relref "post/primo-layer-e-adesione" >}}) and
[calibration]({{< relref "post/calibrazione-temperature-flow" >}}). **Troubleshooting** is
the skill that ties it all together: looking at a failed part and tracing it back to the cause. Because every defect is
a *symptom* with a precise physical cause, and whoever recognises it changes one parameter, not ten.

## The diagnostic method

```mermaid
flowchart LR
    S[Observe the symptom:<br/>where, when, what it looks like] --> C[Hypothesise the most likely<br/>physical cause]
    C --> F[Change ONE parameter]
    F --> T[Reprint a test,<br/>small and fast]
    T --> V{Fixed?}
    V -->|no| C
    V -->|yes| OK[Write it down: you learn your setup]
    style C fill:#fde2e4,stroke:#e63946
```

The discipline is the same as calibration: **one parameter at a time**, small fast tests (don't
reprint the big two-hour part), and write down what worked. Whoever changes everything at once will
never learn what really mattered.

## The catalogue of common defects

```text {hl_lines=[2,5,8]}
SYMPTOM                        LIKELY CAUSE                    WHAT TO TRY
Thin strings (stringing)       high temp / wet filament / retr. lower temp, dry, tune retraction
Holes, weak walls (under)      low flow / clogged nozzle       raise flow, clean nozzle, check filament
Lifted corners (warping)       shrinkage / cold bed / drafts   hotter bed, brim, no drafts
Misaligned layers (shift)      belts/pulleys / head hits part  tighten belts and pulleys, slow down
Flared base (elephant foot)    nozzle too low / hot bed        raise Z-offset slightly, -5°C on bed
Wavy surface (ghosting)        vibrations / too fast           slow down, stiffen the frame
Part detached halfway          adhesion / warping / head bump  see first layer + warping
Layer delamination             temp too low / cooling too high raise temp, reduce fan
```

The highlighted lines are the three most frequent cases: **stringing**, **under-extrusion** and **warping**.
Notice how many symptoms point back to earlier chapters: troubleshooting is applying that
knowledge in reverse, from symptom to cause.

## Where it shows up gives the clue

*When* and *where* the defect appears narrows down the cause more than the defect itself:

- **From the very first layer** → [levelling, Z-offset, adhesion]({{< relref "post/primo-layer-e-adesione" >}}),
  almost never fine calibration.
- **Always at a certain height** → something mechanical at that Z, or progressive overheating.
- **Only on overhangs** → insufficient cooling or lack of
  [supports]({{< relref "post/supporti-e-orientamento" >}}).
- **Halfway through long prints, then a stop** → [heat creep / clogging]({{< relref "post/anatomia-della-stampante" >}})
  or filament tangling on the spool.

## The mindset: isolate, don't give up

The principle that closes the series: a failed print is not bad luck, it is *information*. It tells you exactly
what is wrong, if you know how to read it. The beginner's mistake is reacting to failure by changing everything or
giving up; the approach that works is treating every defect as a small experiment (a hypothesis,
a variable, a test) until the setup is reliable. It is the same mindset as the other series on the
blog: understanding the system well enough to recognise, from the symptom, what went wrong.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> in the end there are dozens of defects and dozens of overlapping causes. Isn't it simpler to buy an "enclosed", good-quality printer that does everything on its own, instead of learning all this?</summary>
<p>It is a legitimate choice and for many people the right answer, but it is worth understanding what you buy and what you don't
with a machine "that does everything on its own", because the marketing suggests it removes the need to
understand, and that is not so. What you really buy with modern, well-engineered enclosed printers: a rigid
frame (less ghosting and layer shift), serious automatic calibrations (levelling, compensation,
often flow and pressure advance tuned), a chamber that manages temperature and drafts (less warping),
material profiles already optimised, and sensors that stop the print if the filament runs out or jams.
All of this <em>drastically reduces the frequency</em> of defects and lowers the barrier to entry: it is
real, and for anyone who wants to "press print and get the part" it is money well spent. What you <em>don't</em> buy:
immunity from physics. That machine uses the same FDM principles: it deposits molten plastic layer on
layer, it does not print in a vacuum, parts are still anisotropic, filament still absorbs moisture,
overhangs beyond 45° still want supports, fits still want tolerances. When (not if)
something goes wrong (a new filament that behaves differently, a model with impossible overhangs,
a functional part that breaks in the wrong direction, a fit that doesn't close, a damp spool
that makes the nozzle crackle) the automatic machine will not tell you <em>why</em>, it will just give you an
ugly part or a generic error. And the decisions that matter most for a good result (orientation,
choice of material, when you need supports, how to design or adapt a model) remain yours
regardless of automation, because they depend on the purpose of the part, which only you know. So the
honest picture: a good enclosed machine gets you started sooner and makes you fail less, and it is an excellent
investment if your goal is to use printing as a tool without making it a hobby. But the understanding
from this series does not become useless: it becomes what lets you <em>get the most</em> out of even the
best machine, solve the cases automation does not cover, and move from "I print what I
find ready-made" to "I print what I need, the way I need it". Automation moves the starting
point; it does not move the ceiling, which is still set by how well you understand the process.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Troubleshooting is reading a failed part as information: every defect (stringing,
under-extrusion, warping, layer shift, elephant foot) has a physical cause, and *where* and *when* it appears
reveals it. The method is always the same: a hypothesis, a parameter, a test. This closes the series
**3D printing in practice**: from the physics of FDM to the finished part, with a single thread:
understanding the process turns 3D printing from unpredictable magic into a repeatable craft.
