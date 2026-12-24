---
title: "Quattro secondi nel rumore, e sa che canzone è"
description: "Il telefono non ascolta la musica: cerca i punti più forti e controlla se le distanze tornano. Ricostruiamo il trucco con sei canzoni finte."
slug: "succede-riconosce-la-canzone"
date: 2026-12-24T11:25:00+01:00
lastmod: 2026-12-24T11:25:00+01:00
categories:
    - Software
tags:
    - "Audio"
    - "Algoritmi"
    - "Python"
keywords:
    - "Shazam"
    - "impronta audio"
    - "riconoscimento musica"
    - "Goertzel"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "Acoustic fingerprint"
    description: "Che cos'è un'impronta sonora e chi la usa."
    website: https://en.wikipedia.org/wiki/Acoustic_fingerprint
---

## Il problema: due registrazioni mai uguali

Al bar suona una canzone. Il telefono ne sente un pezzo, da metà, mescolato a tazzine e voci. In archivio c'è la versione pulita, dall'inizio.

Confrontare i due suoni è inutile: numero per numero non hanno niente in comune. Bisogna trovare qualcosa che **sopravvive al rumore**.

## Le stelle, non il cielo

In ogni istante c'è una nota più forte delle altre. Il chiacchiericcio copre le note deboli, ma di solito non quella. Se segnate solo le più forti, resta una specie di mappa stellare della canzone.

Una stella sola non dice niente. **Due stelle e la distanza tra loro** invece sono quasi una firma.

```mermaid
flowchart LR
    S["ico:telefono Suono"] --> P["ico:lente La nota più forte<br/>in ogni istante"]
    P --> C["ico:chiave Coppie: nota, nota,<br/>distanza"]
    C --> A["ico:database Archivio"]
    A --> V["ico:ok Vince la canzone<br/>con gli stessi tempi"]
```

L'ultimo passo è il più bello. Una coppia si può trovare per caso in tante canzoni. Ma se cento coppie dicono tutte "siamo al settimo secondo", non è un caso.

## Lab

Sei canzoni di note a caso, poi quattro secondi presi dal mezzo della numero 3, con sempre più rumore. Ci mette qualche secondo. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `orecchio.py`:

```python
import math
import random
from collections import Counter

HZ, PASSO = 4000, 400                              # finestre da un decimo di secondo
NOTE = [round(220 * 2 ** (i / 12)) for i in range(28)]

def canzone(seme, secondi=16):
    caso, suono = random.Random(seme), []
    for _ in range(secondi * 5):                   # cinque note al secondo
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
pezzo = canzone(3)[7 * HZ:11 * HZ]                 # quattro secondi, dal settimo
for rumore in (0, 2, 5):
    sporco = [x + caso.gauss(0, rumore) for x in pezzo]
    (primo, v1), (_, v2) = riconosci(sporco)
    print(f"rumore {rumore}: {primo[0]} dal secondo {primo[1] / 10:.1f}, "
          f"{v1} voti contro {v2}")
(primo, v1), (_, v2) = riconosci(canzone(99)[:4 * HZ])
print(f"canzone mai sentita: al massimo {v1} voti contro {v2}")
```

Il risultato, uguale a quello di `python3 orecchio.py`:

```text
rumore 0: canzone 3 dal secondo 7.0, 108 voti contro 54
rumore 2: canzone 3 dal secondo 7.0, 96 voti contro 54
rumore 5: canzone 3 dal secondo 7.0, 23 voti contro 13
canzone mai sentita: al massimo 6 voti contro 4
```

Indovina la canzone **e il punto**. All'ultima prova il rumore è diverse volte più forte della musica: i voti crollano da 108 a 23, ma la canzone resta la più votata. Quella mai sentita raccoglie 6 voti, sparsi.

Il secondo classificato non è un'altra canzone: è la stessa, spostata di un decimo di secondo.

## I limiti

- **Riconosce la registrazione, non la melodia.** Dal vivo o cantata da voi, le distanze cambiano e il trucco cade. Per il canticchiare servono altri metodi, basati su reti neurali.
- **Serve una soglia.** Qualcuno arriva sempre primo. Decidere quando rispondere "non lo so" è metà del lavoro.
- **L'archivio vero è enorme.** Milioni di brani, miliardi di coppie. Regge perché ogni coppia si cerca direttamente, come una parola in un indice.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Il telefono manda in giro quello che sente?</summary>
<p>Con questo metodo può bastare l'impronta, da cui non si riascoltano le voci. Che cosa spedisca davvero la singola app, però, lo dicono solo la sua informativa e il suo traffico.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Riconoscere non è ricordare tutto. È scegliere **poche cose che resistono** e buttare il resto.

Il ritmo serve anche a un sensore che non sente niente: nel [prossimo capitolo]({{< relref "post/succede-conta-i-passi" >}}) il telefono conta i passi.

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
