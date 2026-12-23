---
title: "Una città al neon fatta di caratteri"
description: "Come funziona la homepage di questo sito: un ray tracer in Python disegna una strada sotto la pioggia, e uno shader la traduce in caratteri da terminale. Con una versione da provare."
slug: "citta-al-neon-caratteri"
date: 2026-12-23T23:21:00+01:00
lastmod: 2026-12-23T23:21:00+01:00
categories:
    - Making
tags:
    - Python
    - WebGL
    - Hugo
    - Grafica
keywords:
    - ray tracing Python
    - shader ASCII
    - WebGL
    - cyberpunk
image: "cover.png"
toc: true
links:
  - title: "Ray Tracing in One Weekend"
    description: "Il libro gratuito da cui partire, se il laboratorio vi ha incuriosito."
    website: https://raytracing.github.io/books/RayTracingInOneWeekend.html
  - title: "WebGL su MDN"
    description: "La documentazione, con un tutorial passo per passo."
    website: https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API
  - title: "Il codice di questo sito"
    description: "make-city.py e citta.js sono nel repository."
    website: https://github.com/yuky2020/my-blog
---

## Che cosa state guardando

La [homepage di questo sito](/) si apre su una strada di notte, sotto la pioggia. Non è una foto e non è un
modello 3D scaricato. Sono 194 righe di Python e 101 di JavaScript.

![La strada al neon, con le insegne WIREGUARD, 443, ZERO TRUST e OPENSASE riflesse sull'asfalto](scena.webp)

A sinistra però la strada non si vede. Si vedono caratteri: `<`, `/`, `0`, `1`, `@`. Andando verso destra si
decifrano, e la città appare.

Il lavoro è diviso in due. Python calcola la scena **una volta sola** e la salva. Il browser la traduce in
caratteri **di continuo**, trenta volte al secondo.

```mermaid
flowchart LR
    P["ico:terminale make-city.py<br/>calcola la scena"] --> C["ico:documento Colori<br/>150 KB"]
    P --> Z["ico:documento Distanze<br/>1 KB"]
    C --> S["ico:ingranaggi Shader<br/>nel browser"]
    Z --> S
    S --> H["ico:browser Homepage"]
    style S fill:#fde2e4,stroke:#e63946
```

## Disegnare seguendo la luce al contrario

La tecnica si chiama **ray tracing**. Nella realtà la luce parte dalle insegne, rimbalza e finisce nell'occhio.
Quasi tutta però finisce altrove, e simularla sarebbe uno spreco. Quindi si va al contrario: da ogni pixel si fa
partire un raggio e ci si chiede che cosa incontra.

I palazzi sono scatole. Per sapere se un raggio colpisce una scatola si guarda un asse alla volta: a che
distanza entra tra le due facce, e a che distanza esce. Se gli intervalli dei tre assi si sovrappongono, il
raggio passa per la scatola, e la distanza più grande tra le tre entrate è il punto colpito.

Nessuna finestra è disegnata. Dal punto colpito si ricava in quale riquadro della facciata si trova. Un piccolo
calcolo sulle coordinate, che sembra casuale ma dà sempre lo stesso risultato, decide se la luce è accesa.

## Il trucco della strada bagnata

L'atmosfera viene quasi tutta dall'asfalto, e costa pochissimo. Quando un raggio tocca la strada si inverte la
sua direzione verticale e lo si fa ripartire. Quello che trova è il riflesso.

Uno specchio perfetto sembrerebbe finto. Quindi la direzione viene disturbata da qualche onda: le insegne si
sfilacciano, e l'occhio legge "acqua".

Il resto sono tre strati:

- **la nebbia**, che schiarisce ciò che è lontano e dà profondità;
- **l'alone**, una copia sfocata dell'immagine sommata all'originale, che fa sembrare *accese* le insegne;
- **la figura incappucciata**, fatta di sfere e capsule fuse insieme, visibile quasi solo dal bordo illuminato.

La prima prova era quasi bianca: con tanta luce il neon spariva. La scena ha cominciato a funzionare quando le
luci riflesse sulle facciate sono state ridotte a un dodicesimo.

## Da pixel a caratteri

Il browser potrebbe scrivere migliaia di lettere una per una, ma rifarlo trenta volte al secondo sarebbe
pesante. Se ne occupa la scheda grafica, con uno **shader**: un programma minuscolo che viene eseguito per ogni
pixel, in parallelo.

All'avvio si prepara una striscia con venti caratteri, dal più vuoto al più pieno: spazio, `.`, `:`, fino a
`@`. Poi, per ogni pixel:

```glsl
vec2 cellaQui = floor(px / cella);        // in quale casella sono?
vec2 dentro   = fract(px / cella);        // e in che punto della casella?

vec3 colore = foto(centro(cellaQui));     // un solo colore per casella
float luce  = dot(colore, vec3(.35, .45, .3));

float n = floor(luce * 20.);              // più luce, carattere più pieno
float segno = texture2D(striscia, vec2((n + dentro.x) / 20., dentro.y)).r;

gl_FragColor = vec4(colore * segno, 1.);
```

È una versione semplificata, ma l'idea è tutta qui. Lo shader non "scrive" nulla. Ogni pixel guarda la striscia
e copia il puntino che gli spetta.

![Lo stesso riquadro della strada: a sinistra in caratteri, a destra decifrato](confronto.webp)

La decifratura è una soglia che cresce da sinistra a destra, con un po' di disordine perché il confine non sia
una riga dritta. L'immagine delle distanze serve invece quando si muove il mouse: ciò che è vicino si sposta più
di ciò che è lontano.

## Non pesare su chi legge

Una homepage animata può scaldare un telefono per niente. Quindi:

- l'animazione si ferma quando la strada esce dallo schermo o la scheda passa in secondo piano;
- chi ha chiesto al sistema di ridurre le animazioni vede un solo fotogramma;
- senza WebGL resta l'immagine, che è già lo sfondo della sezione.

Titolo e pulsanti sono testo normale sopra la scena. Un lettore di schermo non incontra nemmeno un carattere
della città.

## Lab

Questa è la stessa idea in miniatura: palazzi, finestre, due insegne, nebbia e strada bagnata, in Python puro.
Salvate come `strada.py`:

```python
import math

LARGO, ALTO = 68, 28
SEGNI = " .:-=+*x#%@"

# Palazzi: x0, x1, altezza, z0, z1
PALAZZI = []
for i in range(9):
    z = 3 + i * 7
    PALAZZI.append((-16, -4, 8 + i * 5 % 9, z, z + 6))
    PALAZZI.append((4, 16, 10 + i * 7 % 8, z, z + 6))

# Insegne luminose: x0, x1, y0, y1, z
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
    vicino, valore = 1e9, 0.22 * math.exp(-3 * max(d[1], 0))      # il cielo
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
    if d[1] < 0 and rimbalzi:                                     # la strada bagnata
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
        y = (0.58 - (riga + 0.5) / ALTO) * 2 * ALTO / LARGO * 2   # i caratteri sono alti il doppio
        v = luce((0, 1.7, 0), (x, y, 1.0))
        testo += SEGNI[min(int(v ** 0.7 * len(SEGNI)), len(SEGNI) - 1)]
    print(testo.rstrip())
```

Eseguitelo con `python3 strada.py`, in un terminale largo almeno 68 colonne:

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

Le due colonne di `@` sono le insegne. Le macchie di `#` in basso sono i loro riflessi. Provate a:

- cambiare `0.03` in `0`: la strada diventa uno specchio;
- cambiare `0.7` in `0.2`: smette di piovere;
- aggiungere una riga a `INSEGNE`: il riflesso compare da solo.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non calcolare tutta la scena nel browser, visto che c'è già uno shader?</summary>
<p>Si può fare, e la telecamera potrebbe muoversi liberamente. Ma ogni visitatore rifarebbe gli stessi calcoli a
ogni fotogramma, anche su un telefono di cinque anni fa. La scena non cambia mai, quindi basta calcolarla una
volta. In rete viaggiano 150 KB, meno di molte fotografie.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Nessun pezzo è complicato: scatole, uno specchio imperfetto, una striscia di caratteri. L'effetto nasce dalla
somma, e soprattutto da quello che si toglie. La notte è venuta bene quando si è spenta la luce.

Le insegne, tra l'altro, sono argomenti del blog. Dietro OPENSASE c'è
[una serie intera]({{< relref "post/opensase-la-serie" >}}), e il 443 ha
[una storia che comincia in un hotel]({{< relref "post/opensase-wireguard-tls-443" >}}).
