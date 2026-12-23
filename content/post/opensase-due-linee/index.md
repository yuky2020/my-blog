---
title: "Tre per cadere, cinque per rialzarsi"
description: "Passare alla linea di riserva è facile quando la fibra è morta. Quando va e viene, serve la pazienza di un termostato."
slug: "opensase-due-linee"
date: 2026-12-23T20:13:00+01:00
lastmod: 2026-12-23T20:13:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Multi-WAN
    - WireGuard
    - Python
keywords:
    - "multi WAN"
    - "isteresi"
    - "failover"
    - "WireGuard roaming"
image: "cover.png"
toc: true
links:
  - title: "ADR-0052 di OpenSASE"
    description: "Due linee sul Connector di sede."
    website: https://yuky2020.github.io/opensase/adr/0052-branch-multi-wan/
---

## Il problema: la fibra ballerina

Una sede ha due linee: la fibra e una scheda LTE di riserva. Quando la fibra cade, si passa all'altra. Una
frase, un `if`.

Il guasto netto, in effetti, è facile. Quello difficile è la linea che **un po' va e un po' no**. Un controllo
fallisce, il successivo riesce, quello dopo fallisce ancora. Un sistema ingenuo salta da una linea all'altra
ogni due secondi, e ogni salto disturba tutti. La cura è peggiore del male.

## Come si chiede a una linea se è viva

Vedere il cavo collegato non basta: il router di casa può essere acceso con Internet morta. Bisogna provare a
raggiungere **la destinazione che interessa**, cioè l'Edge.

Ogni due secondi, su ogni linea, il Connector apre una connessione verso l'Edge. Un secondo di attesa al
massimo.

C'è una trappola. Anche la linea di riserva va controllata, ma il sistema operativo spedisce tutto da quella
principale. Il controllo della scheda LTE uscirebbe dalla fibra, e direbbe "tutto bene" di una linea che non ha
mai toccato. Per questo ogni controllo è legato alla propria interfaccia e ha una propria tabella di
instradamento.

```mermaid
flowchart LR
    C["ico:router Connector"] -- "controllo 1" --> F["ico:globo Fibra"]
    C -- "controllo 2" --> L["ico:telefono LTE"]
    F --> E["ico:server Edge"]
    L --> E
    C -. "3 falliti: cambia<br/>5 riusciti: torna" .-> S{"Linea attiva"}
    style S fill:#fde2e4,stroke:#e63946
```

## Tre per scendere, cinque per risalire

La regola è asimmetrica:

- una linea è **giù** dopo 3 controlli falliti *di fila*;
- torna **su** dopo 5 riusciti *di fila*.

Si chiama **isteresi**, ed è la stessa idea del termostato, che non accende e spegne la caldaia a ogni decimo di
grado. Un singolo pacchetto perso non prova niente. Tre di fila cominciano a essere un indizio.

Perché cinque per tornare? Perché i due errori non costano uguale. Lasciare tardi una linea morta vuol dire
essere fermi: conviene sbrigarsi. Tornare presto su una linea instabile vuol dire ricadere subito, mentre la
riserva stava funzionando. Lì si può aspettare.

## Cambiare strada senza riagganciare

Quando la linea cambia, cambia anche l'indirizzo pubblico della sede. Una connessione normale morirebbe.

WireGuard no. Riconosce l'altro capo dalla **chiave**, non dall'indirizzo. Appena arriva un pacchetto autentico
da un posto nuovo, l'Edge aggiorna il recapito. Al momento del cambio il Connector ne spedisce subito uno, e le
connessioni dentro il tunnel proseguono. L'obiettivo di progetto è un'interruzione sotto i dieci secondi.

## Che cosa non copre

- **La somma delle velocità.** Le due linee non lavorano insieme: una è attiva, l'altra aspetta.
- **La linea lenta.** Il controllo dice se si passa, non quanto bene. Una fibra che perde un pacchetto su dieci
  può restare "viva".
- **I costi.** Se la riserva è a consumo, l'ufficio intero ci finisce sopra. Conviene saperlo prima.

## Lab

Una linea instabile per due minuti, e due modi di reagire. Salvate come `linee.py`:

```python
import random

random.seed(11)


def linea(secondo):
    """True se il controllo riesce. Dal 60 al 180 la fibra è ballerina."""
    if 60 <= secondo < 180:
        return random.random() < 0.6
    return True


def impulsiva(esiti):
    su, cambi = True, 0
    for ok in esiti:
        if ok != su:
            su, cambi = ok, cambi + 1
    return cambi


def paziente(esiti, giu=3, tornata=5):
    """Cambia idea solo dopo una serie di esiti contrari di fila."""
    su, fila, cambi = True, 0, 0
    for ok in esiti:
        fila = fila + 1 if ok != su else 0
        if fila >= (giu if su else tornata):
            su, fila, cambi = not su, 0, cambi + 1
    return cambi


esiti = [linea(s) for s in range(0, 300, 2)]
print("controlli:", len(esiti), " falliti:", esiti.count(False))
print("cambi di linea, impulsiva:", impulsiva(esiti))
print("cambi di linea, paziente: ", paziente(esiti))

guasto = [True] * 10 + [False] * 20
print("guasto vero, secondi per accorgersene:", 3 * 2)
print("cambi con il guasto vero: ", paziente(guasto))
```

Eseguitelo con `python3 linee.py`:

```text
controlli: 150  falliti: 24
cambi di linea, impulsiva: 28
cambi di linea, paziente:  4
guasto vero, secondi per accorgersene: 6
cambi con il guasto vero:  1
```

Ventotto cambi contro **quattro**, con gli stessi identici dati. E la pazienza costa poco: davanti a un guasto
vero, sei secondi per accorgersene e un solo cambio.

Provate a mettere `giu=1, tornata=1`: la versione paziente diventa quella impulsiva. Tutta la differenza sta in
due numeri.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Come si scelgono quei numeri?</summary>
<p>Si parte dal tempo che gli utenti sopportano e si torna indietro. Controlli ogni 2 secondi e 3 fallimenti fanno
circa 6 secondi, più la pausa di ogni tentativo: si resta sotto i dieci. Il numero per il ritorno si può
alzare senza fretta, perché nel frattempo la riserva funziona.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Reagire in fretta sembra una virtù, finché non si reagisce al rumore. Prima di cambiare strada conviene
chiedersi quante prove servono, e quanto costa sbagliarsi in ciascuna direzione.

Finora tutti parlavano con lo stesso Edge. Ma chi viaggia cambia città, e il suo Edge cambia con lui. Nel [prossimo capitolo]({{< relref "post/opensase-dove-sei" >}})
due server sono convinti di avere lo stesso portatile.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
