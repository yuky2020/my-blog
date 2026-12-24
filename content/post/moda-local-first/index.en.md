---
title: "Two offline phones and a single shopping list"
description: "Anna removes the milk, Bruno puts it back, neither of them has signal. How they end up agreeing afterwards, without a server to decide."
slug: "moda-local-first"
date: 2026-12-24T08:14:00+01:00
lastmod: 2026-12-24T08:14:00+01:00
categories:
    - Software
tags:
    - "Local-first"
    - "CRDT"
    - "Python"
keywords:
    - "CRDT"
    - "local-first"
    - "sincronizzazione"
    - "offline"
image: "cover-en.jpg"
toc: true
links:
  - title: "crdt.tech"
    description: "A collection of articles and libraries on CRDTs."
    website: https://crdt.tech/
---

## The problem: who is right?

The list is shared. On the underground, with no network, Anna removes the milk: she bought it. Bruno removes it too, then changes his mind and puts it back, because another one is needed. They come back to the surface. Is the milk there or not?

The traditional answer is a server in charge. Whoever arrives last wins, and the other person's work vanishes. Or the "conflict: which version do you want to keep?" window shows up, which nobody has ever known how to fill in.

The **local-first** fashion starts from another idea: the data lives on your device, the app always works, and when there is network you catch up. But you need a way to catch up **without a judge**.

## Data that knows how to merge

A **CRDT** is a structure built so that merging always gives the same result, whatever order the messages arrive in, even repeated ones.

The trick for the list: you don't write "milk is there" or "milk isn't there". Every addition gets a **unique tag**, and removing means marking as removed *the tags I have seen*.

```mermaid
flowchart LR
    L1["ico:documento milk · anna-1"] -- "removed by both" --> X["ico:stop disappears"]
    L2["ico:documento milk · bruno-1"] -- "added later,<br/>Anna didn't see it" --> R["ico:ok stays"]
```

Anna can't have deleted Bruno's milk, because she didn't know it existed. So the milk stays. That is exactly what they wanted.

## Lab

The story above, then a stress test: four devices doing two hundred random actions, with scattered and duplicate messages. A thousand times. Save it as `spesa.py`:

```python
import itertools
import random

class Lista:
    """Lista della spesa condivisa: ogni aggiunta ha un'etichetta unica."""
    def __init__(self, nome):
        self.nome, self.n = nome, 0
        self.aggiunte, self.tolte = set(), set()

    def aggiungi(self, cosa):
        self.n += 1
        self.aggiunte.add((cosa, self.nome, self.n))

    def togli(self, cosa):
        # removes only the additions this device has seen
        self.tolte |= {a for a in self.aggiunte if a[0] == cosa}

    def unisci(self, altra):
        self.aggiunte |= altra.aggiunte
        self.tolte |= altra.tolte

    def vedi(self):
        return sorted({a[0] for a in self.aggiunte - self.tolte})

anna, bruno = Lista("anna"), Lista("bruno")
anna.aggiungi("latte")
anna.aggiungi("pane")
bruno.unisci(anna)

# On the underground, with no network
anna.togli("latte")                 # I bought it
bruno.togli("latte")
bruno.aggiungi("latte")             # no, we need another one
bruno.aggiungi("uova")
print("anna, offline: ", anna.vedi())
print("bruno, offline:", bruno.vedi())
anna.unisci(bruno)
bruno.unisci(anna)
print("dopo:          ", anna.vedi(), "uguali:", anna.vedi() == bruno.vedi())

# Many devices, messages out of order and repeated
def caos(seme):
    rng = random.Random(seme)
    d = [Lista(i) for i in range(4)]
    for _ in range(200):
        x = rng.choice(d)
        azione = rng.choice(["aggiungi", "togli", "unisci"])
        if azione == "unisci":
            x.unisci(rng.choice(d))
        else:
            getattr(x, azione)(rng.choice("abcdef"))
    for a, b in list(itertools.permutations(d, 2)) * 2:
        a.unisci(b)
    return len({tuple(x.vedi()) for x in d})

print("1000 prove nel caos, versioni finali diverse:", max(caos(s) for s in range(1000)))
```

Run it with `python3 spesa.py`:

```text
anna, offline:  ['pane']
bruno, offline: ['latte', 'pane', 'uova']
dopo:           ['latte', 'pane', 'uova'] uguali: True
1000 prove nel caos, versioni finali diverse: 1
```

In a thousand trials, at the end, the four devices **always** have the same list. No server, no shared clock.

The merge is a union of sets, that's all. Doing it twice changes nothing, and order doesn't matter. The two properties you need come free from the maths.

## The bill

- **Removed things stay.** The `tolte` set grows forever. Cleaning it up safely means knowing that everyone has seen everything, and that isn't easy.
- **Equal doesn't mean sensible.** If both add "eggs", only one entry appears. If two people book the last chair, the CRDT grants both. For money and limited places you still need someone
  who says no.
- **Text is harder.** To write a document together every letter has its own tag. The libraries exist and are good: it isn't a job to redo yourself.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So is the server no longer needed?</summary>
<p>Often it still is, but its role changes. It becomes a postman that holds the messages while the other devices are switched off. If it disappears, your data is still on your disk.</p>
</details>
{{< /rawhtml >}}

## Conclusion

You don't resolve the conflict better at the end: you avoid it by choosing well what to record at the start. Not the state, but who did what.

Data that goes everywhere. And programs that go everywhere? In the [next chapter]({{< relref "post/moda-webassembly" >}}) we write a 44-byte one, by hand.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
