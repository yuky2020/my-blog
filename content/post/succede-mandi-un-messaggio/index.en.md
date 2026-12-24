---
title: "The key to yesterday's message no longer exists"
description: "'End-to-end encrypted' is only half the story. The other half is a key that changes at every message and erases its own tracks."
slug: "succede-mandi-un-messaggio"
date: 2026-12-24T11:27:00+01:00
lastmod: 2026-12-24T11:27:00+01:00
categories:
    - Cryptography
tags:
    - "Cryptography"
    - "Messaging"
    - "Python"
keywords:
    - "end-to-end encryption"
    - "double ratchet"
    - "Signal"
    - "forward secrecy"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "The Double Ratchet Algorithm"
    description: "The specification published by Signal."
    website: https://signal.org/docs/specifications/doubleratchet/
---

## The problem: what if the phone gets stolen tomorrow?

Messages go through a server. With *end-to-end* encryption the server only sees meaningless bytes, because the two phones hold the key.

Good. But someone could **record everything today** and steal the key a year from now. With a single key, every past conversation would open at once.

## A key that only moves forward

The solution is called a *ratchet*, like the one in a socket wrench: it turns one way and locks the other.

The one way is a hash function. From today's state you compute tomorrow's, but **from tomorrow's you can't get back to today**. At every message you derive a key, take one step forward and throw away the old state.

```mermaid
flowchart LR
    S1["ico:ingranaggi State 1"] --> S2["ico:ingranaggi State 2"] --> S3["ico:ingranaggi State 3"]
    S1 --> K1["ico:chiave Key 1"]
    S2 --> K2["ico:chiave Key 2"]
    S3 --> K3["ico:chiave Key 3"]
```

There are no arrows going back, and that's all there is to it.

## Lab

Anna and Bruno write to each other. After the third message someone copies Bruno's phone, and also has everything that went through the server. The cipher is a toy: it's there to show the chain, not to protect anything. Press **Run** below: it runs in your browser. Or save it as `cricchetto.py`:

```python
import hashlib

def H(etichetta, chiave):
    return hashlib.sha256(etichetta + chiave).digest()

class Catena:
    """Una chiave nuova per ogni messaggio. Quella vecchia si butta."""
    def __init__(self, segreto):
        self.stato = segreto

    def prossima(self):
        chiave = H(b"messaggio", self.stato)
        self.stato = H(b"avanti", self.stato)      # no way back from here
        return chiave

def maschera(chiave, dati):
    """Cifrario giocattolo per testi corti: cifrare e decifrare sono uguali."""
    return bytes(a ^ b for a, b in zip(dati, H(b"flusso", chiave)))

segreto = hashlib.sha256(b"concordato alla prima chat").digest()
anna, bruno = Catena(segreto), Catena(segreto)
testi = ["Ci vediamo alle 8", "Porta le chiavi", "Il codice e' 4471",
         "Arrivo!", "Sono sotto"]

sul_server, rubato = [], None
for n, testo in enumerate(testi):
    if n == 3:
        rubato = Catena(bruno.stato)               # here someone copies the phone
    cifrato = maschera(anna.prossima(), testo.encode())
    sul_server.append(cifrato)
    letto = maschera(bruno.prossima(), cifrato).decode()
    print(f"server: {cifrato.hex()[:20]:20}  Bruno: {letto}")

print("\nchi ha copiato il telefono dopo il terzo messaggio:")
chiavi = [rubato.prossima() for _ in range(50)]
for n, cifrato in enumerate(sul_server, 1):
    aperto = [t for k in chiavi if (t := maschera(k, cifrato)).isascii()
              and t.decode().isprintable()]
    print(f"  messaggio {n}:", aperto[0].decode() if aperto else "non si apre")
```

The result, the same as `python3 cricchetto.py`:

```text
server: 59e939210d80427144b3  Bruno: Ci vediamo alle 8
server: 86ba4e5082b690ec1626  Bruno: Porta le chiavi
server: a13e0ba2f8b9ccc49be3  Bruno: Il codice e' 4471
server: d5db2bee5af0bd        Bruno: Arrivo!
server: d4021a6f79020b918583  Bruno: Sono sotto

chi ha copiato il telefono dopo il terzo messaggio:
  messaggio 1: non si apre
  messaggio 2: non si apre
  messaggio 3: non si apre
  messaggio 4: Arrivo!
  messaggio 5: Sono sotto
```

The chat is in Italian. The third message says "The code is 4471", and `non si apre` means it doesn't open. Code 4471 is safe. Not because it is well hidden, but because **the key that opened it no longer exists**, anywhere.

The messages after the theft, on the other hand, can be read. That's why there are *two* ratchets: the second mixes in new secret material at every exchange of replies, and after a while whoever copied the phone is locked out. Here we only built the first.

## What it doesn't protect

- **What is on the screen.** If old messages are still in the chat, whoever holds the unlocked phone reads them. That's what disappearing messages are for.
- **Backups.** If the backup sits in the cloud without encryption of its own, it's another door.
- **Who talks to whom.** The server still sees traffic: when, how often, and often between whom.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> How do I know the key really belongs to the other person?</summary>
<p>The app shows a security code, the same on both phones. Compare it in person or by voice, with the few people for whom it matters. It's the only check that doesn't go through the server.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The safest way to keep a key is not to have it any more.

The message was right. What you typed probably wasn't: in the [next chapter]({{< relref "post/succede-il-correttore-indovina" >}}) it's the autocorrector's turn.

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
