---
title: "The design that lasted a day: intrusion detection"
description: "A copy to detect, a queue to block: an elegant design, disproved by the first live test. How a compile option changed the plan."
slug: "opensase-ips-coda"
date: 2026-12-23T20:05:00+01:00
lastmod: 2026-12-23T20:05:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - IPS
    - Suricata
    - Linux
keywords:
    - "intrusion prevention"
    - "Suricata"
    - "NFQUEUE"
    - "NFLOG"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0046"
    description: "Intrusion prevention on the Edge."
    website: https://yuky2020.github.io/opensase/adr/0046-edge-ips/
---

## The problem: attacks that are not websites

So far the Edge has looked at names, pages and files. But many attacks do not go through the web: a command
slipped into an old service, an infected computer phoning home at regular intervals.

That is why **intrusion prevention** systems exist. They read packets and compare them with thousands of
descriptions of known attacks. OpenSASE does not write one: it uses Suricata, an open and mature engine, in a
container next to the Edge.

## Two ways of looking

Each company can choose:

- **detect**: report, but let everything through;
- **prevent**: report and drop.

The second is what you would always want. In practice, a description that is too generic can mistake the
office management software for an attack. So you start by detecting, look at what comes up and only then
block.

## The plan on paper

The two modes have different needs. To block, the packet has to **wait** for the verdict: the kernel puts it
in a queue (NFQUEUE) and the engine answers "accept" or "drop". To report, a **copy** is enough: the kernel
sends one to the engine (NFLOG) and the real packet is already far away.

A copy to detect, a queue to block. Elegant, and written in black and white in the design decision, approved
on 7 December.

## The day after

On 8 December came the first live test, with the public Suricata image. The "detect" mode saw nothing. The
explanation was in the options it had been compiled with:

```text
NFLOG support: no
```

That build of the program simply **did not know how to read copies**. The attempt to work around the problem
with the capture library failed on another unsupported format.

There were two roads. Build and maintain our own Suricata image, with security updates on the project's
shoulders. Or change the design.

```mermaid
flowchart LR
    P["ico:pacchetto Packets"] --> K{"Tenant mode"}
    K -- "prevent" --> Q0["ico:lente Queue 0<br/>real verdict"]
    K -- "detect" --> Q1["ico:lente Queue 1<br/>always answers 'accept'"]
    Q0 --> I(("Internet"))
    Q1 --> I
    style Q1 fill:#fde2e4,stroke:#e63946
```

The second one won: "detect" also uses a queue, a separate one, with an engine that always answers "accept".
The price is a small delay, because now that traffic waits too. The gain is a standard image, updated by
others.

## If the engine stops

With a queue there is one more question. If nobody answers, the packets sit there, and the network stalls.

The kernel offers an option: if the queue has no reader, let packets through. OpenSASE uses it by default, and
shows the failure in the portal. Those who would rather stop everything can choose the opposite with
`-ips-fail-closed`.

In "detect" mode, on the other hand, the option is always on: a control that must not block cannot do it even
when broken.

## What it does not cover

- **Traffic already opened.** Web inspection and internal apps follow another path and do not go through
  Suricata.
- **Encrypted content.** Of a TLS connection the engine sees the start and the timing, not the text.
- **Per-company rules.** There is one attack list for the whole Edge. Turning off a single one for one tenant
  is not possible yet.
- **Cost.** Looking at every packet uses processor. The project's speed targets hold with this feature off.

## Lab

Let's simulate the queue with a thousand packets, ten of them hostile. Save it as `coda.py`:

```python
import random

random.seed(7)
ATTACCO = b"cmd=;/bin/sh"


def coda(pacchetti, motore, se_fermo):
    """Ogni pacchetto aspetta il verdetto. Se il motore è giù, decide se_fermo."""
    passati, attacchi, allarmi = 0, 0, 0
    for p in pacchetti:
        verdetto, allarme = motore(p) if motore else (se_fermo, False)
        allarmi += allarme
        if verdetto == "passa":
            passati += 1
            attacchi += p == ATTACCO
    return passati, attacchi, allarmi


def rileva(p):
    return "passa", p == ATTACCO  # report and let it go


def previeni(p):
    return ("scarta" if p == ATTACCO else "passa"), p == ATTACCO


traffico = [b"dati normali"] * 990 + [ATTACCO] * 10
random.shuffle(traffico)

print("caso                         passati  attacchi  allarmi")
for nome, motore, se_fermo in [
    ("rileva", rileva, "passa"),
    ("previeni", previeni, "passa"),
    ("motore giù, coda aperta", None, "passa"),
    ("motore giù, coda chiusa", None, "scarta"),
]:
    p, a, al = coda(traffico, motore, se_fermo)
    print(f"{nome:28} {p:7} {a:9} {al:8}")
```

Run it with `python3 coda.py`:

```text
caso                         passati  attacchi  allarmi
rileva                          1000        10       10
previeni                         990         0       10
motore giù, coda aperta         1000        10        0
motore giù, coda chiusa            0         0        0
```

The columns are packets let through, attacks let through and alarms. The rows are detect, prevent, engine down
with the queue open, and engine down with the queue closed.

Compare the first row with the third. From outside they are identical: everything gets through. The difference
is the last column: ten alarms against **none**. A stopped engine and a quiet network look very much alike,
and that is why the engine's state has to be shown separately.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Could you not have checked beforehand whether the image supported NFLOG?</summary>
<p>Yes, with one command: <code>suricata --build-info</code>. It is the cheapest lesson in this story. When a
design relies on an optional feature of someone else's program, that feature has to be checked on the package
you will actually use, before writing the document.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

A design document is a hypothesis. In this case it lasted a day. The document, however, was not rewritten as
if nothing had happened: at the bottom there is an amendment with the date, the test and the reason.

An attack is recognised by what it looks like. Sometimes, though, you want to decide based on **where** traffic
is going. The [next chapter]({{< relref "post/opensase-paese-indirizzo" >}}) tries to answer a question that sounds trivial: what country is an address in?

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
