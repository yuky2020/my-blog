---
title: "Una connessione, due siti: la richiesta che mente"
description: "Il nome del sito si dichiara due volte, e le due versioni possono essere diverse. Domain fronting, codice 421 e i mille modi di scrivere /admin."
slug: "opensase-richiesta-bugiarda"
date: 2026-12-23T20:02:00+01:00
lastmod: 2026-12-23T20:02:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - HTTP
    - TLS
    - Python
keywords:
    - "domain fronting"
    - "421 Misdirected Request"
    - "SNI Host mismatch"
    - "normalizzazione percorso"
image: "cover.png"
toc: true
links:
  - title: "ADR-0018 di OpenSASE"
    description: "L'ispezione TLS sull'Edge."
    website: https://yuky2020.github.io/opensase/adr/0018-tls-inspection/
  - title: "ADR-0023 di OpenSASE"
    description: "HTTP/2 sul percorso ispezionato."
    website: https://yuky2020.github.io/opensase/adr/0023-http2-inspected-path/
---

## Il problema: due nomi per la stessa richiesta

Una connessione HTTPS dichiara il nome del sito due volte. La prima all'inizio, in chiaro, nel campo SNI.
La seconda dentro il canale cifrato, nell'intestazione `Host` di ogni richiesta.

Di solito coincidono. Ma niente obbliga a scrivere la stessa cosa:

```text
SNI:   app.example          <- visibile a chi controlla la rete
Host:  vietato.example      <- visibile solo a chi decifra
```

Se i due siti stanno sulla stessa infrastruttura condivisa, il server guarda `Host` e risponde con il
secondo. Il controllo ha visto passare un nome permesso. Questa tecnica si chiama **domain fronting**.

## Aprire non basta

Con l'ispezione attiva l'Edge vede entrambi i nomi. Sembra risolto, ma dipende da *quando* li guarda.

Una connessione può trasportare decine di richieste, una dopo l'altra. Se il controllo avviene all'apertura,
e poi si lascia scorrere, la prima richiesta sarà innocente e la seconda no.

```mermaid
sequenceDiagram
    participant B as Browser
    participant E as Edge
    B->>E: SNI app.example
    E-->>B: permesso
    B->>E: Host app.example, /home
    E-->>B: 200
    B->>E: Host vietato.example
    E-->>B: 421
```

OpenSASE confronta i nomi su **ogni richiesta**. Se `Host` è diverso dal nome della connessione, la risposta
è `421`, e nel registro compare `web:host-mismatch`.

Il codice 421 si chiama *Misdirected Request* e dice proprio questo: "hai sbagliato connessione". Un browser
onesto, che stava riusando un collegamento per risparmiare tempo, ne apre uno nuovo e tutto funziona. Chi
stava barando si ritrova davanti al controllo che voleva evitare.

## Il percorso con i travestimenti

Lo stesso gioco si fa con il percorso. La regola dice "blocca `/admin`". Il server considera tutte queste
righe la stessa pagina:

```text
/admin
//admin
/x/../admin
/ADMIN
/%61dmin
```

Un confronto lettera per lettera ne blocca una su cinque. Prima di confrontare, quindi, l'Edge porta il
percorso in una **forma unica**: decodifica i caratteri, risolve i `..`, elimina le barre doppie e ignora
maiuscole e minuscole.

C'è un dettaglio importante: la forma pulita serve solo per decidere. La richiesta che parte verso il server
è quella originale, senza ritocchi. Un controllo che corregge ciò che controlla finisce per rompere i siti
strani ma legittimi.

## Chiudere le uscite laterali

Resta un modo per evitare tutto: non passare di qui. I browser moderni parlano volentieri HTTP/3, che viaggia
su UDP e non attraversa il controllo.

Per i dispositivi con regole sul web, l'Edge rifiuta quel traffico. Il browser ripiega su TCP in un attimo, e
l'utente non se ne accorge.

## Che cosa non copre

- **Chi non viene ispezionato.** Senza aprire TLS l'Edge vede solo il primo nome. Il fronting, lì, passa.
- **Le differenze di opinione.** Ogni server interpreta i percorsi a modo suo. Un'applicazione che tratta
  `;` o la doppia codifica in modo particolare può ancora vedere una pagina diversa da quella che vede l'Edge.
- **Il prefisso è un prefisso.** `/admin` blocca anche `/administrator`. Per la sola cartella si scrive
  `/admin/`.

## Lab

Sei richieste, due controlli. Salvate come `richieste.py`:

```python
from posixpath import normpath
from urllib.parse import unquote


def ingenuo(sni, host, percorso):
    """Guarda il nome della connessione e il percorso così com'è."""
    if sni == "vietato.example" or percorso.startswith("/admin"):
        return "403"
    return "passa"


def attento(sni, host, percorso):
    if host.lower() != sni.lower():
        return "421"  # questa connessione è per un altro nome
    pulito = normpath("/" + unquote(percorso).lstrip("/")).lower()
    if sni == "vietato.example" or pulito.startswith("/admin"):
        return "403"
    return "passa"


RICHIESTE = [
    ("app.example", "app.example", "/home"),
    ("app.example", "app.example", "/admin"),
    ("app.example", "vietato.example", "/"),
    ("app.example", "app.example", "//admin"),
    ("app.example", "app.example", "/x/../ADMIN/utenti"),
    ("app.example", "app.example", "/%61dmin"),
]

print(f"{'SNI':12} {'Host':16} {'percorso':19} ingenuo  attento")
for sni, host, percorso in RICHIESTE:
    a, b = ingenuo(sni, host, percorso), attento(sni, host, percorso)
    print(f"{sni:12} {host:16} {percorso:19} {a:8} {b}")
```

Eseguitelo con `python3 richieste.py`:

```text
SNI          Host             percorso            ingenuo  attento
app.example  app.example      /home               passa    passa
app.example  app.example      /admin              403      403
app.example  vietato.example  /                   passa    421
app.example  app.example      //admin             passa    403
app.example  app.example      /x/../ADMIN/utenti  passa    403
app.example  app.example      /%61dmin            passa    403
```

Quattro richieste su cinque, tra quelle da fermare, superano il controllo ingenuo. E nessuna è esotica: si
scrivono con `curl` in dieci secondi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non correggere semplicemente l'intestazione Host?</summary>
<p>Perché l'Edge dovrebbe indovinare che cosa voleva il client. Riscrivere <code>Host</code> con il nome
permesso manderebbe la richiesta a un sito diverso da quello chiesto, magari con dentro i cookie dell'altro.
Rifiutare è più semplice e non rompe i browser: il 421 esiste apposta per farli riprovare.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando un controllo e un server leggono lo stesso testo in due modi diversi, lo spazio in mezzo appartiene
all'attaccante. Il lavoro è ridurre quello spazio, non aggiungere regole.

Finora le regole riguardavano un sito alla volta. Ma "blocca il gioco d'azzardo" vuol dire centinaia di
migliaia di siti. Nel [prossimo capitolo]({{< relref "post/opensase-categorie-otto-byte" >}}) ne facciamo stare quasi sei milioni in una manciata di memoria.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
