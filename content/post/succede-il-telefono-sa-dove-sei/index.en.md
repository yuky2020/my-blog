---
title: "GPS doesn't know where you are. You work it out yourself"
description: "Satellites only keep repeating what time it is. Your position comes from four delays, and one of them is there to fix the clock in your pocket."
slug: "succede-il-telefono-sa-dove-sei"
date: 2026-12-24T11:23:00+01:00
lastmod: 2026-12-24T11:23:00+01:00
categories:
    - Software
tags:
    - "GPS"
    - "Python"
    - "Mathematics"
keywords:
    - "GPS"
    - "trilateration"
    - "satellites"
    - "clocks"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "GPS"
    description: "Bartosz Ciechanowski's interactive explanation, with models you can rotate."
    website: https://ciechanow.ski/gps/
---

## The problem: nobody is watching you

People say "the satellite located me". It is the other way around. GPS satellites just broadcast, like a radio station, and have no idea you exist. That is why GPS still works in airplane mode.

Stripped to the bone, the message they repeat is: *I am satellite X, I am here, the time is Y*. Your phone does everything else.

## Delay becomes distance

The message travels at the speed of light. If it arrives 70 milliseconds late, the satellite is about 21,000 kilometers away. With three distances you find a point.

There is a catch. Satellites carry atomic clocks; you carry a tiny piece of quartz. If it is off by one **millionth** of a second, the distance is off by 300 meters.

```mermaid
flowchart LR
    S1["ico:orologio Satellite 1"] --> T["ico:telefono Phone<br/>four delays"]
    S2["ico:orologio Satellite 2"] --> T
    S3["ico:orologio Satellite 3"] --> T
    S4["ico:orologio Satellite 4"] --> T
    T --> P["ico:globo Where am I"]
    T --> O["ico:ok What time is it really"]
```

The fix is neat. The clock error is the same for every satellite, so it is just **a fourth unknown**. Four unknowns take four satellites.

## Lab

The code below actually runs: press **Run**, and Python starts in your browser with nothing to install. With **Edit** you can change the numbers.

Four satellites in realistic positions, and a phone somewhere near Rome whose clock is one millisecond fast. We start from the center of the Earth and refine the guess. If you prefer your own computer, save it as `satelliti.py`:

```python
from math import dist

C = 299_792.458                                    # km per second
SATELLITI = [(15600, 7540, 20140), (18760, 2750, 18610),
             (17610, 14630, 13480), (19170, 610, 18390)]   # km
VERO = (4642.0, 1028.0, 4236.0)                    # somewhere near Rome
RITARDO = 0.001                                    # clock fast by one millisecond

# The phone only measures times: arrival time minus the time written in the message.
misure = [C * (dist(s, VERO) / C + RITARDO) for s in SATELLITI]

def risolvi(a, b):
    """Sistema lineare, metodo di Gauss."""
    n, m = len(b), [r[:] + [v] for r, v in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]

def posizione(quanti, giri=8):
    stima = [0.0] * quanti                         # starting point: the center of the Earth
    for giro in range(giri):
        righe, scarti = [], []
        for s, misura in zip(SATELLITI[:quanti], misure):
            d = dist(s, stima[:3])
            righe.append(([(stima[i] - s[i]) / d for i in range(3)] + [1.0])[:quanti])
            scarti.append(misura - d - (stima[3] if quanti == 4 else 0))
        stima = [x + dx for x, dx in zip(stima, risolvi(righe, scarti))]
        if quanti == 4 and giro < 5:
            print(f"  giro {giro + 1}: errore {dist(stima[:3], VERO):12.6f} km")
    return stima

print("quattro satelliti:")
s = posizione(4)
print(f"  orologio del telefono avanti di {s[3] / C * 1000:.6f} millisecondi")
print(f"tre satelliti, orologio creduto giusto: errore {dist(posizione(3), VERO):.0f} km")
print(f"un milionesimo di secondo vale {C / 1e6 * 1000:.0f} metri")
```

The output, identical to running `python3 satelliti.py`:

```text
quattro satelliti:
  giro 1: errore  1928.049749 km
  giro 2: errore   172.585016 km
  giro 3: errore     1.393148 km
  giro 4: errore     0.000091 km
  giro 5: errore     0.000000 km
  orologio del telefono avanti di 1.000000 millisecondi
tre satelliti, orologio creduto giusto: errore 317 km
un milionesimo di secondo vale 300 metri
```

Starting more than six thousand kilometers away, in four rounds the error drops below ten centimeters. On top of that, the phone has figured out the exact time. If it trusts its own clock instead, it lands **317 kilometers off**.

### Try breaking it

- **A terrible clock.** Set `RITARDO = 1`, a full second. With four satellites the position stays accurate: the entire error ends up in the fourth unknown.
- **A different place.** Replace `VERO` with another point's coordinates, for example `(4201.0, 172.0, 4780.0)`, somewhere near Paris.

## The real world gets in the way

- **Air slows the signal down.** The atmosphere adds meters of error, and recent phones cancel part of it by listening on two frequencies.
- **Buildings create echoes.** In a narrow street the signal bounces and the path looks longer. That is why the blue dot jumps to the opposite sidewalk.
- **It starts slow.** To know where the satellites are, you have to listen to them for about thirty seconds. Phones cheat: they download the orbits over the internet, which is why the dot shows up right away.
- **Einstein sends the bill.** Clocks in orbit run faster than ours by about 38 millionths of a second per day. Without compensation, the error would grow by kilometers every day.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So who actually knows where I am?</summary>
<p>The apps you gave permission to. The calculation is private; what the phone does with the result is not. Indoors, it also uses nearby Wi-Fi networks and cell towers, and often asks a server for help to do that.</p>
</details>
{{< /rawhtml >}}

## Conclusion

GPS is a system for distributing time. Position is a side effect, and a very good one.

Now you know where you are. Finding out how to reach your destination takes a different idea, in the [next chapter]({{< relref "post/succede-la-mappa-trova-la-strada" >}}).

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
