---
title: "Un browser che gira altrove: l'isolamento a pixel"
description: "Un sito sospetto si apre su un server usa e getta e all'utente arriva solo un video. Come funziona l'isolamento del browser in OpenSASE, quanto costa e perché all'inizio era stato rimandato."
slug: "opensase-browser-isolato"
date: 2026-12-23T13:16:00+01:00
lastmod: 2026-12-23T13:16:00+01:00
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
image: "cover.png"
toc: true
links:
  - title: "ADR-0057 di OpenSASE"
    description: "Le quattro opzioni e la proposta di rimandare."
    website: https://yuky2020.github.io/opensase/adr/0057-remote-browser-isolation/
  - title: "ADR-0059 di OpenSASE"
    description: "La decisione finale, con i dettagli della sessione."
    website: https://yuky2020.github.io/opensase/adr/0059-pixel-streaming-browser-isolation/
---

## Il problema: né sì né no

Un dipendente riceve un link a un dominio registrato ieri. Potrebbe essere un nuovo fornitore, o una trappola.
Un filtro web ha due risposte: bloccare, e qualcuno chiamerà l'assistenza, oppure lasciar passare e sperare.

Il rischio non è soltanto scaricare qualcosa. Una pagina web è un programma che il browser esegue appena la
aprite. Se sfrutta una falla del browser, basta la visita.

L'isolamento propone una terza risposta: **aprila, ma non qui**.

## Quattro modi, tre scartati

Prima di scrivere codice, il progetto ha messo a confronto quattro strade.

| Opzione | Sul dispositivo arriva | Perché sì o no |
|---|---|---|
| Ricostruire la pagina senza script | HTML e CSS ripuliti | i siti moderni si rompono, e il browser interpreta comunque dati ostili |
| Browser remoto sull'Edge | un video | una fuga dalla sandbox arriverebbe dove passa il traffico di tutti |
| Sola lettura | la pagina vera, senza invio di moduli | economica, ma il codice gira ancora sul dispositivo |
| **Browser remoto su un nodo separato** | **un video** | la più sicura, e la più costosa |

La prima proposta fu di **non farlo**. Un browser remoto occupa centinaia di megabyte per sessione, va
ricostruito ogni due settimane per seguire gli aggiornamenti di Chromium, ed è un componente che esegue
codice ostile di mestiere. Meglio partire dalla sola lettura.

Il giorno dopo la decisione cambiò, perché la sola lettura non risponde alla domanda iniziale: il codice
della pagina gira comunque sul dispositivo. Le obiezioni però non sono sparite. Sono diventate requisiti.

## Come funziona

```mermaid
flowchart LR
    U["Browser<br/>dell'utente"] -- "tasti e mouse" --> E["Edge"]
    E -- "video" --> U
    E <--> N["Nodo di isolamento"]
    subgraph N2["Contenitore usa e getta"]
      C["Chromium"]
    end
    N --> N2
    C -- "traffico web" --> E
    E --> I(("Sito dubbio"))
    style C fill:#fde2e4,stroke:#e63946
```

1. L'utente apre il link. Una regola dice `isolate`.
2. L'Edge non risponde con il sito, ma con una propria pagina: un riquadro video e poco altro.
3. Su un nodo separato parte un contenitore con dentro un Chromium vero, che apre il sito.
4. L'immagine viene compressa in video e spedita. Indietro vanno tasti e movimenti del mouse.

Se il sito buca il browser, ha bucato quello nel contenitore. Lì non trova documenti, password o una rete
aziendale. Trova una macchina che verrà distrutta dopo cinque minuti senza attività, o al massimo dopo
un'ora.

## Il contenitore non ha una rete

Il dettaglio più importante è un'assenza. Un browser senza rete sembra inutile, ma qui è proprio il punto:
il contenitore **non ha interfacce di rete**. Per navigare, ogni connessione deve tornare indietro
all'Edge, che la tratta come traffico dell'utente e applica le stesse regole.

Così un sito isolato non può usare il browser remoto per esplorare la rete del nodo, né per raggiungere
indirizzi privati o applicazioni interne. E un sito *bloccato* resta bloccato anche da dentro: l'isolamento
non è un modo per aggirare il filtro.

Il nodo segue la stessa logica del [Connector]({{< relref "post/opensase-connector-ztna" >}}): chiama lui
l'Edge, e non accetta connessioni da fuori.

## Il biglietto

La pagina dell'Edge deve dimostrare di avere diritto a una sessione. Riceve un biglietto firmato, che vale:

- per **un dispositivo** solo;
- per **un indirizzo** solo;
- per **60 secondi**;
- per **una volta** sola.

Ogni limite chiude un abuso diverso. Senza il primo, basterebbe copiare il biglietto a un altro. Senza
l'ultimo, si potrebbero aprire cento sessioni con lo stesso, e ognuna costa un gigabyte di memoria.

## Che cosa non copre

- **Il phishing, almeno in parte.** Il video mostra la pagina falsa come quella vera. Se l'utente scrive la
  password, la password parte. Per quello aiutano la sola lettura e
  [l'autenticazione resistente al phishing]({{< relref "post/mfa-resistente-al-phishing" >}}).
- **La comodità.** Niente download, upload, audio o copia verso il dispositivo, in questa versione. Per un
  lettore di schermo un video è un rettangolo muto: è un limite serio di accessibilità.
- **L'economia.** Ogni sessione ha un processore e un gigabyte. È uno strumento per pochi siti dubbi, non
  per tutta la navigazione.
- **Un'evasione completa.** Serve una falla nel browser e una nell'isolamento del contenitore. È molto più
  difficile, non impossibile. gVisor aggiunge uno strato, se chi installa lo attiva.
- **Chi non ispeziona TLS.** Senza, l'Edge non può sostituire la pagina.

## Lab

Il pezzo che si presta a un laboratorio è il biglietto. Qui la firma è un HMAC, perché chi emette e chi
controlla sono lo stesso programma; OpenSASE usa Ed25519. Salvate come `biglietto.py`:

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

Eseguitelo con `python3 biglietto.py`:

```text
ladro:        rifiutato: è di un altro dispositivo
Anna:         apro https://sito-dubbio.example
Anna, ancora: rifiutato: già usato
modificato:   rifiutato: firma sbagliata
in ritardo:   rifiutato: scaduto
```

Notate l'ordine dei controlli. La firma viene **prima** di leggere il contenuto: fino a quel momento sono
byte di uno sconosciuto. E il biglietto si segna come usato solo alla fine, altrimenti il tentativo del
ladro brucerebbe quello di Anna.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché un video, e non una serie di immagini?</summary>
<p>Le immagini erano la via più semplice: il browser remoto sa già produrle. Ma ogni immagine è completa,
anche se è cambiata una riga. Un codec video spedisce solo le differenze e adatta la qualità alla rete. Su
una pagina ferma il traffico scende quasi a zero, mentre durante uno scorrimento il movimento resta
fluido.</p>
</details>
{{< /rawhtml >}}

## Conclusione

L'isolamento non rende sicura la pagina. Sposta il danno in un posto dove costa poco. Il lavoro sta nel
garantire che quel posto sia davvero vuoto: niente rete, niente dati, vita breve.

Resta da sapere chi ha deciso quali siti isolare, e se qualcuno ha cambiato quella regola di nascosto. Nel [prossimo capitolo]({{< relref "post/opensase-audit-concatenato" >}}) un registro che si accorge se lo modificate. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
