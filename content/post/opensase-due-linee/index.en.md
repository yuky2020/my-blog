---
title: "Three to go down, five to get back up"
description: "Switching to the backup line is easy when the fibre is dead. When it comes and goes, you need the patience of a thermostat."
slug: "opensase-due-linee"
date: 2026-12-23T20:13:00+01:00
lastmod: 2026-12-23T20:13:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Multi-WAN
    - WireGuard
    - Python
keywords:
    - "multi WAN"
    - "isteresi"
    - "failover"
    - "WireGuard roaming"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0052"
    description: "Two lines on the site Connector."
    website: https://yuky2020.github.io/opensase/adr/0052-branch-multi-wan/
---

## The problem: the flaky fibre

A site has two lines: fibre and an LTE card as backup. When the fibre goes down, you switch to the other one.
One sentence, one `if`.

A clean failure is, in fact, easy. The hard one is the line that **sort of works and sort of does not**. One
check fails, the next succeeds, the one after fails again. A naive system jumps from one line to the other
every two seconds, and every jump disturbs everyone. The cure is worse than the disease.

## How to ask a line whether it is alive

Seeing the cable plugged in is not enough: the home router can be on with the Internet dead. You have to try
to reach **the destination you care about**, that is the Edge.

Every two seconds, on each line, the Connector opens a connection to the Edge. One second of waiting at most.

There is a trap. The backup line has to be checked too, but the operating system sends everything out of the
main one. The check for the LTE card would go out over the fibre, and would say "all good" about a line it had
never touched. So each check is bound to its own interface and has its own routing table.

```mermaid
flowchart LR
    C["ico:router Connector"] -- "check 1" --> F["ico:globo Fibre"]
    C -- "check 2" --> L["ico:telefono LTE"]
    F --> E["ico:server Edge"]
    L --> E
    C -. "3 failed: switch<br/>5 succeeded: go back" .-> S{"Active line"}
    style S fill:#fde2e4,stroke:#e63946
```

## Three to go down, five to come back up

The rule is asymmetric:

- a line is **down** after 3 failed checks *in a row*;
- it comes back **up** after 5 successful ones *in a row*.

It is called **hysteresis**, and it is the same idea as a thermostat, which does not switch the boiler on and
off at every tenth of a degree. A single lost packet proves nothing. Three in a row start to be a clue.

Why five to come back? Because the two mistakes do not cost the same. Leaving a dead line late means being
stuck: better hurry. Going back early to an unstable line means falling again right away, while the backup was
working. There you can wait.

## Changing road without hanging up

When the line changes, the site's public address changes too. A normal connection would die.

WireGuard does not. It recognises the other end by its **key**, not by its address. As soon as an authentic
packet arrives from a new place, the Edge updates the return address. At the moment of the switch the
Connector sends one right away, and the connections inside the tunnel carry on. The design goal is an outage
of under ten seconds.

## What it does not cover

- **Adding up speeds.** The two lines do not work together: one is active, the other waits.
- **The slow line.** The check says whether traffic gets through, not how well. A fibre that loses one packet
  in ten can stay "alive".
- **Cost.** If the backup is metered, the whole office ends up on it. Better to know beforehand.

## Lab

An unstable line for two minutes, and two ways of reacting. Save it as `linee.py`:

```python
import random

random.seed(11)


def linea(secondo):
    """True se il controllo riesce. Dal 60 al 180 la fibra è ballerina."""
    if 60 <= secondo < 180:
        return random.random() < 0.6
    return True


def impulsiva(esiti):
    su, cambi = True, 0
    for ok in esiti:
        if ok != su:
            su, cambi = ok, cambi + 1
    return cambi


def paziente(esiti, giu=3, tornata=5):
    """Cambia idea solo dopo una serie di esiti contrari di fila."""
    su, fila, cambi = True, 0, 0
    for ok in esiti:
        fila = fila + 1 if ok != su else 0
        if fila >= (giu if su else tornata):
            su, fila, cambi = not su, 0, cambi + 1
    return cambi


esiti = [linea(s) for s in range(0, 300, 2)]
print("controlli:", len(esiti), " falliti:", esiti.count(False))
print("cambi di linea, impulsiva:", impulsiva(esiti))
print("cambi di linea, paziente: ", paziente(esiti))

guasto = [True] * 10 + [False] * 20
print("guasto vero, secondi per accorgersene:", 3 * 2)
print("cambi con il guasto vero: ", paziente(guasto))
```

Run it with `python3 linee.py`:

```text
controlli: 150  falliti: 24
cambi di linea, impulsiva: 28
cambi di linea, paziente:  4
guasto vero, secondi per accorgersene: 6
cambi con il guasto vero:  1
```

Out of 150 checks, 24 failed. The impulsive version (`impulsiva`) switched lines 28 times, the patient one
(`paziente`) 4. With a real failure it takes 6 seconds to notice, and there is 1 switch.

Twenty-eight switches against **four**, with exactly the same data. And patience costs little: faced with a
real failure, six seconds to notice and a single switch.

Try setting `giu=1, tornata=1`: the patient version becomes the impulsive one. The whole difference is in two
numbers.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> How do you choose those numbers?</summary>
<p>You start from the time users will put up with and work backwards. Checks every 2 seconds and 3 failures make
about 6 seconds, plus the wait of each attempt: you stay under ten. The number for going back can be raised
with no hurry, because in the meantime the backup works.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Reacting quickly looks like a virtue, until you react to noise. Before changing road it is worth asking how
much evidence you need, and what it costs to be wrong in each direction.

So far everyone was talking to the same Edge. But people who travel change city, and their Edge changes with them. In the [next chapter]({{< relref "post/opensase-dove-sei" >}})
two servers are convinced they have the same laptop.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
