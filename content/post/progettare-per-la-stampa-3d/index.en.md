---
title: "Designing for 3D printing"
description: "A beautiful model can be impossible to print well. Designing for FDM means thinking about layers, fit tolerances, minimum thicknesses and how to avoid supports already in CAD. The design rules that make the difference between a file and an object that works."
slug: "progettare-per-la-stampa-3d"
date: 2026-09-22T09:00:00+02:00
lastmod: 2026-09-22T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - Design
    - CAD
keywords:
    - design for 3d printing
    - tolleranze
    - spessore parete
    - DFM
    - incastri
image: "cover-en.jpg"
toc: true
links:
  - title: "CNC Kitchen — Design tips"
    description: "Experimental tests on tolerances, thicknesses and strength."
    website: https://www.cnckitchen.com/
  - title: "Prusa — Designing for 3D printing"
    description: "FDM-oriented design guidelines."
    website: https://help.prusa3d.com/
---

## Why it matters

Many problems we solved with [supports]({{< relref "post/supporti-e-orientamento" >}}),
[calibration]({{< relref "post/calibrazione-temperature-flow" >}}) and orientation can be avoided
*earlier*, at the moment the part is drawn. A model downloaded or designed without thinking
about FDM can look beautiful on screen and be impossible to print well. **Designing for
printing** (design for manufacturing applied to FDM) means keeping the technology's constraints in mind
already in CAD. It is what separates a file from an object that works.

## Think in layers

```mermaid
flowchart TD
    D[While you draw, ask yourself:] --> O["Where are the overhangs > 45°?<br/>Can I avoid them?"]
    D --> F["Does the load run ALONG<br/>the layers or across?"]
    D --> S["Are the walls thick<br/>enough for the nozzle?"]
    D --> T["Do the fits have the<br/>right CLEARANCE?"]
    style D fill:#fde2e4,stroke:#e63946
```

The single most useful habit is to *picture the part as it grows layer by layer*. Where will the
plastic fall into empty space? Where will it be weak along Z? This view anticipates problems you would otherwise
only discover after a failed print.

## Minimum thicknesses and details

The part cannot have walls thinner than what the nozzle can deposit:

```text {hl_lines=[2,3]}
0.4mm nozzle:
  minimum robust wall ≈ 0.8–1.2mm  (2-3 line widths) → below that it is fragile or does not print
  raised details/text ≥ 0.4mm wide, embossed better than engraved
  holes: they tend to print slightly SMALLER → oversize them or calibrate
```

Designing walls that are too thin leads to defects or fragility; text or details below the
nozzle's resolution simply vanish. Embossed prints better than engraved.

## Tolerances: the secret of fits

Two parts that must fit together should not be drawn at nominal dimensions: printing has
inaccuracies, and an "exact" fit will come out stuck. You leave a **gap (tolerance/clearance)**:

```text {hl_lines=[2,3]}
Typical clearance between mating parts (depends on the machine → calibrate with a test):
  sliding fit (moves)       → ~0.3–0.5mm total clearance
  fixed fit (press fit)     → ~0.1–0.2mm
→ the value depends on your calibrated FLOW: run a tolerance test once and reuse it
```

This is where [calibrated flow]({{< relref "post/calibrazione-temperature-flow" >}}) pays off: accurate
dimensions make fits predictable. The right clearance for your machine is found with a small
test, once and for all.

## Avoiding supports by design

The techniques for not needing supports are born in CAD:

- **Chamfers instead of sharp overhangs**: a 45° undercut prints without supports; a
  90° one does not. Chamfering the bottom edge of a protrusion often removes the support.
- **Orient the critical feature**: draw with an eye to how the part will sit on the bed.
- **Split and assemble**: a complex part divided into pieces printable without supports, then
  glued, comes out better than a single block full of supports.
- **Teardrop horizontal holes**: a round hole running horizontally through a vertical wall makes an ugly overhang at the top;
  shaping it as a teardrop makes it self-supporting.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> these design rules only apply if I design from scratch. If I download ready-made models (from online repositories), what use are they to me?</summary>
<p>A lot of use, because they completely change how you <em>choose, evaluate and fix</em> the models you
download. Going from passive consumer to critical reader of a file is perhaps the most useful leap this
chapter gives you even if you never open a CAD. First, <em>evaluation</em>: knowing the rules,
you look at a model preview and immediately understand whether it was designed for FDM or not. You see 90° overhangs that
will generate supports everywhere, very thin walls that will come out fragile, details below the nozzle's
resolution that will disappear, holes in vertical walls that will make ugly overhangs at the top. Two models of the same
object can be one a joy to print and the other a nightmare, and now you can tell them apart <em>before</em>
wasting hours and filament. Second, <em>orientation and slicing</em>: even on someone else's model,
the decisions on how to place it, where supports are needed and how to balance strength and looks are
yours, and you make them better if you understand why that part is made that way. Third, <em>repair and
adaptation</em>: a great many downloaded models need touching up: a fit that is too tight because the
designer had a different machine from yours, a hole to enlarge, a support to chamfer away, a
base to add against warping. Knowing that tolerances depend on <em>your</em> calibration
tells you that the fit "is neither your fault nor the file's": it has to be adapted to your flow, and with a bit of
editing (even just scaling, cutting, adding a chamfer) you fix it. Fourth, <em>diagnosis</em>:
when a downloaded model prints badly, the design rules tell you whether the problem is in the file (impossible
overhang, wall too thin) or in your machine (calibration), so you do not chase the wrong
parameter. And finally, sooner or later you will want to <em>modify</em> or combine models, or draw a small
adapter, a holder, a custom bracket: the cases where 3D printing becomes really useful are
often parts that do <em>not</em> already exist online, and that is where your own design pays off. In short: the
rules are not only for creating, they are for <em>reading</em>, choosing, adapting and repairing what
you print, whether you made the file or someone else did.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Designing for FDM means thinking in layers, minimum thicknesses suited to the nozzle, tolerances for
fits (which calibrated flow makes predictable) and geometries that avoid supports:
chamfers, teardrop holes, split parts. They also apply to choosing and adapting other people's models. By this
point you know the whole process; what remains is the skill that ties it all together: reading a badly printed part and
tracing it back to the cause. That is defect troubleshooting, the last chapter.
