---
title: "What it costs to put a phone call inside TCP"
description: "Carrying UDP in the channel you already have is convenient, but one lost packet stops everything behind it. The bill, measured."
slug: "opensase-udp-connector"
date: 2026-12-23T20:10:00+01:00
lastmod: 2026-12-23T20:10:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - UDP
    - HTTP/2
    - Python
keywords:
    - "head-of-line blocking"
    - "UDP over TCP"
    - "HTTP/2"
    - "ZTNA"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0049"
    description: "UDP applications through the Connector."
    website: https://yuky2020.github.io/opensase/adr/0049-connector-udp/
---

## The problem: a phone call is not a file

The [Connector]({{< relref "post/opensase-connector-ztna" >}}) brings an internal app out of the company
without opening ports. In the first version it only carried TCP. That was enough for websites, databases and
remote desktops.

Then the other requests arrive: an internal DNS, a phone exchange, a piece of machinery. They speak **UDP**.

The difference is one of character. TCP is registered mail: everything arrives, in order, at the cost of
waiting. UDP is a postcard: it goes and that's it. A phone call prefers the postcard, because a lost syllable
is forgiven, half a second of silence isn't.

## The pipe that's already there

Between Connector and Edge there's a single link, opened by the Connector towards the outside. It's HTTP/2,
so TCP.

To carry UDP you could create a second channel, with other ports, other keys and other ways to break. Or slip
the postcards into the pipe that's already there. The first version does the latter: every UDP conversation
becomes an HTTP/2 stream, and every packet is preceded by two bytes with its length, as seen in
[chapter 03]({{< relref "post/opensase-wireguard-tls-443" >}}).

```mermaid
flowchart LR
    D["ico:telefono Device"] -- "UDP" --> E["ico:server Edge"]
    E == "HTTP/2 over TCP<br/>length + packet" ==> C["ico:container Connector"]
    C -- "UDP" --> A["ico:server Phone exchange"]
    style E fill:#fde2e4,stroke:#e63946
```

## The bill: the queue at the till

Putting UDP inside TCP has a precise price. If a packet is lost, TCP resends it, and meanwhile **holds back
all those that arrived after**. It's like the queue at the till: the first one looks for their wallet and
everyone waits.

The independent postcards have become a train. On a clean line you don't notice. On a line that loses
something, every loss becomes a pause.

The design document writes this among the consequences and accepts it *for the first version*. The Connector
usually sits in an office or a data centre, on a wired line, where losses are rare. The better road, HTTP/3
datagrams, is noted as a future step.

## A conversation without an end

UDP has no "hello" and no "goodbye". When does a conversation end?

There's no way to know, so you decide: after 60 seconds of silence it's closed. For DNS, question and answer,
30 are enough.

A cap is also needed. A program can send to thousands of different ports in a second, and each would look like
a new conversation. Each device can keep at most 256 open per Edge.

The rules, on the other hand, don't change. Every conversation is evaluated like a TCP connection, and the
Connector checks on its own that the port really is published.

## What it doesn't cover

- **Bad lines.** With many losses the voice suffers. The lab shows how much.
- **Huge packets.** Beyond 8192 bytes they don't pass. Telephony and DNS stay well below.
- **Those who identify by IP address.** The internal server sees everything arriving from the Connector.

## Lab

Two thousand packets, one every 20 milliseconds, the typical rhythm of a phone call. The model is simplified:
a retransmission always costs 60 milliseconds. Save it as `attesa.py`:

```python
import random

random.seed(3)
N, RITARDO, RITRASMISSIONE = 2000, 20, 60  # times in milliseconds


def arrivi(perdita):
    """Un pacchetto ogni 20 ms. Chi si perde viene rispedito dopo un po'."""
    for i in range(N):
        persi = 0
        while random.random() < perdita:
            persi += 1
        yield i * 20, persi


def udp(perdita):
    return [RITARDO for _, persi in arrivi(perdita) if persi == 0]


def tcp(perdita):
    """Consegna in ordine: chi arriva dopo un buco aspetta."""
    ritardi, pronto = [], 0
    for inviato, persi in arrivi(perdita):
        pronto = max(pronto, inviato + RITARDO + persi * RITRASMISSIONE)
        ritardi.append(pronto - inviato)
    return ritardi


print("perdita  trasporto  consegnati  in ritardo  attesa massima")
for perdita in (0, 0.01, 0.05):
    for nome, f in (("UDP", udp), ("TCP", tcp)):
        r = f(perdita)
        tardi = sum(x > RITARDO for x in r)
        print(f"{perdita:6.0%}   {nome:9} {len(r):11} {tardi:11} {max(r):12} ms")
```

Run it with `python3 attesa.py`:

```text
perdita  trasporto  consegnati  in ritardo  attesa massima
    0%   UDP              2000           0           20 ms
    0%   TCP              2000           0           20 ms
    1%   UDP              1983           0           20 ms
    1%   TCP              2000          63           80 ms
    5%   UDP              1896           0           20 ms
    5%   TCP              2000         300          140 ms
```

With 5% losses, UDP lost about a hundred packets and delayed none. TCP delivered all of them, but **three
hundred arrived late**: three times as many as were lost. Every loss also slowed down its neighbours.

For a file that's a bargain. For a voice, three hundred late pieces are worse than a hundred missing ones.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So why was WireGuard inside TLS, in chapter 03, acceptable?</summary>
<p>For the same reason: it was a fallback. It's used when UDP is blocked, and between a slow network and no
network the choice is easy. Here it's the normal road, and that's why the document calls it "acceptable for the
first version" and already points to the one that will replace it.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Reusing the channel already there made it possible to publish an internal DNS without adding anything to the
network. The compromise is written down, measurable and already has a successor. It's the kind of debt you can
sign.

From the Connector we move to whole sites. The [next chapter]({{< relref "post/opensase-sedi-stessa-rete" >}}) starts from a coincidence that happens all the time: two offices
with the very same network.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
