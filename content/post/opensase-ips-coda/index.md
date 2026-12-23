---
title: "Il progetto durato un giorno: rilevare le intrusioni"
description: "Copia per rilevare, coda per bloccare: un disegno elegante, smentito dalla prima prova dal vivo. Come un'opzione di compilazione ha cambiato il piano."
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
image: "cover.png"
toc: true
links:
  - title: "ADR-0046 di OpenSASE"
    description: "La prevenzione delle intrusioni sull'Edge."
    website: https://yuky2020.github.io/opensase/adr/0046-edge-ips/
---

## Il problema: gli attacchi che non sono siti

Fin qui l'Edge ha guardato nomi, pagine e file. Ma molti attacchi non passano dal web: un comando infilato
in un vecchio servizio, un computer infetto che chiama casa a intervalli regolari.

Per questo esistono i sistemi di **prevenzione delle intrusioni**. Leggono i pacchetti e li confrontano con
migliaia di descrizioni di attacchi noti. OpenSASE non ne scrive uno: usa Suricata, un motore aperto e maturo,
in un contenitore accanto all'Edge.

## Due modi di guardare

Ogni azienda può scegliere:

- **rileva**: segnala, ma lascia passare tutto;
- **previeni**: segnala e scarta.

Il secondo è quello che si vorrebbe sempre. In pratica, una descrizione troppo generica può scambiare per
attacco il gestionale dell'ufficio. Perciò si comincia rilevando, si guarda che cosa salta fuori e solo dopo
si blocca.

## Il piano su carta

I due modi hanno esigenze diverse. Per bloccare, il pacchetto deve **aspettare** il verdetto: il kernel lo
mette in una coda (NFQUEUE) e il motore risponde "passa" o "scarta". Per segnalare basta una **copia**: il
kernel ne manda una al motore (NFLOG) e il pacchetto vero è già lontano.

Copia per rilevare, coda per bloccare. Elegante, e scritto nero su bianco nella decisione di progetto,
approvata il 7 dicembre.

## Il giorno dopo

L'8 dicembre è arrivata la prima prova dal vivo, con l'immagine pubblica di Suricata. Il modo "rileva" non
vedeva niente. La spiegazione era nelle opzioni con cui era stata compilata:

```text
NFLOG support: no
```

Quella versione del programma, semplicemente, **non sapeva leggere le copie**. Il tentativo di aggirare il
problema con la libreria di cattura è fallito per un altro formato non supportato.

Le strade erano due. Costruire e mantenere una propria immagine di Suricata, con gli aggiornamenti di
sicurezza a carico del progetto. Oppure cambiare disegno.

```mermaid
flowchart LR
    P["ico:pacchetto Pacchetti"] --> K{"Modo del tenant"}
    K -- "previeni" --> Q0["ico:lente Coda 0<br/>verdetto vero"]
    K -- "rileva" --> Q1["ico:lente Coda 1<br/>risponde sempre 'passa'"]
    Q0 --> I(("Internet"))
    Q1 --> I
    style Q1 fill:#fde2e4,stroke:#e63946
```

Ha vinto la seconda: anche "rileva" usa una coda, separata, con un motore che risponde sempre "passa". Il
prezzo è un piccolo ritardo, perché ora anche quel traffico aspetta. Il guadagno è un'immagine standard,
aggiornata da altri.

## Se il motore si ferma

Con una coda c'è una domanda in più. Se nessuno risponde, i pacchetti restano lì, e la rete si blocca.

Il kernel offre un'opzione: se la coda non ha un lettore, lascia passare. OpenSASE la usa in partenza, e
mostra il guasto nel portale. Chi preferisce fermare tutto può scegliere il contrario con
`-ips-fail-closed`.

Nel modo "rileva", invece, l'opzione è sempre attiva: un controllo che non deve bloccare non può farlo nemmeno
da guasto.

## Che cosa non copre

- **Il traffico già aperto.** L'ispezione web e le app interne seguono un altro percorso e non passano da
  Suricata.
- **Il contenuto cifrato.** Di una connessione TLS il motore vede l'inizio e i tempi, non il testo.
- **Regole per azienda.** L'elenco degli attacchi è uno per tutto l'Edge. Spegnerne una sola per un tenant
  non è ancora possibile.
- **Il costo.** Guardare ogni pacchetto consuma processore. Gli obiettivi di velocità del progetto valgono con
  questa funzione spenta.

## Lab

Simuliamo la coda con mille pacchetti, dieci dei quali ostili. Salvate come `coda.py`:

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
    return "passa", p == ATTACCO  # segnala e lascia andare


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

Eseguitelo con `python3 coda.py`:

```text
caso                         passati  attacchi  allarmi
rileva                          1000        10       10
previeni                         990         0       10
motore giù, coda aperta         1000        10        0
motore giù, coda chiusa            0         0        0
```

Confrontate la prima riga con la terza. Dall'esterno sono identiche: passa tutto. La differenza è l'ultima
colonna: dieci allarmi contro **nessuno**. Un motore fermo e una rete tranquilla si somigliano molto, e per
questo lo stato del motore va mostrato a parte.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Non si poteva controllare prima se l'immagine supportava NFLOG?</summary>
<p>Sì, con un comando: <code>suricata --build-info</code>. È la lezione più economica di questa storia. Quando un
disegno si appoggia a una funzione opzionale di un programma altrui, quella funzione va verificata sul
pacchetto che si userà davvero, prima di scrivere il documento.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un documento di progetto è un'ipotesi. In questo caso è durata un giorno. Il documento però non è stato
riscritto come se niente fosse: in fondo c'è un emendamento con la data, la prova e il motivo.

Un attacco si riconosce da come è fatto. A volte però si vuole decidere in base a **dove** va il traffico. Il
[prossimo capitolo]({{< relref "post/opensase-paese-indirizzo" >}}) prova a rispondere a una domanda che sembra banale: in che paese sta un indirizzo?

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
