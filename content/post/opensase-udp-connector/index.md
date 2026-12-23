---
title: "Quanto costa mettere una telefonata dentro TCP"
description: "Trasportare UDP nel canale che c'è già è comodo, ma un pacchetto perso ferma tutti quelli dietro. Il conto, misurato."
slug: "opensase-udp-connector"
date: 2026-12-23T20:10:00+01:00
lastmod: 2026-12-23T20:10:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - UDP
    - HTTP/2
    - Python
keywords:
    - "head-of-line blocking"
    - "UDP over TCP"
    - "HTTP/2"
    - "ZTNA"
image: "cover.png"
toc: true
links:
  - title: "ADR-0049 di OpenSASE"
    description: "Applicazioni UDP attraverso il Connector."
    website: https://yuky2020.github.io/opensase/adr/0049-connector-udp/
---

## Il problema: la telefonata non è un file

Il [Connector]({{< relref "post/opensase-connector-ztna" >}}) porta un'app interna fuori dall'azienda senza
aprire porte. Nella prima versione trasportava solo TCP. Bastava per siti, database e desktop remoti.

Poi arrivano le altre richieste: un DNS interno, un centralino telefonico, un macchinario. Parlano **UDP**.

La differenza è di carattere. TCP è una raccomandata: arriva tutto, in ordine, a costo di aspettare. UDP è una
cartolina: parte e basta. Una telefonata preferisce la cartolina, perché una sillaba persa si perdona, mezzo
secondo di silenzio no.

## Il tubo che c'è già

Tra Connector ed Edge esiste un solo collegamento, aperto dal Connector verso l'esterno. È HTTP/2, quindi TCP.

Per trasportare UDP si poteva creare un secondo canale, con altre porte, altre chiavi e altri modi di
rompersi. Oppure infilare le cartoline nel tubo che c'è già. La prima versione fa la seconda cosa: ogni
conversazione UDP diventa un flusso HTTP/2, e ogni pacchetto è preceduto da due byte con la sua lunghezza, come
visto nel [capitolo 03]({{< relref "post/opensase-wireguard-tls-443" >}}).

```mermaid
flowchart LR
    D["ico:telefono Dispositivo"] -- "UDP" --> E["ico:server Edge"]
    E == "HTTP/2 su TCP<br/>lunghezza + pacchetto" ==> C["ico:container Connector"]
    C -- "UDP" --> A["ico:server Centralino"]
    style E fill:#fde2e4,stroke:#e63946
```

## Il conto: la coda alla cassa

Mettere UDP dentro TCP ha un prezzo preciso. Se un pacchetto si perde, TCP lo rispedisce, e intanto **trattiene
tutti quelli arrivati dopo**. È come la coda alla cassa: il primo cerca il portafoglio e aspettano tutti.

Le cartoline indipendenti sono diventate un treno. Su una linea pulita non si nota. Su una linea che perde
qualcosa, ogni perdita diventa una pausa.

Il documento di progetto lo scrive tra le conseguenze e lo accetta *per la prima versione*. Il Connector sta di
solito in un ufficio o in un data center, su una linea cablata, dove le perdite sono rare. La strada migliore,
i datagrammi di HTTP/3, è indicata come passo futuro.

## Una conversazione senza fine

UDP non ha un "pronto" né un "arrivederci". Quando finisce una conversazione?

Non si può sapere, quindi si decide: dopo 60 secondi di silenzio si chiude. Per il DNS, domanda e risposta,
ne bastano 30.

Serve anche un tetto. Un programma può spedire a migliaia di porte diverse in un secondo, e ognuna sembrerebbe
una conversazione nuova. Ogni dispositivo ne può tenere aperte al massimo 256 per Edge.

Le regole invece non cambiano. Ogni conversazione viene valutata come una connessione TCP, e il Connector
ricontrolla per conto suo che quella porta sia davvero pubblicata.

## Che cosa non copre

- **Le linee cattive.** Con molte perdite la voce ne risente. Il laboratorio mostra quanto.
- **I pacchetti enormi.** Oltre 8192 byte non passano. La telefonia e il DNS stanno molto sotto.
- **Chi si identifica con l'indirizzo IP.** Il server interno vede arrivare tutto dal Connector.

## Lab

Duemila pacchetti, uno ogni 20 millisecondi, il ritmo tipico di una telefonata. Il modello è semplificato: una
ritrasmissione costa sempre 60 millisecondi. Salvate come `attesa.py`:

```python
import random

random.seed(3)
N, RITARDO, RITRASMISSIONE = 2000, 20, 60  # tempi in millisecondi


def arrivi(perdita):
    """Un pacchetto ogni 20 ms. Chi si perde viene rispedito dopo un po'."""
    for i in range(N):
        persi = 0
        while random.random() < perdita:
            persi += 1
        yield i * 20, persi


def udp(perdita):
    return [RITARDO for _, persi in arrivi(perdita) if persi == 0]


def tcp(perdita):
    """Consegna in ordine: chi arriva dopo un buco aspetta."""
    ritardi, pronto = [], 0
    for inviato, persi in arrivi(perdita):
        pronto = max(pronto, inviato + RITARDO + persi * RITRASMISSIONE)
        ritardi.append(pronto - inviato)
    return ritardi


print("perdita  trasporto  consegnati  in ritardo  attesa massima")
for perdita in (0, 0.01, 0.05):
    for nome, f in (("UDP", udp), ("TCP", tcp)):
        r = f(perdita)
        tardi = sum(x > RITARDO for x in r)
        print(f"{perdita:6.0%}   {nome:9} {len(r):11} {tardi:11} {max(r):12} ms")
```

Eseguitelo con `python3 attesa.py`:

```text
perdita  trasporto  consegnati  in ritardo  attesa massima
    0%   UDP              2000           0           20 ms
    0%   TCP              2000           0           20 ms
    1%   UDP              1983           0           20 ms
    1%   TCP              2000          63           80 ms
    5%   UDP              1896           0           20 ms
    5%   TCP              2000         300          140 ms
```

Con il 5% di perdite, UDP ha smarrito un centinaio di pacchetti e non ne ha ritardato nessuno. TCP li ha
consegnati tutti, ma **trecento sono arrivati tardi**: il triplo di quelli persi. Ogni perdita ha rallentato
anche i vicini.

Per un file è un affare. Per una voce, trecento pezzi in ritardo sono peggio di cento mancanti.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora perché WireGuard dentro TLS, nel capitolo 03, era accettabile?</summary>
<p>Per lo stesso motivo: era un ripiego. Si usa quando UDP è bloccato, e tra una rete lenta e nessuna rete la scelta
è facile. Qui è la strada normale, e per questo il documento la chiama "accettabile per la prima versione" e
indica già quella che la sostituirà.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Riusare il canale che c'è ha permesso di pubblicare un DNS interno senza aggiungere niente alla rete. Il
compromesso è scritto, misurabile e ha già un successore. È il tipo di debito che si può firmare.

Dal Connector passiamo alle sedi intere. Il [prossimo capitolo]({{< relref "post/opensase-sedi-stessa-rete" >}}) parte da una coincidenza che capita di continuo: due uffici
con la stessa identica rete.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
