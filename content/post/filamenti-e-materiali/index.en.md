---
title: "Filaments and materials"
description: "PLA, PETG, ABS, TPU: each filament has different temperatures, strength and quirks, and choosing it badly dooms the print before it even starts. A guide to choosing the right material for the right part, plus the silent enemy of all of them: moisture."
slug: "filamenti-e-materiali"
date: 2026-08-18T09:00:00+02:00
lastmod: 2026-08-18T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - Materials
    - Filaments
keywords:
    - PLA
    - PETG
    - ABS
    - TPU
    - filamento umidità
image: "cover-en.jpg"
toc: true
links:
  - title: "All3DP — Filament Guide"
    description: "A comparison of the properties of the most common filaments."
    website: https://all3dp.com/
  - title: "Prusa — Material Table"
    description: "Table of materials with recommended temperatures and settings."
    website: https://help.prusa3d.com/materials
---

## Why it matters

The [machine]({{< relref "post/anatomia-della-stampante" >}}) melts whatever you give it, but every plastic
melts, shrinks and sticks differently. Choosing the wrong material for a part dooms
the print before you press "start": ABS printed without an enclosure will deform, PLA in a car
in summer will sag. Understanding filaments means choosing the right one for the purpose, and
setting it up well.

## The four materials you will use

```text {hl_lines=[2,3]}
            Ease        Strength     Service temp. Notes
PLA         very high   medium       low (~60°C)   the default: easy, accurate, eco-friendly, but weak against heat
PETG        medium      good         medium (~80°C) sturdy and tough, water resistant; tends to string
ABS/ASA     low         high         high (~100°C) technical, heat resistant; WARPS a lot, needs an enclosure, fumes
TPU         medium      flexible     -             rubber: for elastic parts; print it SLOWLY, direct drive is better
```

- **PLA**: everyone's starting point. Very easy, accurate, little warping. The limit is thermal:
  it loses stiffness already at ~60 °C, so no parts exposed to sun or heat.
- **PETG**: the sturdy all-rounder. Tougher than PLA, resists water and more heat. In exchange
  it tends to [string]({{< relref "post/calibrazione-temperature-flow" >}}) and sticks
  too well to the bed (risk of damaging it).
- **ABS/ASA**: technical, resistant to heat and impact, but difficult: it shrinks a lot
  ([warping]({{< relref "post/come-funziona-fdm" >}})) and requires an enclosure and ventilation for
  the fumes.
- **TPU**: flexible, rubbery. For gaskets, covers, elastic parts. It must be printed slowly and gets on
  better with a direct extruder.

## The rule for choosing

```mermaid
flowchart TD
    Q{What part do<br/>you need to make?} -->|decorative, prototype,<br/>accurate| PLA[PLA]
    Q -->|functional, outdoors,<br/>in contact with water| PETG[PETG]
    Q -->|heat resistant,<br/>mechanical| ABS[ABS/ASA]
    Q -->|elastic, flexible| TPU[TPU]
    style PETG fill:#fde2e4,stroke:#e63946
```

When in doubt, to learn: **PLA**. For a part that really has to *work*: **PETG**. The other two
are targeted choices for when you need specific properties that justify the extra difficulty.

## The silent enemy: moisture

The problem hardly anyone talks about until it hits them. Filaments are **hygroscopic**:
they absorb moisture from the air. A wet filament prints badly in ways that look like machine faults:

```text {hl_lines=[2]}
Symptoms of wet filament:
  crackling/steam from the nozzle, dull rough surface, bubbles, sudden stringing, brittleness
→ it's not the printer: it's the filament that has absorbed water (especially PETG, TPU, nylon)
```

The trapped water evaporates in the hotend and disturbs extrusion. The cure: store filaments in
sealed containers with **desiccant**, and *dry them* (dryer or low-temperature oven)
when they show the symptoms. PLA copes better; PETG, TPU and above all nylon need to be kept dry
with care.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if PETG is sturdier than PLA and resists heat and water better, why not always use it instead of PLA and avoid managing two materials?</summary>
<p>Because "sturdier" does not mean "better for every purpose", and PLA wins precisely in the cases (many of them)
where thermal robustness is not needed but accuracy, ease and looks matter. Let's see the concrete
trade-offs you would pay by always using PETG. First, <em>detail accuracy</em>: PLA has very low
shrinkage and a viscosity that allows crisp details, sharp edges, clean bridges; PETG
is more "gluey", tends to string between parts, smears fine details and needs more careful
retraction calibration to get the same result. For a decorative model, a
miniature, a visual prototype, PLA comes out nicer with less effort. Second, <em>ease and
repeatability</em>: PLA forgives almost everything (it sticks well, warps very little, needs no
enclosure, runs at low temperatures); PETG sticks to the bed even too much (you risk chipping the print
surface when removing the part), is more sensitive to moisture, and has a narrower print window. For
someone learning, every PETG print has more ways to go wrong. Third, <em>cost and sustainability</em>:
PLA is cheap, comes from renewable sources and is nicer to handle. Fourth, and this is the
point that overturns your premise: PLA's "fragility" is really <em>stiffness</em>. PLA is
stiffer than PETG, so for a part that has to keep its shape under a static load and not take
knocks, PLA can even be preferable; PETG is <em>tougher</em> (it absorbs impacts without
snapping) and flexible, which is an advantage for parts that take blows or bending but a
disadvantage where you want stiffness. So the choice is not "the strong one against the weak one", it is "the right
tool for the right load": PLA for accuracy, stiffness, ease and parts that don't get hot; PETG for
impact, water and moderate heat resistance and outdoor use. Managing two materials is not a
pointless complication, it is having two tools with complementary strengths, and precisely because PLA is
so easy and PETG so versatile, this pair alone covers most real needs.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Every filament is a compromise: PLA easy and accurate but not very heat resistant, PETG sturdy and
versatile but prone to strings, ABS technical but difficult, TPU flexible; and all of them fear moisture, the
silent enemy. Once the material is chosen, the 3D model has to be turned into instructions the machine
can execute with that filament: that is the slicer's job, which produces the G-code. Next chapter.
