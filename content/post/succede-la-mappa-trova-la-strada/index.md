---
title: "Come fa la mappa a trovare la strada in un attimo"
description: "Le strade possibili sono più degli atomi di una stanza. Due programmi quasi uguali le cercano, e uno guarda tredici volte meno incroci."
slug: "succede-la-mappa-trova-la-strada"
date: 2026-12-24T11:24:00+01:00
lastmod: 2026-12-24T11:24:00+01:00
categories:
    - Software
tags:
    - "Algoritmi"
    - "Mappe"
    - "Python"
keywords:
    - "Dijkstra"
    - "A star"
    - "navigatore"
    - "percorso più breve"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "Introduction to A*"
    description: "La guida illustrata di Amit Patel, con esempi da toccare."
    website: https://www.redblobgames.com/pathfinding/a-star/introduction.html
---

## Il problema: troppe strade

Da casa al mare ci sono decine di migliaia di incroci. A ognuno si può girare in due o tre modi. Provare tutti i percorsi non richiede un computer più veloce: richiede più tempo di quello che ha l'universo.

Eppure la mappa risponde prima che abbiate posato il dito.

## Come una macchia d'olio

L'idea di partenza è del 1956, di Edsger Dijkstra. Non si provano i percorsi, si allarga una macchia: prima i punti a un passo, poi a due, poi a tre. Quando la macchia tocca l'arrivo, la strada è **sicuramente la più corta**.

Il difetto è che si allarga da tutte le parti. Per andare al mare, esplora anche la montagna.

```mermaid
flowchart LR
    Q["ico:globo Incrocio"] --> F["ico:orologio Strada già fatta"]
    Q --> S["ico:lente Strada che manca,<br/>a occhio"]
    F --> T["ico:regole Somma"]
    S --> T
    T --> N["ico:ok Il prossimo da guardare<br/>è quello con la somma minore"]
```

**A\***, che si legge "a star", aggiunge una sola cosa: una stima di quanto manca, in linea d'aria. Così preferisce gli incroci che vanno nella direzione giusta.

## Lab

Una città a caso, con i muri `#`. I punti sono gli incroci guardati, le `o` la strada trovata. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `strada.py`:

```python
import heapq
import random

L, A = 61, 25
caso = random.Random(8)
muri = {(x, y) for x in range(L) for y in range(A) if caso.random() < .24}
PARTENZA, ARRIVO = (18, 12), (54, 12)
muri -= {PARTENZA, ARRIVO}

def strada(stima):
    """Esplora sempre il punto piu' promettente: strada fatta + strada stimata."""
    coda = [(stima(PARTENZA), 0, PARTENZA)]
    costo, da, visti = {PARTENZA: 0}, {}, set()
    while coda:
        qui = heapq.heappop(coda)[2]
        fatti = costo[qui]
        if qui in visti:
            continue
        visti.add(qui)
        if qui == ARRIVO:
            break
        x, y = qui
        for v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= v[0] < L and 0 <= v[1] < A and v not in muri \
                    and fatti + 1 < costo.get(v, 1e9):
                costo[v], da[v] = fatti + 1, qui
                heapq.heappush(coda, (fatti + 1 + stima(v), -fatti - 1, v))
    via, p = [], ARRIVO
    while p != PARTENZA:
        via.append(p)
        p = da[p]
    return via, visti

def disegna(via, visti):
    segni = {**{p: "#" for p in muri}, **{p: "." for p in visti}, **{p: "o" for p in via}}
    segni[PARTENZA], segni[ARRIVO] = "A", "B"
    for y in range(A):
        print("".join(segni.get((x, y), " ") for x in range(L)).rstrip())

for nome, stima in (("Dijkstra", lambda p: 0),
                    ("A*", lambda p: abs(p[0] - ARRIVO[0]) + abs(p[1] - ARRIVO[1]))):
    via, visti = strada(stima)
    print(f"{nome}: strada di {len(via)} passi, {len(visti)} incroci guardati")
    disegna(via, visti)
```

Il risultato, uguale a quello di `python3 strada.py`:

```text
Dijkstra: strada di 40 passi, 967 incroci guardati
#...#.#..#.............###..#..#.....#.........  ##     ##
...##......#............##.#......#.#......#....#       #
#....#....#...#.#.##.........#..........#.# #.##     #    #
..............#..#.##........#........#....#....#.#   # # ##
#.##..#....#.#...#........#.#..##........#...#....#   ##
..#......#.......#........#.......#...#....#.....#  ##
...........###.#..............#...#......#..###..## #      ##
#..##.....#....#....#..####......#...#...#.........##.     #
..#.......#.....##...#.#..##....#.##.....#.#.##.#.###.#
.#.###.........#...####.#......##...#.....#......#.#...
.#...##..##.....#.................#....#.#oooooooooo...####
....#.......#..........#ooooooooooooooooooo.#.#...#ooo. # ###
#.#..#....#....#..Aoooooo...#..###....#.#.......#..##oB #
 #........#.#.....#....#.....#.#....#....#............. #
#.#..........#......#.##..........#....#....#...##.###
#..#.........#...#....#...##.#....######...####.......      #
#..###.........#..#...#..#.......### #....#.....#....#   #  #
...#...#.......#..#...#.............#.#..# ..#......  # #  #
...............####.............#...#..#..#.#......  ####
....##......#...#..#.#..#....#.#....##.##.#...#.#.#        #
...............#.....#..........##.#......#...#..  #   #
###....#....#.....#............#.#.##..#......#.# # #   #  #
........#...##.............#.#...........###...       #
.##.#.#......#........#.#.#....#.#.#.##.#  ...   ##       #
#  ###...#.##..........# ##.#.....#..##.#   .         #  ## #
A*: strada di 40 passi, 73 incroci guardati
#   # #  #             ###  #  #     #           ##     ##
   ##      #            ## #      # #      #    #       #
#    #    #   # # ##         #          # # # ##     #    #
              #  # ##        #        #    #    # #   # # ##
# ##  #    # #   #        # #  ##        #   #    #   ##
  #      #       #        #       #   #    #     #  ##
           ### #              #   #      #  ###  ## #      ##
#  ##     #    #    #  ####      #   #   #         ##      #
  #       #     ##   # #  ##    # ##     # # ## # ### #
 # ###         #   #### #      ##   #     #      # #
 #   ##  ##     #                 #    # #             ####
    #       #     .....#...ooooooooooooooo..# #...#     # ###
# #  #    #    # .Aooooooooo#..###....#.#ooooooo#..##oB #
 #        # #     #....#.....# #    #    #     ooooooo  #
# #          #      # ##          #    #    #   ## ###
#  #         #   #    #   ## #    ######   ####             #
#  ###         #  #   #  #       ### #    #     #    #   #  #
   #   #       #  #   #             # #  #   #        # #  #
               ####             #   #  #  # #        ####
    ##      #   #  # #  #    # #    ## ## #   # # #        #
               #     #          ## #      #   #    #   #
###    #    #     #            # # ##  #      # # # #   #  #
        #   ##             # #           ###          #
 ## # #      #        # # #    # # # ## #        ##       #
#  ###   # ##          # ## #     #  ## #             #  ## #
```

La strada è lunga uguale, 40 passi. Ma il primo ha guardato 967 incroci, il secondo **73**. Nel codice cambia una riga: la stima, che per Dijkstra vale sempre zero.

C'è una condizione. La stima **non deve mai esagerare**. Se dice "mancano 10 chilometri" quando ne mancano 8, A\* può scartare la strada migliore. La linea d'aria non esagera mai, e per questo è perfetta.

## Dalla griglia al navigatore

- **Non conta la distanza, conta il tempo.** Ogni tratto pesa quanto ci si mette, e il traffico cambia i pesi mentre guidate.
- **Il lavoro si fa prima.** Su un continente intero anche A\* è lento. I servizi veri calcolano in anticipo delle scorciatoie tra gli snodi, un po' come voi pensate "prendo l'autostrada" prima di pensare alle vie.
- **La più corta non è la più bella.** Curve, pedaggi, scuole, strade bianche: qualcuno ha deciso quanto pesano. Non è matematica, è una scelta.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Se tutti seguono lo stesso navigatore, la strada consigliata si riempie?</summary>
<p>Sì, ed è un problema vero. La strada migliore per uno smette di esserlo se la prendono in mille. Le vie di quartiere trasformate in scorciatoie nascono così.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Tra i due programmi non cambia la potenza, cambia un'informazione: sapere più o meno da che parte sta il mare.

Dopo la vista, l'udito. Nel [prossimo capitolo]({{< relref "post/succede-riconosce-la-canzone" >}}) il telefono riconosce una canzone in un bar rumoroso.

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
