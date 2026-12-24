---
title: "Anatomy of an FDM printer"
description: "Hotend, extruder, bed, axes, and board: knowing the parts of an FDM printer helps you tell which component causes which problem. The difference between direct drive and bowden extruders, why the nozzle clogs, and what each piece actually does."
slug: "anatomia-della-stampante"
date: 2026-08-11T09:00:00+02:00
lastmod: 2026-08-11T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - Hardware
    - FDM
keywords:
    - hotend
    - extruder
    - bowden
    - nozzle
    - print bed
image: "cover-en.jpg"
toc: true
links:
  - title: "E3D - Hotend anatomy"
    description: "How a hotend is built and the role of each component."
    website: https://e3d-online.com/
  - title: "Prusa Knowledge Base"
    description: "Detailed documentation on components and maintenance."
    website: https://help.prusa3d.com/
---

## Why it matters

Knowing [what the printer does]({{< relref "post/come-funziona-fdm" >}}) is not enough to fix problems: you need to know *which parts* do it, because every defect comes from a specific component. A print that stops extruding, filament that feeds poorly, an axis that vibrates: each points to a subsystem. This chapter is the hardware map, not so you tear everything apart, but so you know *where to look*.

## The subsystems

```mermaid
flowchart TD
    EXT["Extruder<br/>pushes the filament"] --> HE["Hotend<br/>melts and extrudes"]
    HE --> MOT["Motion<br/>X Y Z axes"]
    BED["Print bed<br/>surface + level"] --- MOT
    BOARD["Board + firmware<br/>coordinates everything"] --> MOT
    BOARD --> HE
    BOARD --> EXT
    style HE fill:#fde2e4,stroke:#e63946
```

Five subsystems working together: the one that *pushes* the filament, the one that *melts* it, the one that *moves* the head in space, the *surface* you build on, and the *brain* that coordinates it all.

## The hotend: where plastic melts

The hot core. Its parts, from top to bottom:

```text {hl_lines=[2,4]}
heat break (gola)   → zona STRETTA che separa il caldo dal freddo: qui il filo deve restare solido
heat block          → blocco riscaldato con la resistenza e il termistore (misura la temperatura)
nozzle              → ugello finale, il foro (tipico 0.4mm) da cui esce la plastica
heatsink + ventola  → raffreddano la parte ALTA, così il filo fonde SOLO in fondo
```

The key piece is the **heat break**: the filament has to stay solid almost all the way to the nozzle and melt only at the very end. If heat creeps upward (heat creep), the filament softens too high up and **clogs** the throat, one of the most common reasons prints fail halfway through.

## Extruder: direct drive or bowden

The motor that pushes the filament can sit in two places, with a clear trade-off:

- **Direct drive**: the motor sits *on the toolhead*, right next to the nozzle. Precise filament control (great for flexible materials and for cutting down *stringing*), but the head is heavier, which means more inertia and slightly lower top speeds.
- **Bowden**: the motor is *mounted on the frame* and pushes the filament through a tube to the toolhead. A light, fast head, but the tube introduces slack: [retraction]({{< relref "post/calibrazione-temperature-flow" >}}) control is less responsive and takes more care to calibrate.

Neither is strictly "better": it is a trade-off between filament precision and a lighter head.

## Motion, bed, and brain

- **X/Y/Z axes**: move the head and bed. Loose belts, slipping pulleys, or dirty rails cause geometric defects (*ghosting*, wrong dimensions). The mechanics need to be rigid and clean.
- **Print bed**: the surface (glass, PEI, flexible sheet) that the first layer sticks to. Its *level* and *cleanliness* decide whether the [first layer]({{< relref "post/primo-layer-e-adesione" >}}) succeeds, which is the number one failure point.
- **Board and firmware** (Marlin, Klipper): coordinate motors and temperatures by executing [G-code]({{< relref "post/slicing-e-gcode" >}}). The firmware also stores persistent calibrations (motor steps, limits, compensations).

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Since nozzle clogs are so common, is it better to always print hotter so the plastic melts well and never jams?</summary>
<p>It is an intuitive fix, and often a counterproductive one, because it mixes up two opposite causes of clogging that require opposite remedies: raising the temperature fixes the first while making the second <em>worse</em>, and the second is the more common one. Clogs basically come from two sources. The first is under-melting: the plastic does not get hot enough to flow, which happens if you print too cold or too fast for that material; here, yes, raising the temperature (or slowing down) helps. The second source, the notorious <em>heat creep</em>, is the exact opposite: heat climbs up the throat past the intended zone, the filament softens <em>too high up</em> (where it should still be solid and rigid enough to push), swells, forms a soft plug in the narrow section, and jams everything, often halfway through a long print. If you respond by raising the temperature even more, you extend the hot zone further up and worsen the exact mechanism causing the jam. The fix for heat creep goes the other way: make sure the <em>heatsink cooling fan</em> is working with good airflow (it is what keeps the upper section cool), check that the heat break is clean and properly assembled, do not leave the printer paused with a hot, stationary hotend (heat climbs up with no moving filament carrying it away), and if anything print slightly <em>cooler</em> or faster. There is also a third cause, mechanical and independent of temperature: charred residue or debris in the nozzle, which you clear with a cold pull or by swapping the nozzle. The takeaway: there is no "always hotter" temperature that prevents clogs, because clogs do not have a single cause. The right temperature is the one calibrated for the material (the calibration chapter finds it with a temp tower); going above it "just to be safe" hurts print quality (stringing, messy details) and, in the case of heat creep, increases the exact risk you were trying to avoid. Diagnose the cause (poor melting, jamming high up, or dirt) and fix that.</p>
</details>
{{< /rawhtml >}}

## Conclusion

An FDM printer is five subsystems: extruder, hotend, motion, bed, and board, and every defect points to one of them. Knowing them means knowing where to look. The hotend melts with the heat break as its critical boundary, the extruder is direct drive or bowden with opposite trade-offs, and the bed governs the first layer. The machine does nothing without instructions, though, and those come from a 3D model translated into commands to execute. Before translating a model, however, you need to know *what* you are feeding it to melt: every plastic has its own temperatures, strength, and quirks. That is filaments and materials, the next chapter.
