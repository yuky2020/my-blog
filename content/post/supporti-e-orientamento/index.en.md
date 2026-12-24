---
title: "Supports and orientation"
description: "FDM can't print into thin air: beyond a certain angle you need supports, sacrificial structures to remove later. But the best support is the one you avoid by orienting the part well. The 45° rule, bridges and overhangs, and how to pick the orientation that balances quality, strength and supports."
slug: "supporti-e-orientamento"
date: 2026-09-15T09:00:00+02:00
lastmod: 2026-09-15T09:00:00+02:00
categories:
    - Making
tags:
    - 3D Printing
    - Supports
    - Orientation
keywords:
    - supports
    - overhang
    - orientation
    - bridging
    - 45 degree rule
image: "cover-en.jpg"
toc: true
links:
  - title: "All3DP — Support Structures"
    description: "Types of supports and how to optimise them."
    website: https://all3dp.com/
  - title: "CNC Kitchen — Overhangs"
    description: "Tests and explanations on overhangs and bridges in FDM."
    website: https://www.cnckitchen.com/
---

## Why it matters

The [first natural limit]({{< relref "post/come-funziona-fdm" >}}) of FDM comes back here in full
force: **you can't lay plastic down into thin air**. Every layer needs something underneath
to rest on. When the geometry sticks out beyond a certain point, you need **supports**
(temporary structures), or, better, an **orientation** that avoids them. This chapter is
about the balance between the two, because the best support is the one you don't have to print.

## The 45 degree rule

```mermaid
flowchart TD
    A["Overhang < 45°<br/>(nearly vertical wall)"] --> A1[Each layer rests<br/>enough on the previous one: OK]
    B["Overhang > 45°<br/>(towards horizontal)"] --> B1[Too little to rest on:<br/>the plastic falls → supports needed]
    style B1 fill:#fde2e4,stroke:#e63946
```

The rule of thumb: an **overhang** of up to about **45°** from vertical prints fine without
supports, because each layer rests sufficiently on the previous one. Beyond 45°, there is too
little to rest on and the plastic sags: supports are needed. The exact value depends on cooling and
speed, but 45° is the threshold to keep in mind.

## Bridges: the special case

A **bridge** is a horizontal span hanging between two raised points. Surprisingly, FDM
handles it well within certain distances: the plastic is stretched between the two anchors and, with good
cooling, solidifies before it falls. That's why a horizontal hole often needs no
support at the top. Beyond a certain span, though, the bridge gives way: there you need supports or a
rethink of the geometry.

## The problem with supports

Supports solve overhangs but have a real cost:

```text {hl_lines=[2,3]}
Downsides of supports:
  - they must be REMOVED by hand → time, risk of ruining the part
  - they leave scars on the contact surface → ugly finish where they touch
  - they waste filament and print time
→ so: better to AVOID them with orientation than to add lots of them
```

Types and settings that reduce the pain: **tree** supports (they touch the part less), a
well tuned *z-distance* (detached enough to come off, close enough to hold), and soluble support
materials on dual extruder machines.

## Orientation: the upstream choice

Before adding supports, ask yourself: *can I rotate the part?* Orientation affects four
things at once, often in conflict:

- **Supports needed**: rotating to bring overhangs under 45° can remove them entirely.
- **Strength**: layers are weak along Z; orient so that the load runs *along* the
  layers, not across them, as seen for [anisotropy]({{< relref "post/come-funziona-fdm" >}}).
- **Surface quality**: the face touching the bed and those touched by supports come out
  worse; put at the bottom what nobody sees.
- **Time**: the taller the part, the more layers, the more time.

Often there is no perfect orientation: you choose which property to favour for *that* part. It is
a trade-off, exactly as in [slicing]({{< relref "post/slicing-e-gcode" >}}).

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the slicer can generate supports automatically, why bother with orientation? I'll let the software put supports where they're needed and print.</summary>
<p>Because automatic supports solve the geometric problem ("no plastic into thin air") but leave
you with three problems that orientation, chosen upstream, can avoid altogether, and "I'll let the
software handle it" means accepting all three without even noticing. First, the
<em>surface</em>: wherever a support touches the part, it leaves a rough scar, because there the
plastic was laid on an imperfect structure instead of into the void or onto the smooth bed. The
slicer doesn't know which faces of your object are "on show" and which aren't: it puts supports where the
geometry requires them, not where they do least damage. By orienting yourself, you can send overhangs onto hidden
faces and keep the visible ones clean. Second, <em>strength</em>: this the slicer ignores completely. Automatic
supports don't change the anisotropy of the part: if the orientation that minimises them also puts the
layers perpendicular to the load, you'll get a part full of supports <em>and</em> weak in the wrong
place. Only you know where the force will come from, so only you can orient the part so the stress runs
along the layers. Third, <em>work and risk</em>: every support has to be removed by hand, costs time,
wastes filament, lengthens the print, and removal can chip or break fine details; sometimes the
part gets damaged precisely while taking the supports off. An orientation that halves the supports halves all
of this. Then there is a point of method: automatic supports are a <em>safety net</em>, not a
strategy. The mature approach is first to ask "how do I orient it to need as few as possible, with the
overhangs on hidden faces and the layers in the right direction?", to exploit the fact that up to 45° and on
short bridges you need none at all, perhaps to split the model into parts that are easier to print and
glue afterwards, and <em>only then</em> let the slicer put supports where they remain
unavoidable. Delegating everything to the software isn't wrong for a throwaway part or a quick prototype;
but for something that has to look good or hold up, orientation is your decision, which the support
generator can't make for you, because it knows neither the looks nor the loads of your part.</p>
</details>
{{< /rawhtml >}}

## Conclusion

FDM doesn't print into thin air: beyond 45° you need supports, sacrificial structures that cost time,
filament and finish, while short bridges manage on their own. The best support is the one avoided
by orienting the part, a choice that balances supports, strength, looks and time. Many of these
difficulties, though, are solved even earlier: by *designing* the model with how it will be printed in mind.
That is design for 3D printing, the next chapter.
