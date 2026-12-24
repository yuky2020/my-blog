---
title: "Four seconds in the noise, and it knows the song"
description: "The phone doesn't listen to the music: it looks for the loudest points and checks whether the distances add up. Let's rebuild the trick with six fake songs."
slug: "succede-riconosce-la-canzone"
date: 2026-12-24T11:25:00+01:00
lastmod: 2026-12-24T11:25:00+01:00
categories:
    - Software
tags:
    - "Audio"
    - "Algorithms"
    - "Python"
keywords:
    - "Shazam"
    - "audio fingerprint"
    - "music recognition"
    - "Goertzel"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "Acoustic fingerprint"
    description: "What an acoustic fingerprint is and who uses it."
    website: https://en.wikipedia.org/wiki/Acoustic_fingerprint
---

## The problem: no two recordings are ever the same

A song is playing in a bar. The phone hears a piece of it, from the middle, mixed with cups and voices. The archive holds the clean version, from the start.

Comparing the two sounds is useless: number by number they have nothing in common. You need to find something that **survives the noise**.

## The stars, not the sky

At every instant there is one note louder than the others. The chatter drowns the weak notes, but usually not that one. If you mark only the loudest ones, what is left is a sort of star map of the song.

A single star says nothing. **Two stars and the distance between them**, though, are almost a signature.

```mermaid
flowchart LR
    S["ico:telefono Sound"] --> P["ico:lente The loudest note<br/>at every instant"]
    P --> C["ico:chiave Pairs: note, note,<br/>distance"]
    C --> A["ico:database Archive"]
    A --> V["ico:ok The song with matching<br/>timings wins"]
```

The last step is the best one. A pair can turn up by chance in many songs. But if a hundred pairs all say "we are at the seventh second", it's not chance.

## Lab

Six songs of random notes, then four seconds taken from the middle of number 3, with more and more noise. It takes a few seconds. Press **Run** below: it runs in your browser. Or save it as `orecchio.py`:

```python
import math
import random
from collections import Counter

HZ, PASSO = 4000, 400                              # windows of a tenth of a second
NOTE = [round(220 * 2 ** (i / 12)) for i in range(28)]

def canzone(seme, secondi=16):
    caso, suono = random.Random(seme), []
    for _ in range(secondi * 5):                   # five notes per second
        f, g = caso.sample(NOTE, 2)
        f, g = 2 * math.pi * f / HZ, 2 * math.pi * g / HZ
        suono += [math.sin(f * t) + .7 * math.sin(g * t) for t in range(HZ // 5)]
    return suono

def forza(pezzo, f):
    """Quanta energia c'e' alla frequenza f (algoritmo di Goertzel)."""
    c, a, b = 2 * math.cos(2 * math.pi * f / HZ), 0.0, 0.0
    for x in pezzo:
        a, b = x + c * a - b, a
    return a * a + b * b - c * a * b

def impronte(suono):
    """Per ogni istante la nota piu' forte, poi coppie: (nota, nota dopo, distanza)."""
    picchi = [max(NOTE, key=lambda f: forza(suono[i:i + PASSO], f))
              for i in range(0, len(suono) - PASSO + 1, PASSO)]
    return [((picchi[t], picchi[t + d], d), t) for t in range(len(picchi))
            for d in (2, 4, 6) if t + d < len(picchi)]

archivio = {}
for n in range(6):
    for impronta, t in impronte(canzone(n)):
        archivio.setdefault(impronta, []).append((f"canzone {n}", t))

def riconosci(suono):
    voti = Counter((nome, t0 - t) for imp, t in impronte(suono)
                   for nome, t0 in archivio.get(imp, []))
    return voti.most_common(2)

caso = random.Random(42)
pezzo = canzone(3)[7 * HZ:11 * HZ]                 # four seconds, from the seventh
for rumore in (0, 2, 5):
    sporco = [x + caso.gauss(0, rumore) for x in pezzo]
    (primo, v1), (_, v2) = riconosci(sporco)
    print(f"rumore {rumore}: {primo[0]} dal secondo {primo[1] / 10:.1f}, "
          f"{v1} voti contro {v2}")
(primo, v1), (_, v2) = riconosci(canzone(99)[:4 * HZ])
print(f"canzone mai sentita: al massimo {v1} voti contro {v2}")
```

The result, the same as `python3 orecchio.py`:

```text
rumore 0: canzone 3 dal secondo 7.0, 108 voti contro 54
rumore 2: canzone 3 dal secondo 7.0, 96 voti contro 54
rumore 5: canzone 3 dal secondo 7.0, 23 voti contro 13
canzone mai sentita: al massimo 6 voti contro 4
```

The output is in Italian: for each noise level (`rumore`) it gives the song found, the second it starts from and the votes against the runner-up. The last line is for a song it has never heard. It guesses the song **and the spot**. In the last test the noise is several times louder than the music: the votes collapse from 108 to 23, but the song is still the most voted. The one never heard collects 6 votes, scattered.

The runner-up is not another song: it's the same one, shifted by a tenth of a second.

## The limits

- **It recognises the recording, not the melody.** Played live or sung by you, the distances change and the trick fails. Humming needs other methods, based on neural networks.
- **You need a threshold.** Someone always comes first. Deciding when to answer "I don't know" is half the job.
- **The real archive is huge.** Millions of tracks, billions of pairs. It holds up because each pair is looked up directly, like a word in an index.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Does the phone send around what it hears?</summary>
<p>With this method the fingerprint can be enough, and you can't listen back to voices from it. What a given app really sends, though, only its privacy notice and its traffic will tell you.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Recognising isn't remembering everything. It's choosing **a few things that hold up** and throwing away the rest.

Rhythm is also useful to a sensor that hears nothing: in the [next chapter]({{< relref "post/succede-conta-i-passi" >}}) the phone counts your steps.

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
