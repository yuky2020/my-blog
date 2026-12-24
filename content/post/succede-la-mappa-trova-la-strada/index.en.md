---
title: "How does the map find a route in an instant?"
description: "There are more possible routes than atoms in a room. Two almost identical programs search for them, and one looks at thirteen times fewer junctions."
slug: "succede-la-mappa-trova-la-strada"
date: 2026-12-24T11:24:00+01:00
lastmod: 2026-12-24T11:24:00+01:00
categories:
    - Software
tags:
    - "Algorithms"
    - "Maps"
    - "Python"
keywords:
    - "Dijkstra"
    - "A star"
    - "satnav"
    - "shortest path"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "Introduction to A*"
    description: "Amit Patel's illustrated guide, with examples you can play with."
    website: https://www.redblobgames.com/pathfinding/a-star/introduction.html
---

## The problem: too many roads

From home to the sea there are tens of thousands of junctions. At each one you can turn two or three ways. Trying every route doesn't call for a faster computer: it calls for more time than the universe has.

And yet the map answers before you have lifted your finger.

## Like an oil stain

The starting idea dates from 1956, by Edsger Dijkstra. You don't try routes, you let a stain spread: first the points one step away, then two, then three. When the stain touches the destination, the route is **certainly the shortest**.

The flaw is that it spreads in every direction. To get to the sea, it explores the mountains too.

```mermaid
flowchart LR
    Q["ico:globo Junction"] --> F["ico:orologio Road already done"]
    Q --> S["ico:lente Road left,<br/>as the crow flies"]
    F --> T["ico:regole Sum"]
    S --> T
    T --> N["ico:ok The next one to look at<br/>is the one with the lowest sum"]
```

**A\***, read "a star", adds just one thing: an estimate of how far is left, as the crow flies. So it prefers the junctions that head the right way.

## Lab

A random town, with walls `#`. The dots are the junctions looked at, the `o` the route found. Press **Run** below: it runs in your browser. Or save it as `strada.py`:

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

The result, the same as `python3 strada.py`:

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

The output is in Italian: each header gives the length of the route in steps and the number of junctions looked at. The route is the same length, 40 steps. But the first looked at 967 junctions, the second **73**. One line changes in the code: the estimate, which for Dijkstra is always zero.

There is one condition. The estimate **must never exaggerate**. If it says "10 kilometres to go" when there are 8, A\* may discard the best road. The straight line never exaggerates, which is why it's perfect.

## From the grid to the satnav

- **Time counts, not distance.** Each stretch weighs as much as it takes to drive, and traffic changes the weights while you drive.
- **The work is done beforehand.** On a whole continent even A\* is slow. Real services precompute shortcuts between the hubs, a bit like you think "I'll take the motorway" before you think about streets.
- **The shortest isn't the nicest.** Bends, tolls, schools, gravel roads: someone decided how much they weigh. That isn't maths, it's a choice.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> If everyone follows the same satnav, does the suggested road fill up?</summary>
<p>Yes, and it's a real problem. The best road for one person stops being the best if a thousand take it. That's how residential streets turn into shortcuts.</p>
</details>
{{< /rawhtml >}}

## Conclusion

What changes between the two programs isn't the power, it's one piece of information: knowing roughly which way the sea is.

After sight, hearing. In the [next chapter]({{< relref "post/succede-riconosce-la-canzone" >}}) the phone recognises a song in a noisy bar.

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
