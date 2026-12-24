---
title: "Two laptops in the same room"
description: "Letting them talk without going through a faraway server means opening two holes at the same moment. And deciding who checks, when the Edge no longer sees anything."
slug: "opensase-collegamento-diretto"
date: 2026-12-23T20:09:00+01:00
lastmod: 2026-12-23T20:09:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Mesh
    - NAT
    - Python
keywords:
    - "hole punching"
    - "NAT traversal"
    - "rete mesh"
    - "WireGuard"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0034"
    description: "The network between devices."
    website: https://yuky2020.github.io/opensase/adr/0034-device-mesh/
---

## The problem: a hundred kilometres to cross a room

Two colleagues at the same desk exchange a file. Both laptops are on the company network, so the file goes up
to the Edge and comes back down. It works, but the detour is absurd.

A **direct** link would be better. There are two obstacles: finding each other and trusting each other.

## Finding each other: the two holes

Almost every device sits behind a router that translates addresses, the NAT. The router lets everything out,
but only lets replies in. If both are behind a NAT, neither can start.

Or rather, neither can start *alone*. When A sends a packet to B, its router notes "I am expecting replies
from B". If at the same moment B sends one to A, the other router opens its hole too. The two packets find
the way open. It is called **hole punching**.

```mermaid
sequenceDiagram
    participant A as Laptop A
    participant C as Control Plane
    participant B as Laptop B
    A->>C: my addresses
    B->>C: my addresses
    C-->>A: B is here, and you may talk to it
    C-->>B: A is here, and you may talk to it
    A->>B: packet (opens A's hole)
    B->>A: packet (opens B's hole)
    Note over A,B: direct link
```

Someone has to introduce the two, and the Control Plane does it: it collects the addresses and hands them
only to those the rules allow to talk to each other.

## When it does not work

Some routers assign a different port for each destination. The advertised port is not the real one, and the
packet hits a wall. There are techniques to guess it. For now OpenSASE **does not use them**.

It can afford to give up because it has a safe alternative. It tries the local network first, then the public
addresses. If nobody answers within five seconds, traffic keeps going through the Edge, and it tries again two
minutes later. At most the user sees a slower file, never an error.

And since applications always use the same internal address, the path changes without them noticing.

## Trusting each other: who checks now?

This is the point that needed the most care. As long as everything went through the Edge, it applied the
rules. On a direct link the Edge **sees nothing**.

The sender cannot do it, because a compromised computer would always say yes. So **the receiver** checks.
Each device has in its own signed document the list of who may reach it and on which ports, and drops the
rest.

The link key comes from the same post-quantum exchange as the sessions with the Edge, described in the
[first chapter]({{< relref "post/opensase-wireguard-post-quantum" >}}). The two introduce themselves with
their certificates, and must belong to the same organisation.

## What it does not cover

- **Inspection.** No antivirus or data checks on the direct link. If you need them, keep everything on the
  Edge: direct links are off by default.
- **A compromised receiver.** It can accept whatever it wants. But that affects only itself, and whoever
  writes to it still applies their own rules.
- **Hard NATs**, like those on many mobile networks. You stay on the Edge.

## Lab

Two miniature routers and three attempts. Save it as `fori.py`:

```python
class Nat:
    """Traduce e lascia entrare solo chi è già stato contattato."""

    def __init__(self, simmetrico=False):
        self.simmetrico, self.porte, self.aperti = simmetrico, {}, set()

    def esce(self, porta, dest):
        chiave = (porta, dest) if self.simmetrico else porta
        # the good NAT keeps the port, the symmetric one makes one up
        nuova = 40000 + len(self.porte) if self.simmetrico else porta
        fuori = self.porte.setdefault(chiave, nuova)
        self.aperti.add((fuori, dest))
        return fuori

    def entra(self, porta, mitt):
        return (porta, mitt) in self.aperti


def prova(nat_a, nat_b, insieme=True):
    """A e B conoscono solo l'indirizzo pubblico e la porta dichiarata."""
    a, b = ("A", 5000), ("B", 5000)
    pa = nat_a.esce(5000, b)
    if insieme:
        pb = nat_b.esce(5000, a)
        # second round: both holes are open
        ok_b = nat_b.entra(5000, ("A", pa))
        ok_a = nat_a.entra(5000, ("B", pb))
        return "diretto" if ok_a and ok_b else "tramite Edge"
    return "diretto" if nat_b.entra(5000, ("A", pa)) else "tramite Edge"


print("solo A invia:             ", prova(Nat(), Nat(), insieme=False))
print("inviano tutti e due:      ", prova(Nat(), Nat()))
print("B dietro NAT simmetrico:  ", prova(Nat(), Nat(simmetrico=True)))
```

Run it with `python3 fori.py`:

```text
solo A invia:              tramite Edge
inviano tutti e due:       diretto
B dietro NAT simmetrico:   tramite Edge
```

When only A sends, traffic goes through the Edge (`tramite Edge`). When both send, the link is direct
(`diretto`). With B behind a symmetric NAT, it goes back through the Edge.

The first and second lines use the same routers. The only difference is that in the second one **both
write**. The hole is not found: it is opened, from the inside, on both sides.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Is this a flaw in routers?</summary>
<p>No. The hole is always opened by whoever is inside, and it only holds for the address they contacted. A
stranger cannot use it. It is the same mechanism that makes direct video calls work. And in any case NAT is
not a firewall: here the protection comes from the keys and the rules.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Removing a middleman gains speed and loses a point of control. The control should not be abandoned: it has to
be moved, and you have to decide where.

Direct links use UDP, which waits for nobody. At other times UDP has to travel inside something that does
wait. In the [next chapter]({{< relref "post/opensase-udp-connector" >}}) we measure what a lost packet costs.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
