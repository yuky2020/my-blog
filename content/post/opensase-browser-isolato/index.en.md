---
title: "A browser running somewhere else: pixel isolation"
description: "A suspicious site opens on a throwaway server and the user only gets a video. How browser isolation works in OpenSASE, what it costs, and why it was postponed at first."
slug: "opensase-browser-isolato"
date: 2026-12-23T13:15:00+01:00
lastmod: 2026-12-23T13:15:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Zero Trust
    - Container
    - WebRTC
keywords:
    - browser isolation
    - remote browser isolation
    - isolamento a pixel
    - Chromium sandbox
    - WebRTC VP8
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0057"
    description: "The four options and the proposal to postpone."
    website: https://yuky2020.github.io/opensase/adr/0057-remote-browser-isolation/
  - title: "OpenSASE ADR-0059"
    description: "The final decision, with the session details."
    website: https://yuky2020.github.io/opensase/adr/0059-pixel-streaming-browser-isolation/
---

## The problem: neither yes nor no

An employee gets a link to a domain registered yesterday. It could be a new supplier, or a trap.
A web filter has two answers: block it, and someone will call the help desk, or let it through and hope.

The risk is not just downloading something. A web page is a program that your browser runs as soon as you
open it. If it exploits a browser flaw, visiting is enough.

Isolation offers a third answer: **open it, but not here**.

## Four ways, three rejected

Before writing any code, the project compared four approaches.

| Option | What reaches the device | Why yes or no |
|---|---|---|
| Rebuild the page without scripts | cleaned HTML and CSS | modern sites break, and the browser still parses hostile data |
| Remote browser on the Edge | a video | a sandbox escape would land where everyone's traffic goes through |
| Read-only | the real page, without form submission | cheap, but the code still runs on the device |
| **Remote browser on a separate node** | **a video** | the safest, and the most expensive |

The first proposal was to **not do it**. A remote browser takes hundreds of megabytes per session, has to be
rebuilt every two weeks to keep up with Chromium updates, and is a component that runs hostile code for a
living. Better to start with read-only.

The next day the decision changed, because read-only does not answer the original question: the page's code
still runs on the device. The objections did not go away, though. They became requirements.

## How it works

```mermaid
flowchart LR
    U["User's<br/>browser"] -- "keyboard and mouse" --> E["Edge"]
    E -- "video" --> U
    E <--> N["Isolation node"]
    subgraph N2["Throwaway container"]
      C["Chromium"]
    end
    N --> N2
    C -- "web traffic" --> E
    E --> I(("Dubious site"))
    style C fill:#fde2e4,stroke:#e63946
```

1. The user opens the link. A rule says `isolate`.
2. The Edge does not answer with the site, but with a page of its own: a video box and little else.
3. On a separate node, a container starts with a real Chromium inside, which opens the site.
4. The picture is compressed into video and sent over. Keystrokes and mouse movements go back.

If the site breaks into the browser, it has broken into the one in the container. There it finds no
documents, passwords or company network. It finds a machine that will be destroyed after five minutes of
inactivity, or after an hour at most.

## The container has no network

The most important detail is an absence. A browser without a network sounds useless, but here that is exactly
the point: the container **has no network interfaces**. To browse, every connection has to go back to the
Edge, which treats it as the user's traffic and applies the same rules.

So an isolated site cannot use the remote browser to explore the node's network, or to reach private
addresses or internal applications. And a *blocked* site stays blocked from inside too: isolation is not a
way around the filter.

The node follows the same logic as the [Connector]({{< relref "post/opensase-connector-ztna" >}}): it calls
the Edge, and accepts no connections from outside.

## The ticket

The Edge page has to prove it is entitled to a session. It gets a signed ticket, which is valid:

- for **one device** only;
- for **one address** only;
- for **60 seconds**;
- **once** only.

Each limit closes a different abuse. Without the first, you could just copy the ticket to someone else.
Without the last, you could open a hundred sessions with the same one, and each costs a gigabyte of memory.

## What it does not cover

- **Phishing, at least partly.** The video shows the fake page just like the real one. If the user types the
  password, the password goes. Read-only mode and
  [phishing-resistant authentication]({{< relref "post/mfa-resistente-al-phishing" >}}) help with that.
- **Convenience.** No downloads, uploads, audio or copying to the device, in this version. To a screen
  reader a video is a silent rectangle: that is a serious accessibility limit.
- **Cost.** Every session has a processor and a gigabyte. It is a tool for a few dubious sites, not for all
  your browsing.
- **A full escape.** It takes a flaw in the browser and one in the container isolation. It is much harder,
  not impossible. gVisor adds a layer, if whoever installs it turns it on.
- **If you do not inspect TLS.** Without it, the Edge cannot replace the page.

## Lab

The part that lends itself to a lab is the ticket. Here the signature is an HMAC, because issuer and
verifier are the same program; OpenSASE uses Ed25519. Save it as `biglietto.py`:

```python
import hashlib
import hmac
import json
import secrets
import time

CHIAVE = secrets.token_bytes(32)
usati = set()


def emetti(dispositivo, url, durata=60):
    dati = json.dumps({"id": secrets.token_hex(8), "disp": dispositivo,
                       "url": url, "scade": time.time() + durata}).encode()
    return dati, hmac.new(CHIAVE, dati, hashlib.sha256).digest()


def usa(biglietto, dispositivo):
    dati, firma = biglietto
    if not hmac.compare_digest(firma, hmac.new(CHIAVE, dati, hashlib.sha256).digest()):
        return "rifiutato: firma sbagliata"
    b = json.loads(dati)
    if b["disp"] != dispositivo:
        return "rifiutato: è di un altro dispositivo"
    if time.time() > b["scade"]:
        return "rifiutato: scaduto"
    if b["id"] in usati:
        return "rifiutato: già usato"
    usati.add(b["id"])
    return "apro " + b["url"]


b = emetti("portatile-anna", "https://sito-dubbio.example")
print("ladro:       ", usa(b, "pc-ladro"))
print("Anna:        ", usa(b, "portatile-anna"))
print("Anna, ancora:", usa(b, "portatile-anna"))
falso = (b[0].replace(b"dubbio", b"cattivo"), b[1])
print("modificato:  ", usa(falso, "portatile-anna"))
print("in ritardo:  ", usa(emetti("portatile-anna", "https://x.example", -1), "portatile-anna"))
```

Run it with `python3 biglietto.py`:

```text
ladro:        rifiutato: è di un altro dispositivo
Anna:         apro https://sito-dubbio.example
Anna, ancora: rifiutato: già usato
modificato:   rifiutato: firma sbagliata
in ritardo:   rifiutato: scaduto
```

The output is in Italian: the thief (`ladro`) is refused because the ticket belongs to another device, Anna
gets in, and then she is refused on reuse, on a tampered ticket and on an expired one.

Notice the order of the checks. The signature comes **before** reading the content: until then they are a
stranger's bytes. And the ticket is marked as used only at the end, otherwise the thief's attempt would burn
Anna's.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why a video, and not a series of images?</summary>
<p>Images were the simplest route: the remote browser already knows how to produce them. But every image is
complete, even if only one line changed. A video codec sends only the differences and adapts the quality to
the network. On a still page the traffic drops to almost zero, while during scrolling the motion stays
smooth.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Isolation does not make the page safe. It moves the damage to a place where it costs little. The work is in
making sure that place is really empty: no network, no data, short life.

What is left is knowing who decided which sites to isolate, and whether someone quietly changed that rule. In the [next chapter]({{< relref "post/opensase-audit-concatenato" >}}), a log that notices if you edit it. The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
