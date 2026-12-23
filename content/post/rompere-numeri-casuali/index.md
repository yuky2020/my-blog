---
title: "Prevedere il prossimo codice: 624 numeri e il caso è finito"
description: "Il modulo random di Python sembra casuale, ma dopo 624 uscite si può copiare il suo stato e conoscere tutte le successive. Il laboratorio ne indovina mille su mille."
slug: "rompere-numeri-casuali"
date: 2026-12-23T18:10:00+01:00
lastmod: 2026-12-23T18:10:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - Mersenne Twister
    - numeri casuali
    - secrets Python
    - CSPRNG
image: "cover.png"
toc: true
links:
  - title: "Python: random"
    description: "Con l'avviso a non usarlo per la sicurezza."
    website: https://docs.python.org/3/library/random.html
  - title: "Python: secrets"
    description: "Il modulo giusto per token e password."
    website: https://docs.python.org/3/library/secrets.html
---

## Il problema: un codice che sembra casuale

Un sito deve generare codici per il recupero password. Qualcuno scrive `random.getrandbits(32)` e guarda il
risultato: `7ae92876`, `4e0fe584`, `8f0cdb8a`. Nessuno schema visibile, nessuna ripetizione. Sembra fatta.

Un attaccante chiede 624 codici per il proprio account. Da quel momento conosce tutti i successivi, compreso
quello che il sito sta per mandare a voi.

## Casuale non vuol dire imprevedibile

Il modulo `random` di Python usa un algoritmo del 1997, il **Mersenne Twister**. È ottimo per simulazioni e
giochi: distribuzione uniforme, veloce, e un periodo così lungo che non si ripeterà mai.

Però è una macchina senza sorprese. Ha uno stato interno di 624 numeri da 32 bit. A ogni richiesta ne prende
uno, lo rimescola e lo consegna. Finiti i 624, calcola i successivi a partire da quelli vecchi. Chi conosce lo
stato conosce il futuro.

```mermaid
flowchart LR
    ST["ico:ingranaggi Stato interno<br/>624 numeri"] -- "rimescola" --> U["ico:documento Codice<br/>visibile"]
    U -- "rimescola al contrario" --> C["ico:attaccante Copia<br/>dello stato"]
    C --> F["ico:orologio Codici futuri"]
    style C fill:#fde2e4,stroke:#e63946
```

## Il rimescolamento si annulla

Prima di uscire, ogni numero passa per quattro operazioni di spostamento e XOR. Servono a migliorare la
distribuzione, non a nascondere qualcosa, e nessuna perde informazione.

Prendete `y = x ^ (x >> 18)`. I 18 bit più alti di `y` sono identici a quelli di `x`, perché lì lo spostamento
ha portato solo zeri. Conoscendo quelli si ricavano i bit successivi, e così via. Lo stesso vale per gli altri
tre passaggi.

Ogni codice visto restituisce quindi un numero esatto dello stato. Con 624 codici consecutivi lo stato è
completo.

## Lab

Salvate come `dadi.py`:

```python
import random


def annulla_destra(y, s):
    x = y
    for _ in range(32 // s + 1):
        x = y ^ (x >> s)
    return x


def annulla_sinistra(y, s, maschera):
    x = y
    for _ in range(32 // s + 1):
        x = y ^ ((x << s) & maschera)
    return x


def stato_da(uscita):
    """Ripercorre al contrario i quattro passaggi finali del generatore."""
    y = annulla_destra(uscita, 18)
    y = annulla_sinistra(y, 15, 0xEFC60000)
    y = annulla_sinistra(y, 7, 0x9D2C5680)
    return annulla_destra(y, 11)


# Il sito: genera un codice a 32 bit per ogni richiesta. Il seme non lo conosciamo.
sito = random.Random()


def nuovo_codice():
    return f"{sito.getrandbits(32):08x}"


# L'attaccante chiede 624 codici per sé
visti = [int(nuovo_codice(), 16) for _ in range(624)]

# ...e ricostruisce lo stato interno
copia = random.Random()
copia.setstate((3, tuple(stato_da(v) for v in visti) + (624,), None))

previsti = [f"{copia.getrandbits(32):08x}" for _ in range(1000)]
veri = [nuovo_codice() for _ in range(1000)]
print("previsto:", previsti[:3])
print("vero:    ", veri[:3])
print("indovinati:", sum(a == b for a, b in zip(previsti, veri)), "su 1000")
```

Eseguitelo con `python3 dadi.py`:

```text
previsto: ['5f384a30', '20b65fe6', 'e0007c93']
vero:     ['5f384a30', '20b65fe6', 'e0007c93']
indovinati: 1000 su 1000
```

Mille su mille. Non è una stima: è lo stesso generatore, in due copie sincronizzate. Il seme non è mai stato
cercato, quindi sceglierne uno migliore non avrebbe aiutato.

## La correzione

```python
import secrets

codice = secrets.token_urlsafe(32)
```

Il modulo `secrets` chiede i numeri al sistema operativo, che usa un generatore **crittografico**: anche
vedendo miliardi di uscite, non si risale allo stato. La regola è semplice. Se qualcuno guadagna qualcosa a
indovinare il numero, si usa `secrets`.

In altri linguaggi il nome cambia, la trappola no: `Math.random()` in JavaScript va sostituito con
`crypto.getRandomValues()`, `java.util.Random` con `SecureRandom`.

## Che cosa è semplificato

- **I codici sono consecutivi e completi.** In un sito vero altri utenti consumano numeri nel mezzo. L'attacco
  diventa più laborioso, non impossibile.
- **Ogni codice mostra 32 bit interi.** Se se ne vede solo una parte, servono più campioni e un sistema di
  equazioni.
- **32 bit sono comunque pochi** per un codice di recupero, anche con un generatore perfetto.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> basta reinizializzare spesso il generatore con l'ora corrente?</summary>
<p>No, peggiora. L'ora di una richiesta si conosce con buona approssimazione. In un giorno ci sono circa
86 milioni di millisecondi: provarli tutti come seme è un lavoro breve per un computer normale. Prima
servivano 624 codici, così ne basta uno.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un generatore statistico risponde alla domanda "questi numeri sono ben distribuiti?". Per un segreto la domanda
è un'altra: "chi li ha visti può calcolare il prossimo?".

Nel [prossimo capitolo]({{< relref "post/rompere-ecdsa-nonce" >}}) il numero casuale è ottimo, ma viene usato
due volte. Basta quello per perdere una chiave privata.
