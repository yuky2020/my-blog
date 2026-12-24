---
title: "Two boxes and one question: who is in charge?"
description: "The second machine does not double reliability: it adds disagreement. VRRP, split brain and a referee with the last word."
slug: "opensase-due-scatole"
date: 2026-12-23T20:12:00+01:00
lastmod: 2026-12-23T20:12:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - High Availability
    - VRRP
    - Python
keywords:
    - "VRRP"
    - "split brain"
    - "high availability"
    - "failover"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0041"
    description: "Sites, high availability and per-host rules."
    website: https://yuky2020.github.io/opensase/adr/0041-branch-sites-ha-per-host-policy/
---

## The problem: two boxes, one office

A site connects to the company with a Connector. If it breaks, the office is cut off. The solution looks
elementary: put in two.

But two devices doing the same thing raise a question that a single one never does: **who is in charge now?**
And the worse version: what happens if both answer "me"?

## Inside the office: a borrowed address

The computers at the site know only one address to send traffic to. They cannot choose between two.

So the two boxes share a **virtual address**. The primary holds it, and about once a second announces "I am
here". If the announcements stop, the backup takes it. It is a classic protocol, called VRRP, and the switch
takes about three seconds.

## Outside the office: who gets the mail

VRRP solves half the problem. The other half is in the opposite direction: the Edges need to know **which**
box to deliver the site's traffic to.

The box that takes over declares it to the Control Plane. The Control Plane moves the routes in a single
operation, and the Edges notice at their next sync.

```mermaid
flowchart LR
    PC["ico:portatile Office"] --> V(("Virtual<br/>address"))
    V --> A["ico:router Box A"]
    V -.-> B["ico:router Box B"]
    A == "tunnel" ==> E["ico:server Edge"]
    B -. "backup tunnel" .-> E
    B -- "I am in charge now" --> C["ico:lucchetto Control Plane"]
    C -- "only one active" --> E
    style C fill:#fde2e4,stroke:#e63946
```

It could all have been done from the Control Plane, without VRRP. That was rejected: the office computers
still need a single address, and a timeout checked from far away is slower.

## Split brain

Now the ugly case. The cable *between* the two boxes fails. Each stops hearing the other and concludes it is
dead. Both declare themselves primary. It is called **split brain**.

With two data stores it would be a disaster, because each would write its own truth. Here the damage is
contained by a precise choice: **the boxes do not decide, they ask**. For the Control Plane a site has only
one active box. Every change increments a counter, the *epoch*, and goes into the log.

The Edge accepts the site's traffic only from whoever holds the routes. The other can believe it is primary as
much as it likes: its packets are dropped. Split brain makes traffic get **lost**, it does not make it end up
in the wrong place.

## Ping-pong

One annoyance remains. If the two boxes keep claiming in turn, the routes bounce and neither works.

So the code has a brake: right after a change, a new request is ignored, **as long as** the active box is
still alive. If it really is dead, the brake does not apply. It is one line of condition, but without the
second half the brake would block the very rescue.

## What it does not cover

- **Connections in progress.** At the switch they drop and have to be reopened. For an office that is
  acceptable, and it is documented.
- **The Internet line.** Two boxes on the same cable get cut off together.
- **Networks that filter the announcements.** Some switches block the multicast VRRP uses, and each box
  thinks it is alone. You can switch to direct announcements.

## Lab

One site, two boxes and a referee. The anti-ping-pong brake is not simulated. Save it as `arbitro.py`:

```python
class ControlPlane:
    def __init__(self):
        self.attivo, self.epoca = None, 0

    def rivendica(self, box):
        """Una sola transazione: l'ultimo che chiede vince."""
        if box != self.attivo:
            self.attivo, self.epoca = box, self.epoca + 1
        return self.epoca


class Edge:
    def __init__(self):
        self.rotte = {}

    def sincronizza(self, cp):
        self.rotte = {"10.40.0.0/24": cp.attivo}

    def accetta(self, box, rete="10.40.0.0/24"):
        return "passa" if self.rotte.get(rete) == box else "scartato"


def stato(titolo):
    print(f"{titolo:34} epoca {cp.epoca}  A: {edge.accetta('A'):9}"
          f" B: {edge.accetta('B')}")


cp, edge = ControlPlane(), Edge()
cp.rivendica("A")
edge.sincronizza(cp)
stato("tutto normale")

cp.rivendica("B")
stato("A muore, B rivendica")
edge.sincronizza(cp)
stato("l'Edge si aggiorna")

# The cable between the two comes off: both think they are primary
cp.rivendica("A")
cp.rivendica("B")
edge.sincronizza(cp)
stato("due principali insieme")
```

Run it with `python3 arbitro.py`:

```text
tutto normale                      epoca 1  A: passa     B: scartato
A muore, B rivendica               epoca 2  A: passa     B: scartato
l'Edge si aggiorna                 epoca 2  A: scartato  B: passa
due principali insieme             epoca 4  A: scartato  B: passa
```

The four rows are: all normal, A dies and B claims, the Edge updates, two primaries at once. `passa` means the
traffic gets through, `scartato` that it is dropped.

The second line shows the awkward window: B already has control, but the Edge does not know yet and keeps
trusting A. It lasts until the next sync. It is the time you perceive as "the network went away for a moment".

The last line is the one that counts: two boxes convinced they are in charge, **only one** that gets through.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why "the last one to ask wins" and not the first?</summary>
<p>Because whoever asks last has the most recent information. If the first one won, a broken box that no longer
answers would keep control forever, and you would need a timeout anyway. With the last one, the failure
resolves itself, and the brake prevents abuse.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Adding a second device does not double reliability. It adds a new way of failing, disagreement. Reliability
arrives when you establish who has the last word.

The two boxes now get along, but they go out over the same fibre. In the [next chapter]({{< relref "post/opensase-due-linee" >}}) we add a second line, and learn
not to change our minds too quickly.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
