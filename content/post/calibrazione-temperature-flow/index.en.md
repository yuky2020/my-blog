---
title: "Calibration: temperature, flow, and retraction"
description: "Calibration is what separates a printer that 'works' from one that prints well. Temp towers for temperature, flow tests for dimensions, retraction tuning against stringing: a systematic method to adjust one parameter at a time instead of changing ten at random."
slug: "calibrazione-temperature-flow"
date: 2026-09-08T09:00:00+02:00
lastmod: 2026-09-08T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - Calibration
    - Quality
keywords:
    - temp tower
    - flow rate
    - retraction
    - stringing
    - calibrazione
image: "cover-en.jpg"
toc: true
links:
  - title: "Teaching Tech Calibration"
    description: "Test generator and step-by-step calibration guide."
    website: https://teachingtechyt.github.io/calibration.html
  - title: "OrcaSlicer — Calibration"
    description: "Built-in calibration tests in the slicer."
    website: https://github.com/SoftFever/OrcaSlicer/wiki/Calibration
---

## Why it matters

Once the [first layer]({{< relref "post/primo-layer-e-adesione" >}}) is under control, you are left
with "quality" defects: thin strings, rough walls, inaccurate dimensions, blobby corners. This is
where **calibration** comes in, which is what separates a printer that "works" from one that prints
*well*. There is only one principle, and it applies to everything: **change one parameter at a
time**, measure, then move on to the next. If you change ten settings at once, you will never learn
which one actually mattered.

## The method: one test, one parameter

```mermaid
flowchart LR
    T["Temperature<br/>temp tower"] --> F["Flow<br/>flow test"]
    F --> R["Retraction<br/>stringing test"]
    R --> OK["Reliable profile<br/>for that filament"]
    style T fill:#fde2e4,stroke:#e63946
```

Order matters: **temperature** first (it affects everything else), then **flow** (dimensions), and
finally **retraction** (stringing). Every material, and in fact every *spool*, may need slightly
different values: you recalibrate whenever you switch to a significantly different filament.

## 1. Temperature: the temp tower

A **temp tower** is a model that prints segments at decreasing temperatures (e.g. from 220 to
190 °C). You inspect the result and pick the temperature that gives the best trade-off:

```text {hl_lines=[2,3]}
Too HOT    → strings, blobs, drooping overhangs, lost detail
Too COLD   → layers fail to bond (brittle part, delamination), uneven extrusion
Just right → smooth surfaces, clean bridges, strong layer adhesion, minimal stringing
```

Start from the filament manufacturer's recommended range and narrow it down with the tower. This is
the foundation: the wrong temperature makes every other adjustment pointless.

## 2. Flow: getting dimensions right

The **flow rate** (or *extrusion multiplier*) controls *how much* plastic comes out. You calibrate
it by printing a hollow single-wall cube and measuring the wall thickness with calipers:

```text {hl_lines=[2]}
Measured vs expected wall (e.g. 0.40mm):
  you measure 0.44 → too much plastic comes out → reduce flow
  you measure 0.36 → too little comes out       → increase it
→ the right flow gives accurate dimensions, crisp walls, no over/under-extrusion
```

Too much plastic (*over-extrusion*) causes bulging walls and "elephant foot"; too little
(*under-extrusion*) leaves gaps and weak walls. The right flow makes the part dimensionally
accurate, which is crucial for the fits in the chapter on [design]({{< relref "post/progettare-per-la-stampa-3d" >}}).

## 3. Retraction: stopping stringing

When the print head travels without printing, molten plastic can ooze out and leave **strings**
(*stringing*) or blobs. **Retraction** pulls a bit of filament back before each travel move to
relieve pressure in the nozzle. Two parameters:

- **Distance**: how much filament to pull back. Too little → strings; too much → risk of sucking air in and leaving gaps.
- **Speed**: how fast. [Bowden]({{< relref "post/anatomia-della-stampante" >}}) systems require
  longer distances than direct drive because of play inside the tube.

You calibrate it with a *retraction test* (two small towers with lots of travel moves between them):
you look for the smallest distance that eliminates stringing. Keep in mind, though, that plenty of
strings come from printing too hot or from [wet filament]({{< relref "post/filamenti-e-materiali" >}}):
calibrate temperature *before* retraction, or you will be chasing the wrong symptom.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> I have strings (stringing) everywhere. Why not just crank up retraction until they disappear, instead of wasting time on temp towers and drying filament?</summary>
<p>Because stringing is a <em>symptom</em> with at least three different causes, and retraction only
fixes one of them; chasing it by inflating retraction when something else is to blame leads you into a
dead end where you make the print worse without solving anything. The three main causes of stringing
are: temperature too high (the plastic is too runny and oozes by gravity as soon as the head moves),
wet filament (trapped water boils in the nozzle and spits out material, creating strings and blobs that
<em>no</em> amount of retraction will fix, because the problem is steam, not pressure), and
insufficient retraction (genuinely too little pullback). Notice the order of likelihood: on materials
like PETG and TPU, and on spools that have been open for a while, moisture and temperature are far more
common culprits than poorly tuned retraction. Now, what happens if you respond to everything by raising
retraction? There is a ceiling beyond which you start causing damage: excessive retraction distance
pulls air and unmelted plastic into the nozzle, causing under-extrusion when extrusion resumes (gaps,
weak walls), can trigger jams, and on direct drive setups grinds the filament. So if the real cause is
temperature or moisture, you will keep raising retraction without seeing real improvement, until you
cross into the zone where you introduce <em>new</em> defects, leaving you with two problems instead of
one. The right method is calibration by isolation: temp tower first, because if you are printing 15°C
too hot, lowering the temperature eliminates the strings while also improving details and overhangs;
next, check for moisture (crackling sounds, dull surface? dry the filament); and <em>only then</em>, if
strings remain, calibrate retraction to find the <em>minimum</em> distance that removes them. That way
you fix the real root cause with the right lever and keep retraction as low as possible, which is also
the safest setting. Cranking retraction "until they disappear" is not a shortcut: it is betting the
cause is always the same and paying with new defects when it is not. Systematic calibration feels
slower, but it is the only way to get a reliable profile instead of an inflated setting that masks the
real issue.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Calibrating means tuning one parameter at a time in the right order: temperature (temp tower) →
flow (dimensions) → retraction (stringing), and redoing it when you change filament. It is what turns
a printer that works into one that prints well. Now the machine is reliable on simple parts; complex
ones have overhangs and geometries that challenge FDM physics, and they need supports and smart
orientation. Next chapter.
