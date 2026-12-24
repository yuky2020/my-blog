---
title: "A log that notices if you change it"
description: "Whoever gets into a database can erase their own tracks. How OpenSASE chains the action log with SHA-256, and why the chain alone isn't enough."
slug: "opensase-audit-concatenato"
date: 2026-12-23T13:17:00+01:00
lastmod: 2026-12-23T13:17:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - OpenSASE
    - Audit
    - Hashing
    - Logging
keywords:
    - audit log
    - hash chain
    - tamper evident
    - registro a prova di manomissione
    - SHA-256
image: "cover-en.jpg"
toc: true
links:
  - title: "ADR-0028 di OpenSASE"
    description: "The chain, the anchor and the verification."
    website: https://yuky2020.github.io/opensase/adr/0028-audit-hash-chain/
  - title: "RFC 9162, Certificate Transparency"
    description: "The same need on a worldwide scale, with a tree instead of a chain."
    website: https://www.rfc-editor.org/rfc/rfc9162
---

## The problem: the log lives with what it describes

Every change made by an OpenSASE administrator ends up in a log: who, when, what and with
what outcome. If a device disappears, you know who removed it.

But the log lives in the same database as the data. Whoever manages to write to it can remove a device and,
right after, the row that says so. The log is needed precisely the day someone has got in, that is the
day it is least reliable.

Preventing modification is hard: whoever controls the machine controls everything. The realistic goal is a
different one. **Not to prevent, but to make it evident.**

## The chain

Every row contains the [digest]({{< relref "post/hashing-e-integrita" >}}) of the previous one, and computes
its own including it:

$$h_n = \text{SHA-256}(h_{n-1} \,\|\, \text{riga}_n)$$

```mermaid
flowchart LR
    Z["32 zero bytes"] --> A["row 1<br/>h1"]
    A --> B["row 2<br/>h2 uses h1"]
    B --> C["row 3<br/>h3 uses h2"]
    C --> T(("head"))
```

If you change row 2, its digest no longer matches. If you fix that too, row 3 doesn't match. To
hide a change you have to rewrite everything from there on.

It's the same idea as blockchains, without all the rest: no network, no consensus, a single author.

## The detail people always get wrong

What exactly goes into the hash? The temptation is to glue the fields one after another. But then
`("anna", "PUT")` and `("ann", "aPUT")` become the same string, with the same digest. Two different
rows are indistinguishable.

The solution is to write the **length** before each field. It's tedious and indispensable, and it applies every time
you compute a hash or a signature over several values together.

## Forgetting without breaking

A log can't grow forever, and keeping data longer than necessary is a problem of its own.
After 365 days old rows have to be deleted. But deletion is exactly what the chain has to detect.

The compromise: you delete **only from the start**, and the digest of the last removed row is kept
as an *anchor*. The first remaining row has to hook onto it. A deletion in the middle still breaks
everything.

## The chain isn't enough

Now put yourself in the shoes of whoever has the database in their hands. Remove your row and then **recompute every
digest** from that point on. The code is public, SHA-256 has no secrets. The result is a perfect chain,
telling a different story.

A chain proves it is consistent with itself. It doesn't prove it is the same one as yesterday.

You need a witness outside the database. OpenSASE provides two:

- **The program's log.** Every ten minutes it writes the head of the chain. If the logs are shipped elsewhere,
  the copy is out of reach of whoever got in.
- **A note.** You can write the head down wherever you like, even on a sheet of paper, and months later ask: *did row
  4021 have this digest?* The answer is yes, no, or "it was deleted on expiry".

32 bytes copied elsewhere are enough to protect all the history before them.

## What it doesn't cover

- **The last few minutes.** Between one published head and the next there is a window in which a change can
  go unnoticed.
- **Those who take nothing out.** If nobody collects the logs or notes the head, only internal
  consistency remains.
- **The truth of the rows.** The chain guarantees the row hasn't changed, not that it was right to
  begin with. Whoever controls the program can write false ones.
- **Recovery.** Knowing a row is missing doesn't bring it back. For that you need backups.

## Lab

Save it as `catena.py`:

```python
import hashlib
import struct


def impronta(prima, voce):
    h = hashlib.sha256(prima)
    for campo in voce:
        dati = campo.encode()
        h.update(struct.pack("!I", len(dati)) + dati)     # length first
    return h.digest()


def concatena(voci):
    prima, registro = bytes(32), []
    for v in voci:
        prima = impronta(prima, v)
        registro.append((v, prima))
    return registro


def verifica(registro):
    prima = bytes(32)
    for n, (voce, scritta) in enumerate(registro, 1):
        prima = impronta(prima, voce)
        if prima != scritta:
            return f"rotto alla voce {n}"
    return "integro, testa " + prima.hex()[:12]


voci = [("anna", "PUT", "/policy"), ("mallory", "DELETE", "/devices/7"), ("anna", "GET", "/audit")]
reg = concatena(voci)
print("originale:          ", verifica(reg))
appuntata = reg[-1][1]                                    # copy kept elsewhere

modificato = [reg[0], (("anna", "DELETE", "/devices/7"), reg[1][1]), reg[2]]
print("autore cambiato:    ", verifica(modificato))
print("voce tolta:         ", verifica([reg[0], reg[2]]))

rifatto = concatena([voci[0], voci[2]])                   # recompute everything
print("catena ricalcolata: ", verifica(rifatto))
print("contro la copia:    ", "uguale" if rifatto[-1][1] == appuntata else "DIVERSA, storia riscritta")

# Without the lengths, two different entries give the same digest
a, b = ("anna", "PUT"), ("ann", "aPUT")
ingenua = lambda v: hashlib.sha256("".join(v).encode()).hexdigest()[:12]
print("senza lunghezze:    ", ingenua(a) == ingenua(b), " con:", impronta(b"", a) == impronta(b"", b))
```

Run it with `python3 catena.py`:

```text
originale:           integro, testa 5b07eac704b9
autore cambiato:     rotto alla voce 2
voce tolta:          rotto alla voce 2
catena ricalcolata:  integro, testa af1d35cddad2
contro la copia:     DIVERSA, storia riscritta
senza lunghezze:     True  con: False
```

The line to look at is the fourth: **integro** (intact). Mallory removed her own deletion, recomputed
everything, and verification approves. Only the comparison with the copy kept elsewhere catches it.

The last line shows the problem of glued fields: without lengths two different entries have the same
digest, with lengths they don't.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why not use an HMAC, so that whoever lacks the key can't recompute?</summary>
<p>It would help against someone who only has the database, for example a writable backup. But the program that
writes the rows must have the key, and whoever gets into the machine finds it next to the database. In exchange,
anyone wanting to verify the chain would need the same secret, and whoever can verify could also
forge. An external witness is still needed in any case.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Cryptography here does one thing only: it shrinks a year of history to 32 bytes. The rest is organisation: getting
those 32 bytes somewhere the attacker can't reach.

So far we've talked about attacks. The [next chapter]({{< relref "post/opensase-solo-da-root" >}}) tells of a more everyday enemy: version 1.0.0
that passed every check and only worked as root. The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
