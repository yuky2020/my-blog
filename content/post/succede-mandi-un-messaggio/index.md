---
title: "La chiave del messaggio di ieri non esiste più"
description: "\"Cifrato end-to-end\" è solo metà della storia. L'altra metà è una chiave che cambia a ogni messaggio e cancella i propri passi."
slug: "succede-mandi-un-messaggio"
date: 2026-12-24T11:27:00+01:00
lastmod: 2026-12-24T11:27:00+01:00
categories:
    - Cryptography
tags:
    - "Crittografia"
    - "Messaggistica"
    - "Python"
keywords:
    - "crittografia end-to-end"
    - "double ratchet"
    - "Signal"
    - "forward secrecy"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "The Double Ratchet Algorithm"
    description: "La specifica pubblicata da Signal."
    website: https://signal.org/docs/specifications/doubleratchet/
---

## Il problema: e se domani rubano il telefono?

I messaggi passano da un server. Con la cifratura *end-to-end* il server vede solo byte senza senso, perché la chiave ce l'hanno i due telefoni.

Bene. Ma qualcuno potrebbe **registrare tutto oggi** e rubare la chiave fra un anno. Con una chiave sola, si aprirebbero insieme tutte le conversazioni passate.

## Una chiave che va solo avanti

La soluzione si chiama *ratchet*, come il cricchetto di una chiave a bussola: gira in un verso e nell'altro si blocca.

Il verso unico è una funzione di hash. Dallo stato di oggi si calcola quello di domani, ma **da quello di domani non si torna a oggi**. A ogni messaggio si ricava una chiave, si fa un passo avanti e si butta il vecchio stato.

```mermaid
flowchart LR
    S1["ico:ingranaggi Stato 1"] --> S2["ico:ingranaggi Stato 2"] --> S3["ico:ingranaggi Stato 3"]
    S1 --> K1["ico:chiave Chiave 1"]
    S2 --> K2["ico:chiave Chiave 2"]
    S3 --> K3["ico:chiave Chiave 3"]
```

Non ci sono frecce all'indietro, ed è tutto lì.

## Lab

Anna e Bruno si scrivono. Dopo il terzo messaggio qualcuno copia il telefono di Bruno, e ha pure tutto quello che è passato dal server. Il cifrario è un giocattolo: serve a vedere la catena, non a proteggere. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `cricchetto.py`:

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
        self.stato = H(b"avanti", self.stato)      # da qui non si torna indietro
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
        rubato = Catena(bruno.stato)               # qui qualcuno copia il telefono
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

Il risultato, uguale a quello di `python3 cricchetto.py`:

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

Il codice 4471 è salvo. Non perché sia nascosto bene, ma perché **la chiave che lo apriva non esiste più**, da nessuna parte.

I messaggi dopo il furto, invece, si leggono. Per questo ci sono *due* cricchetti: il secondo rimescola nuovo materiale segreto a ogni botta e risposta, e dopo un po' chi ha copiato il telefono resta fuori. Qui abbiamo costruito solo il primo.

## Che cosa non protegge

- **Quello che è sullo schermo.** Se i messaggi vecchi sono ancora nella chat, chi ha il telefono sbloccato li legge. Per quello servono i messaggi che scompaiono.
- **Le copie di riserva.** Se il backup sta in cloud senza una cifratura sua, è un'altra porta.
- **Chi parla con chi.** Il server vede comunque un traffico: quando, quanto spesso, spesso anche tra chi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Come so che la chiave è davvero dell'altra persona?</summary>
<p>L'app mostra un codice di sicurezza, uguale sui due telefoni. Confrontatelo di persona o a voce, con le poche persone per cui conta. È l'unico controllo che non passa dal server.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il modo più sicuro di custodire una chiave è non averla più.

Il messaggio era giusto. Quello che avete digitato, probabilmente no: nel [prossimo capitolo]({{< relref "post/succede-il-correttore-indovina" >}}) tocca al correttore.

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
