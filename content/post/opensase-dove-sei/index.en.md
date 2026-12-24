---
title: "The laptop that was in two cities"
description: "Two servers swear they have the same device. Who wrote last and who saw it last are not the same."
slug: "opensase-dove-sei"
date: 2026-12-23T20:14:00+01:00
lastmod: 2026-12-23T20:14:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Distributed Systems
    - WireGuard
    - Python
keywords:
    - "backbone"
    - "sistemi distribuiti"
    - "WireGuard handshake"
    - "roaming"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0050"
    description: "The backbone between Edges."
    website: https://yuky2020.github.io/opensase/adr/0050-edge-backbone/
---

## The problem: who do I hand this packet to?

With a single Edge everything is simple: if two devices are connected, they are connected there. With one Edge
in Milan and one in Frankfurt, a colleague in Milan can write to someone who is in Frankfurt. In the first
version that packet was dropped.

You need a **backbone** between the Edges. And you need to know, at every moment, where everyone is.

## The easy part

Every device has an internal address that is unique across the whole installation. So the address is enough to
identify it: there is no need to tag packets with the company name.

The Edges connect to each other with WireGuard, protected by the same post-quantum exchange as the sessions.
The Control Plane distributes a map: this device is on that Edge.

```mermaid
flowchart LR
    A["ico:portatile Anna"] --> M["ico:server Milan Edge"]
    M == "backbone" ==> F["ico:server Frankfurt Edge"]
    F --> B["ico:telefono Bruno"]
    M -. "who is connected" .-> C["ico:documento Control Plane"]
    F -. "who is connected" .-> C
    C -. "map" .-> M
    C -. "map" .-> F
    style C fill:#fde2e4,stroke:#e63946
```

## The hard part: those who move

Bruno's laptop was in Milan. He takes a train, reconnects and ends up in Frankfurt. Nobody tells Milan: a
closed lid does not say goodbye. For a couple of minutes **both** Edges have a session with him, and both
report it.

Who do you believe?

The first idea is: whoever writes last. But the Edges write at regular intervals, both of them. The last one is
simply the one whose turn it is now. The map oscillates, and sometimes points to the wrong place.

## The right question

The point is that a report says "I have a session", not "I heard it". You need a proof that **only the
device** can produce.

WireGuard already offers it. While the tunnel is in use, the two ends redo the handshake roughly every two
minutes, and doing it takes the device's private key. The time of the last handshake is the time of the last
certain contact.

So each Edge reports that too, and the Control Plane picks **the most recent**. Milan can repeat as much as it
likes that Bruno is there: its last handshake is old, and it loses.

The same information is used to clean up. After 150 seconds with no handshake, the session is considered
inactive and the Edge stops reporting it.

## Checking twice

The first Edge applies the rules before sending. The second one **checks them again** on arrival. It looks like
a waste.

It helps if one of the two is compromised, or has rules that are a few seconds old. Also, WireGuard accepts
from each Edge only the addresses the map places there. An Edge cannot pretend to speak for another's device.

## What it does not cover

- **The moment of the move.** Connections between Edges resume in 20 or 30 seconds, and open ones drop.
- **Huge installations.** Every Edge is connected to all the others. Fine for a few dozen, after that another
  design will be needed.
- **Internet traffic.** It never uses the backbone: it leaves from the Edge you are connected to.

## Lab

Bruno's train in six instants. For simplicity Milan always has the most recent turn. Save it as
`trasloco.py`:

```python
TTL = 60  # a report older than a minute does not count


def ultimo_rapporto(rapporti, adesso):
    """Vince chi ha scritto per ultimo."""
    vivi = [r for r in rapporti if adesso - r["ora"] <= TTL]
    return max(vivi, key=lambda r: r["ora"])["edge"] if vivi else None


def ultima_stretta(rapporti, adesso):
    """Vince chi ha sentito il dispositivo per ultimo."""
    vivi = [r for r in rapporti if adesso - r["ora"] <= TTL]
    if not vivi:
        return None
    return max(vivi, key=lambda r: (r["stretta"], r["ora"]))["edge"]


# At second 100 the laptop moves from Milan to Frankfurt.
# Milan still has the old session and keeps reporting it.
print("secondo  ultimo rapporto  ultima stretta di mano")
for t in range(90, 141, 10):
    rapporti = [{"edge": "milano", "ora": t, "stretta": 70}]
    if t >= 100:
        rapporti.append({"edge": "francoforte", "ora": t - 3, "stretta": 100})
    print(f"{t:7}  {ultimo_rapporto(rapporti, t):15}  {ultima_stretta(rapporti, t)}")
```

Run it with `python3 trasloco.py`:

```text
secondo  ultimo rapporto  ultima stretta di mano
     90  milano           milano
    100  milano           francoforte
    110  milano           francoforte
    120  milano           francoforte
    130  milano           francoforte
    140  milano           francoforte
```

The columns are the second, the pick by last report and the pick by last handshake.

With the first rule Bruno stays in Milan forever, or at least as long as Milan keeps writing. With the second
the switch is immediate, at the first report that contains the new handshake.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> What if an Edge's clock is wrong?</summary>
<p>It is the weak point of any comparison between times from different machines. An Edge ten minutes ahead
would always win. The Control Plane discards implausible values, but the real answer is keeping the clocks in
sync, which short-lived certificates already require.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

"Who spoke last" and "who saw it last" look like the same question. They are two, and only the second is about
the real world.

We know where the devices are. The [next chapter]({{< relref "post/opensase-stato-dispositivo" >}}) asks what **state** they are in, and what to do when the answer is "I don't
know".

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
