---
title: "Il file che garantiva per sé stesso"
description: "Un Edge che riparte senza rete deve fidarsi di una copia su disco. Quella copia conteneva le regole firmate e, accanto, la chiave per verificarle."
slug: "opensase-edge-senza-rete"
date: 2026-12-23T20:18:00+01:00
lastmod: 2026-12-23T20:18:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Firme digitali
    - Resilienza
    - Python
keywords:
    - "root of trust"
    - "Ed25519"
    - "offline"
    - "cache firmata"
image: "cover.png"
toc: true
links:
  - title: "ADR-0014 di OpenSASE"
    description: "L'Edge privato e il funzionamento senza rete."
    website: https://yuky2020.github.io/opensase/adr/0014-private-edge/
---

## Il problema: la sede senza telefono

Un Edge può stare anche dentro l'azienda, a servire una sola organizzazione. Riceve utenti e regole dal Control
Plane. Un giorno la linea cade, e mentre è giù qualcuno riavvia la macchina.

Nella prima versione quell'Edge restava ad aspettare. L'ufficio era fermo, anche per ciò che stava nella stanza
accanto.

## Ricordarsi l'ultima versione buona

La soluzione è una copia su disco. A ogni aggiornamento l'Edge salva dispositivi, regole e certificati. Se al
riavvio il Control Plane non risponde, riparte da lì.

Il salvataggio è fatto in modo che un'interruzione a metà non lasci un file rotto: si scrive un file nuovo, ci si
assicura che sia sul disco e solo allora si sostituisce il vecchio.

Fin qui è ordinaria prudenza. Ma quel file decide **chi può entrare**. Chi lo scrive, comanda.

## Il file che garantiva per sé stesso

Le regole nel file erano già firmate dal Control Plane, e l'Edge verificava la firma al caricamento. Sembrava a
posto.

Per verificare una firma però serve una chiave pubblica. Da dove la prendeva? **Dallo stesso file.**

```mermaid
flowchart LR
    subgraph F["File sul disco"]
        K["ico:chiave Chiave per verificare"]
        R["ico:documento Regole firmate"]
    end
    K -- "verifica" --> R
    A["ico:attaccante Chi scrive il file"] -- "sostituisce entrambe" --> F
    style A fill:#fde2e4,stroke:#e63946
```

La prova di sicurezza del 20 novembre lo ha dimostrato. Il test ha messo nel file una chiave propria, ha
rifirmato le regole dopo averle svuotate, e ha riavviato l'Edge senza rete. L'Edge le ha applicate tutte, senza
un avviso.

È come un documento d'identità con scritto sotto: "autentico, garantisco io".

## "Tanto chi scrive lì ha già tutto"

La prima valutazione era stata di accettare il rischio. Il ragionamento: chi può scrivere in quella cartella può
anche leggere la chiave dell'Edge, e quindi ha già vinto.

Il rapporto obiettava con un fatto. Nell'installazione di prova la cartella dei dati era scrivibile, mentre
quella delle chiavi era di **sola lettura** e separata. Un piccolo difetto, di quelli che permettono di scrivere
un file nel posto sbagliato, sarebbe bastato a cambiare tutte le regole. "Scrivere" e "leggere" sono due poteri
diversi.

La correzione: l'Edge sigilla l'intero file con la **propria** chiave, che nel file non c'è. Al riavvio controlla
prima quel sigillo, poi tutto il resto.

Nella stessa prova è emerso un secondo difetto. Il filtro "tieni solo i dispositivi della tua organizzazione"
veniva applicato ai dati in arrivo dalla rete, ma non a quelli letti dal disco. Le stesse informazioni, da due
porte, con controlli diversi. Ora passano dallo stesso filtro.

## Che cosa può fare senza rete

- I dispositivi già iscritti si collegano, con le loro regole.
- Le risposte "chiedi al Control Plane" diventano **no**.
- I registri si accumulano e partono quando la linea torna.

## Che cosa non copre

- **Le revoche.** Un dispositivo revocato durante il guasto continua a entrare finché l'Edge non si riaggiorna.
- **I guasti lunghi.** I certificati dei dispositivi durano 24 ore e li rinnova il Control Plane. Oltre, le
  sessioni finiscono.
- **Chi ha la chiave dell'Edge.** Può ancora scrivere un file con il sigillo giusto. È un rischio accettato, e
  scritto.

## Lab

Rifacciamo l'attacco, prima e dopo. Serve la libreria `cryptography`. Salvate come `sigillo.py`:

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

Eseguitelo con `python3 sigillo.py`:

```text
prima, cache vera:  True
prima, cache falsa: True
dopo,  cache vera:  True
dopo,  cache falsa: False
dopo,  vecchio sigillo su cache falsa: False
```

La seconda riga è il bug: `True`. La firma sulle regole false è **matematicamente perfetta**. È solo la firma
della persona sbagliata, e il programma non aveva modo di saperlo.

Le righe seguenti usano una chiave che l'attaccante non possiede. L'ultimo tentativo, riciclare il sigillo vecchio
su un file nuovo, fallisce per lo stesso motivo.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Non bastava scrivere la chiave del Control Plane nella configurazione?</summary>
<p>È l'altra soluzione, ed era quella proposta nel rapporto. Il problema è che quella chiave ruota, e andrebbe
aggiornata a mano su ogni Edge. Il sigillo con la chiave dell'Edge protegge tutto il file in un colpo solo,
compresi l'elenco dei dispositivi e i certificati, e non aggiunge niente da distribuire.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Ogni verifica parte da qualcosa di cui ci si fida già. Se quel qualcosa arriva insieme ai dati da verificare,
non è una verifica: è una formalità.

Resta l'aggiornamento più delicato: quello del programma stesso. Nel [prossimo capitolo]({{< relref "post/opensase-aggiornamento" >}}) un servizio con tutti i permessi
scarica un file da Internet e lo installa.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
