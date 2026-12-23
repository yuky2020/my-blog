---
title: "Il portatile che era in due città"
description: "Due server giurano di avere lo stesso dispositivo. Chi ha scritto per ultimo e chi l'ha visto per ultimo non sono la stessa persona."
slug: "opensase-dove-sei"
date: 2026-12-23T20:14:00+01:00
lastmod: 2026-12-23T20:14:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Sistemi distribuiti
    - WireGuard
    - Python
keywords:
    - "backbone"
    - "sistemi distribuiti"
    - "WireGuard handshake"
    - "roaming"
image: "cover.png"
toc: true
links:
  - title: "ADR-0050 di OpenSASE"
    description: "La dorsale tra gli Edge."
    website: https://yuky2020.github.io/opensase/adr/0050-edge-backbone/
---

## Il problema: a chi consegno questo pacchetto?

Con un solo Edge tutto è semplice: se due dispositivi sono collegati, sono collegati lì. Con un Edge a Milano e
uno a Francoforte, un collega a Milano può scrivere a qualcuno che sta a Francoforte. Nella prima versione quel
pacchetto veniva scartato.

Serve una **dorsale** tra gli Edge. E serve sapere, in ogni momento, dove si trova ciascuno.

## La parte facile

Ogni dispositivo ha un indirizzo interno unico in tutta l'installazione. Quindi l'indirizzo basta a
identificarlo: non occorre etichettare i pacchetti con il nome dell'azienda.

Gli Edge si collegano tra loro con WireGuard, protetto dallo stesso scambio post-quantum delle sessioni. Il
Control Plane distribuisce una mappa: questo dispositivo sta su quell'Edge.

```mermaid
flowchart LR
    A["ico:portatile Anna"] --> M["ico:server Edge Milano"]
    M == "dorsale" ==> F["ico:server Edge Francoforte"]
    F --> B["ico:telefono Bruno"]
    M -. "chi è collegato" .-> C["ico:documento Control Plane"]
    F -. "chi è collegato" .-> C
    C -. "mappa" .-> M
    C -. "mappa" .-> F
    style C fill:#fde2e4,stroke:#e63946
```

## La parte difficile: chi si sposta

Il portatile di Bruno era a Milano. Prende un treno, si ricollega e finisce a Francoforte. Nessuno avvisa
Milano: un coperchio chiuso non manda saluti. Per un paio di minuti **entrambi** gli Edge hanno una sessione con
lui, ed entrambi la segnalano.

A chi credere?

La prima idea è: all'ultimo che scrive. Ma gli Edge scrivono a intervalli regolari, tutti e due. L'ultimo è
semplicemente quello che ha il turno adesso. La mappa oscilla, e a volte indica il posto sbagliato.

## La domanda giusta

Il punto è che un rapporto dice "ho una sessione", non "l'ho sentito". Serve una prova che **solo il
dispositivo** può produrre.

WireGuard la offre già. Mentre il tunnel è in uso, i due capi rifanno la stretta di mano ogni due minuti
circa, e per farla serve la chiave privata del dispositivo. L'ora dell'ultima stretta è l'ora dell'ultimo
contatto certo.

Quindi ogni Edge riferisce anche quella, e il Control Plane sceglie **la più recente**. Milano può ripetere
quanto vuole che Bruno è lì: la sua ultima stretta è vecchia, e perde.

Con la stessa informazione si fa pulizia. Dopo 150 secondi senza strette, la sessione è considerata inattiva e
l'Edge smette di segnalarla.

## Controllare due volte

Il primo Edge applica le regole prima di spedire. Il secondo le **ricontrolla** all'arrivo. Sembra uno spreco.

Serve se uno dei due è compromesso, o ha regole vecchie di qualche secondo. In più, WireGuard accetta da
ciascun Edge solo gli indirizzi che la mappa colloca lì. Un Edge non può fingere di parlare per il dispositivo
di un altro.

## Che cosa non copre

- **Il momento del trasloco.** Le connessioni tra Edge si riprendono in 20 o 30 secondi, e quelle aperte cadono.
- **Le installazioni enormi.** Ogni Edge è collegato a tutti gli altri. Va bene per qualche decina, poi servirà
  un altro disegno.
- **Il traffico Internet.** Non usa mai la dorsale: esce dall'Edge a cui si è collegati.

## Lab

Il treno di Bruno in sei istanti. Per semplicità Milano ha sempre il turno più recente. Salvate come
`trasloco.py`:

```python
TTL = 60  # un rapporto più vecchio di un minuto non conta


def ultimo_rapporto(rapporti, adesso):
    """Vince chi ha scritto per ultimo."""
    vivi = [r for r in rapporti if adesso - r["ora"] <= TTL]
    return max(vivi, key=lambda r: r["ora"])["edge"] if vivi else None


def ultima_stretta(rapporti, adesso):
    """Vince chi ha sentito il dispositivo per ultimo."""
    vivi = [r for r in rapporti if adesso - r["ora"] <= TTL]
    if not vivi:
        return None
    return max(vivi, key=lambda r: (r["stretta"], r["ora"]))["edge"]


# Al secondo 100 il portatile passa da Milano a Francoforte.
# Milano ha ancora la vecchia sessione e continua a segnalarla.
print("secondo  ultimo rapporto  ultima stretta di mano")
for t in range(90, 141, 10):
    rapporti = [{"edge": "milano", "ora": t, "stretta": 70}]
    if t >= 100:
        rapporti.append({"edge": "francoforte", "ora": t - 3, "stretta": 100})
    print(f"{t:7}  {ultimo_rapporto(rapporti, t):15}  {ultima_stretta(rapporti, t)}")
```

Eseguitelo con `python3 trasloco.py`:

```text
secondo  ultimo rapporto  ultima stretta di mano
     90  milano           milano
    100  milano           francoforte
    110  milano           francoforte
    120  milano           francoforte
    130  milano           francoforte
    140  milano           francoforte
```

Con il primo criterio Bruno resta a Milano per sempre, o almeno finché Milano continua a scrivere. Con il
secondo il passaggio è immediato, al primo rapporto che contiene la stretta nuova.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E se l'orologio di un Edge è sbagliato?</summary>
<p>È il punto debole di ogni confronto tra orari di macchine diverse. Un Edge avanti di dieci minuti vincerebbe
sempre. Il Control Plane scarta i valori non plausibili, ma la vera risposta è tenere gli orologi
sincronizzati, cosa che i certificati a breve durata richiedono già.</p>
</details>
{{< /rawhtml >}}

## Conclusione

"Chi ha parlato per ultimo" e "chi ha visto per ultimo" sembrano la stessa domanda. Sono due, e solo la seconda
riguarda il mondo reale.

Sappiamo dove sono i dispositivi. Il [prossimo capitolo]({{< relref "post/opensase-stato-dispositivo" >}}) si chiede in che **stato** sono, e che cosa fare quando la risposta è
"non lo so".

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
