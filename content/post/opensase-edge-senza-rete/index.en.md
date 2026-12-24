---
title: "The file that vouched for itself"
description: "An Edge restarting with no network has to trust a copy on disk. That copy contained the signed rules and, right next to them, the key to verify them."
slug: "opensase-edge-senza-rete"
date: 2026-12-23T20:18:00+01:00
lastmod: 2026-12-23T20:18:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Digital Signatures
    - Resilience
    - Python
keywords:
    - "root of trust"
    - "Ed25519"
    - "offline"
    - "cache firmata"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0014"
    description: "The private Edge and running without a network."
    website: https://yuky2020.github.io/opensase/adr/0014-private-edge/
---

## The problem: the site with no phone line

An Edge can also sit inside the company, serving a single organisation. It gets users and rules from the
Control Plane. One day the line goes down, and while it is down someone reboots the machine.

In the first version that Edge just sat waiting. The office was at a standstill, even for things that were in
the next room.

## Remembering the last good version

The solution is a copy on disk. At every update the Edge saves devices, rules and certificates. If the Control
Plane does not answer on restart, it starts again from there.

The save is done so that an interruption halfway does not leave a broken file: you write a new file, make sure
it is on disk and only then replace the old one.

So far this is ordinary caution. But that file decides **who can get in**. Whoever writes it is in charge.

## The file that vouched for itself

The rules in the file were already signed by the Control Plane, and the Edge verified the signature on load.
It seemed fine.

To verify a signature, though, you need a public key. Where did it get it? **From the same file.**

```mermaid
flowchart LR
    subgraph F["File on disk"]
        K["ico:chiave Key to verify with"]
        R["ico:documento Signed rules"]
    end
    K -- "verifies" --> R
    A["ico:attaccante Whoever writes the file"] -- "replaces both" --> F
    style A fill:#fde2e4,stroke:#e63946
```

The security test of 20 November proved it. The test put its own key in the file, emptied the rules and signed
them again, then restarted the Edge with no network. The Edge applied all of it, without a warning.

It is like an ID card with a note underneath: "genuine, take my word for it".

## "Whoever can write there already has everything"

The first assessment was to accept the risk. The reasoning: whoever can write into that folder can also read
the Edge's key, so they have already won.

The report objected with a fact. In the test installation the data folder was writable, while the key folder
was **read-only** and separate. A small defect, the kind that lets you write a file in the wrong place, would
have been enough to change all the rules. "Writing" and "reading" are two different powers.

The fix: the Edge seals the whole file with its **own** key, which is not in the file. On restart it checks
that seal first, then everything else.

The same test turned up a second defect. The "keep only your organisation's devices" filter was applied to
data arriving from the network, but not to data read from disk. The same information, through two doors, with
different checks. Now it goes through the same filter.

## What it can do without a network

- Already enrolled devices connect, with their rules.
- "Ask the Control Plane" answers become **no**.
- Logs pile up and are sent when the line comes back.

## What it does not cover

- **Revocations.** A device revoked during the outage keeps getting in until the Edge updates again.
- **Long outages.** Device certificates last 24 hours and the Control Plane renews them. Beyond that, sessions
  end.
- **Whoever has the Edge's key.** They can still write a file with the right seal. It is an accepted risk, and
  it is written down.

## Lab

Let's redo the attack, before and after. You need the `cryptography` library. Save it as `sigillo.py`:

```python
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def firma(chiave, dati):
    return chiave.sign(json.dumps(dati, sort_keys=True).encode()).hex()


def valida(pubblica, dati, f):
    try:
        pubblica.verify(bytes.fromhex(f), json.dumps(dati, sort_keys=True).encode())
        return True
    except InvalidSignature:
        return False


def crea(chiave_cp, regole):
    """Le regole firmate e, accanto, la chiave per verificarle."""
    return {"chiave": chiave_cp.public_key().public_bytes_raw().hex(),
            "regole": regole, "firma": firma(chiave_cp, regole)}


def carica_prima(cache):
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cache["chiave"]))
    return valida(pub, cache["regole"], cache["firma"])


def carica_dopo(cache, firma_edge, chiave_edge):
    return valida(chiave_edge.public_key(), cache, firma_edge) and carica_prima(cache)


control_plane, edge, ladro = (Ed25519PrivateKey.generate() for _ in range(3))

vera = crea(control_plane, ["blocca tutto tranne la posta"])
sigillo = firma(edge, vera)
falsa = crea(ladro, ["consenti tutto"])

print("prima, cache vera: ", carica_prima(vera))
print("prima, cache falsa:", carica_prima(falsa))
print("dopo,  cache vera: ", carica_dopo(vera, sigillo, edge))
print("dopo,  cache falsa:", carica_dopo(falsa, firma(ladro, falsa), edge))
print("dopo,  vecchio sigillo su cache falsa:", carica_dopo(falsa, sigillo, edge))
```

Run it with `python3 sigillo.py`:

```text
prima, cache vera:  True
prima, cache falsa: True
dopo,  cache vera:  True
dopo,  cache falsa: False
dopo,  vecchio sigillo su cache falsa: False
```

`prima` and `dopo` mean before and after the fix, `vera` and `falsa` the genuine and the forged cache.

The second line is the bug: `True`. The signature on the forged rules is **mathematically perfect**. It is
just the signature of the wrong person, and the program had no way of knowing.

The following lines use a key the attacker does not have. The last attempt, reusing the old seal on a new
file, fails for the same reason.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Would it not have been enough to write the Control Plane key in the configuration?</summary>
<p>That is the other solution, and it was the one proposed in the report. The problem is that the key rotates,
and it would have to be updated by hand on every Edge. The seal with the Edge's key protects the whole file in
one go, including the device list and the certificates, and adds nothing to distribute.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Every verification starts from something you already trust. If that something arrives together with the data
to be verified, it is not a verification: it is a formality.

That leaves the most delicate update: the program's own. In the [next chapter]({{< relref "post/opensase-aggiornamento" >}}) a service with full permissions downloads a
file from the Internet and installs it.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
