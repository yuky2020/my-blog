---
title: "A neon city made of characters"
description: "How this site's homepage works: a Python ray tracer draws a street in the rain, and a shader translates it into terminal characters. Includes a version you can try yourself."
slug: "citta-al-neon-caratteri"
date: 2026-12-23T23:21:00+01:00
lastmod: 2026-12-23T23:21:00+01:00
categories:
    - Making
tags:
    - Python
    - WebGL
    - Hugo
    - Graphics
keywords:
    - ray tracing Python
    - shader ASCII
    - WebGL
    - cyberpunk
image: "cover-en.jpg"
toc: true
links:
  - title: "Ray Tracing in One Weekend"
    description: "The free book to start from if the lab caught your interest."
    website: https://raytracing.github.io/books/RayTracingInOneWeekend.html
  - title: "WebGL on MDN"
    description: "The documentation, with a step-by-step tutorial."
    website: https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API
  - title: "This site's code"
    description: "make-city.py and citta.js are in the repository."
    website: https://github.com/yuky2020/my-blog
---

## What you are looking at

The [homepage of this site](/) opens onto a street at night, in the rain. It is not a photo, and it is not a
downloaded 3D model. It is 194 lines of Python and 101 lines of JavaScript.

![The neon street, with WIREGUARD, 443, ZERO TRUST and OPENSASE signs reflected on the asphalt](scena.webp)

On the left, though, you cannot see the street. You see characters: `<`, `/`, `0`, `1`, `@`. Moving to the
right, they decode, and the city appears.

The work is split in two. Python computes the scene **just once** and saves it. The browser translates it into
characters **continuously**, thirty times a second.

```mermaid
flowchart LR
    P["ico:terminale make-city.py<br/>computes the scene"] --> C["ico:documento Colors<br/>150 KB"]
    P --> Z["ico:documento Distances<br/>1 KB"]
    C --> S["ico:ingranaggi Shader<br/>in the browser"]
    Z --> S
    S --> H["ico:browser Homepage"]
    style S fill:#fde2e4,stroke:#e63946
```

## Drawing by tracing light backwards

The technique is called **ray tracing**. In reality, light leaves the signs, bounces around, and lands in your
eye. Almost all of it ends up somewhere else, though, so simulating it that way would be a waste. Instead, you
go backwards: from each pixel, you shoot a ray and ask what it hits.

The buildings are boxes. To tell whether a ray hits a box, you look at one axis at a time: at what distance it
enters between the two faces, and at what distance it exits. If the intervals on all three axes overlap, the ray
passes through the box, and the largest of the three entry distances is the hit point.

No window is actually drawn. From the hit point, you figure out which tile of the facade it falls in. A small
calculation on the coordinates, which looks random but always produces the same result, decides whether the
light is on.

## The wet street trick

Almost all the atmosphere comes from the asphalt, and it costs next to nothing. When a ray touches the road, you
flip its vertical direction and send it off again. Whatever it hits is the reflection.

A perfect mirror would look fake. So the direction gets perturbed by a few waves: the signs fray apart, and the
eye reads "water".

The rest is three layers:

- **fog**, which brightens distant objects and adds depth;
- **glow**, a blurred copy of the image added to the original, making the signs look *lit*;
- **the hooded figure**, built from spheres and capsules blended together, visible almost only from its lit rim.

The first test came out nearly white: with that much light, the neon disappeared. The scene started working once
the reflected light on the facades was cut down to a twelfth.

## From pixels to characters

The browser could draw thousands of letters one by one, but doing that thirty times a second would be heavy. The
graphics card handles it instead, with a **shader**: a tiny program executed for every pixel, in parallel.

At startup, a strip of twenty characters is prepared, from emptiest to fullest: space, `.`, `:`, all the way to
`@`. Then, for every pixel:

```glsl
vec2 cellaQui = floor(px / cella);        // which cell am I in?
vec2 dentro   = fract(px / cella);        // and where inside the cell?

vec3 colore = foto(centro(cellaQui));     // a single color per cell
float luce  = dot(colore, vec3(.35, .45, .3));

float n = floor(luce * 20.);              // more light, denser character
float segno = texture2D(striscia, vec2((n + dentro.x) / 20., dentro.y)).r;

gl_FragColor = vec4(colore * segno, 1.);
```

This is a simplified version, but the whole idea is right here. The shader does not "write" anything. Each pixel
looks up the strip and copies the dot that belongs to it.

![The same patch of street: in characters on the left, decoded on the right](confronto.webp)

The decoding is a threshold that grows from left to right, with a bit of noise so the boundary is not a straight
line. The distance map is used when you move the mouse: what is close shifts more than what is far away.

## Going easy on the reader

An animated homepage can warm up a phone for no reason. So:

- the animation pauses when the street scrolls off screen or the tab moves to the background;
- anyone who asked the OS for reduced motion sees a single static frame;
- without WebGL, the image stays put, since it is already the section background.

Title and buttons are regular text on top of the scene. A screen reader never encounters a single character of
the city.

## Lab

Here is the same idea in miniature: buildings, windows, two signs, fog, and a wet street, in pure Python.
Save it as `strada.py`:

```python
import math

LARGO, ALTO = 68, 28
SEGNI = " .:-=+*x#%@"

# Buildings: x0, x1, height, z0, z1
PALAZZI = []
for i in range(9):
    z = 3 + i * 7
    PALAZZI.append((-16, -4, 8 + i * 5 % 9, z, z + 6))
    PALAZZI.append((4, 16, 10 + i * 7 % 8, z, z + 6))

# Neon signs: x0, x1, y0, y1, z
INSEGNE = [(-3.9, -2.6, 2.5, 7.5, 12), (2.4, 3.9, 3.5, 9.5, 15)]


def colpisce(o, d, scatola):
    """Distanza a cui il raggio entra nel palazzo, oppure None."""
    x0, x1, h, z0, z1 = scatola
    entra, esce = 0.001, 1e9
    for origine, verso, a, b in zip(o, d, (x0, -1, z0), (x1, h, z1)):
        if abs(verso) < 1e-9:
            if not a <= origine <= b:
                return None
            continue
        t0, t1 = sorted(((a - origine) / verso, (b - origine) / verso))
        entra, esce = max(entra, t0), min(esce, t1)
    return entra if entra < esce else None


def luce(o, d, rimbalzi=1):
    """Quanta luce arriva lungo il raggio che parte da o in direzione d."""
    vicino, valore = 1e9, 0.22 * math.exp(-3 * max(d[1], 0))      # the sky
    for p in PALAZZI:
        t = colpisce(o, d, p)
        if t and t < vicino:
            y, z = o[1] + d[1] * t, o[2] + d[2] * t
            finestra = 0.35 < z / 2.2 % 1 and 0.4 < y / 2.2 % 1 and y > 2.4
            accesa = finestra and (int(z / 2.2) * 5 + int(y / 2.2) * 3) % 7 < 3
            nebbia = 0.16 * (1 - math.exp(-z / 30))
            vicino, valore = t, (0.5 if accesa else 0.02) + nebbia
    for x0, x1, y0, y1, z in INSEGNE:
        t = (z - o[2]) / d[2]
        if 0 < t < vicino and x0 < o[0] + d[0] * t < x1 and y0 < o[1] + d[1] * t < y1:
            vicino, valore = t, 1.0
    if d[1] < 0 and rimbalzi:                                     # the wet street
        t = -o[1] / d[1]
        if t < vicino:
            p = (o[0] + d[0] * t, 0.0, o[2] + d[2] * t)
            onda = 0.03 * math.sin(p[2] * 9 + p[0] * 3)
            return 0.7 * luce(p, (d[0] + onda, -d[1], d[2]), rimbalzi - 1)
    return valore


for riga in range(ALTO):
    testo = ""
    for colonna in range(LARGO):
        x = (colonna + 0.5) / LARGO * 2 - 1
        y = (0.58 - (riga + 0.5) / ALTO) * 2 * ALTO / LARGO * 2   # characters are twice as tall
        v = luce((0, 1.7, 0), (x, y, 1.0))
        testo += SEGNI[min(int(v ** 0.7 * len(SEGNI)), len(SEGNI) - 1)]
    print(testo.rstrip())
```

Run it with `python3 strada.py`, in a terminal at least 68 columns wide:

```text
.......................                    .........................
........xx..............                   ...............xx........
........xxxx............                  :.............xxxx........
........xxxxx.........x..                ::..x.........xxxxx........
........xxxxx......xx.xx.                ::.xx.xx......xxxxx........
**........xxx......xxx.xx...............x:xxx.xxx......xxx........**
***.........x...xx...x..x...............:::x..x...xx...x.........***
***.............xxx....................@@@@......xxx.............***
***..............xx....@@@@x:..........@@@@......xx..............***
***....................@@@@::.........:@@@@......................***
.**....................@@@@::::.......:@@@@x.....................**.
.......................@@@@:::x::::::x:@@@@x........................
...................xxxx@@@@x:::::::::::@@@@..xxxx...................
...................xxxx@@@@::::::::::::@@@@.xxxxx...................
.......................@@@@:::x:----:x:::::.........................
.........................:::::::----:::::::.........................
.........................::::::::::::::::::.........................
.........................:::..::::::::..:::.........................
..............................:::::::*..............................
............................+::.....::+.............................
.............................::*.....:..+...........................
...........................+..:::....*..+...........................
.....    ..............###...:........:+##.................    .....
         .............+###..+::.......*###..+..............
         .........+++.+####............####..+.+++.........
         ..........+++.###..           .###+..+++..........
         ..........++..####++         .###......++.........
         .............####              ###................
```

The two columns of `@` are the signs. The `#` smudges at the bottom are their reflections. Try to:

- change `0.03` to `0`: the street becomes a mirror;
- change `0.7` to `0.2`: the rain stops;
- add a row to `INSEGNE`: its reflection shows up automatically.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why not compute the whole scene in the browser, since there is already a shader?</summary>
<p>You could, and the camera could move around freely. But every visitor would redo the exact same math on
every frame, even on a five-year-old phone. The scene never changes, so computing it once is enough. Only
150 KB travels over the network, less than many photographs.</p>
</details>
{{< /rawhtml >}}

## Conclusion

None of the pieces is complicated: boxes, an imperfect mirror, a strip of characters. The effect comes from
adding them up, and even more from what you take away. The night only started looking right once the light was
turned down.

The signs, by the way, are topics from this blog. Behind OPENSASE there is
[a whole series]({{< relref "post/opensase-la-serie" >}}), and 443 has
[a story that starts in a hotel]({{< relref "post/opensase-wireguard-tls-443" >}}).
