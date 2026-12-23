---
title: "Dentro OpenSASE: la serie"
description: "Come si costruisce un SASE open source: scelte, vicoli ciechi e bug veri, raccontati da dentro il progetto. Mappa dei capitoli e ordine di lettura."
slug: "opensase-la-serie"
date: 2026-12-23T12:00:00+01:00
lastmod: 2026-12-23T12:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - OpenSASE
    - Zero Trust
    - Network Security
keywords:
    - OpenSASE
    - SASE open source
    - ZTNA
    - WireGuard post-quantum
image: "cover.png"
toc: true
links:
  - title: "OpenSASE su GitHub"
    description: "Il codice, con licenza Apache-2.0."
    website: https://github.com/yuky2020/opensase
  - title: "Documentazione di OpenSASE"
    description: "Guide, architettura e decisioni di progetto."
    website: https://yuky2020.github.io/opensase/
---

## Perché questa serie

La documentazione di un progetto racconta com'è fatto oggi. Quasi mai racconta il bug che ha
costretto a rifare un pezzo, o l'opzione migliore sulla carta che è stata scartata.

[OpenSASE](https://github.com/yuky2020/opensase) è il mio progetto open source: collega persone,
sedi e server a Internet e alle applicazioni interne, applicando le stesse regole ovunque. Oggi è
uscita la versione 1.1.0. In questa serie apro il cofano, un problema alla volta. Per usarlo c'è già
la [guida introduttiva](https://yuky2020.github.io/opensase/getting-started/).

Se il termine SASE vi è nuovo, partite da [SASE]({{< relref "post/sase" >}}) e da
[ZTNA: l'accesso oltre la VPN]({{< relref "post/ztna-oltre-la-vpn" >}}).

## I pezzi in gioco

```mermaid
flowchart LR
    D["Client<br/>sul dispositivo"] == "tunnel cifrato" ==> E["Edge<br/>applica le regole"]
    E ==> I(("Internet"))
    C["Connector<br/>vicino all'app"] == "connessione in uscita" ==> E
    C ==> A[("App interna")]
    CP["Control Plane<br/>utenti, chiavi, regole"] -. "regole firmate" .-> D
    CP -. "regole firmate" .-> E
    style E fill:#fde2e4,stroke:#e63946
```

- Il **Client** porta il traffico del dispositivo nel tunnel.
- L'**Edge** termina i tunnel e decide che cosa passa.
- Il **Connector** sta accanto alle applicazioni interne e chiama l'Edge. Così non serve aprire
  porte in ingresso.
- Il **Control Plane** gestisce identità, certificati e regole. Il traffico degli utenti non ci passa.

Un **tenant** è un'organizzazione ospitata sull'installazione, con utenti, regole e chiavi proprie.

## I capitoli

- 01 — [WireGuard post-quantum senza toccare WireGuard]({{< relref "post/opensase-wireguard-post-quantum" >}})
- 02 — [Il certificato rubato che si rinnovava da solo]({{< relref "post/opensase-certificato-rubato" >}})
- 03 — [Quando l'hotel blocca UDP: WireGuard dentro TLS sulla 443]({{< relref "post/opensase-wireguard-tls-443" >}})
- 04 — [Kill switch: i secondi in cui il tunnel non c'è]({{< relref "post/opensase-kill-switch" >}})
- 05 — [Pubblicare un'app interna senza aprire una porta]({{< relref "post/opensase-connector-ztna" >}})
- 06 — [Un amministratore, la rete di qualcun altro: i confini tra tenant]({{< relref "post/opensase-confini-tenant" >}})
- 07 — [Leggere il nome del sito senza decifrare, e cosa cambia con ECH]({{< relref "post/opensase-sni-ech" >}})
- 08 — [Cercare un IBAN dentro un PDF]({{< relref "post/opensase-dlp-pdf" >}})
- 09 — [Un browser che gira altrove: l'isolamento a pixel]({{< relref "post/opensase-browser-isolato" >}})
- 10 — [Un registro che si accorge se lo modificate]({{< relref "post/opensase-audit-concatenato" >}})
- 11 — [La 1.0.0 che funzionava solo da root: storie di release]({{< relref "post/opensase-solo-da-root" >}})
- 12 — [Il segreto cifrato che era ancora sul disco]({{< relref "post/opensase-segreti-sul-disco" >}})
- 13 — [Cinque tentativi, duecento risposte: la corsa contro il lockout]({{< relref "post/opensase-corsa-lockout" >}})

Il primo giro finisce qui, ma il progetto va avanti. Se un tema vi interessa, scrivetelo nei commenti.

## Cosa aspettarsi

Ogni capitolo parte da un problema concreto, mostra le alternative e arriva al codice. I laboratori
isolano l'idea in poche righe, quindi si provano senza installare OpenSASE.

Due avvertenze:

- **Sono di parte.** Il progetto è mio. Per questo ogni capitolo dice anche che cosa la soluzione
  *non* copre, e rimanda a fonti che potete controllare.
- **Manca una revisione esterna della parte post-quantum.** Test e fuzzing ci sono, ma nessuno al di
  fuori del progetto ha ancora esaminato la gestione delle sessioni e delle chiavi. La richiesta è
  aperta nella [issue #117](https://github.com/yuky2020/opensase/issues/117), e ogni aiuto è gradito.

Si comincia dal tunnel: come renderlo resistente a un computer quantistico senza modificare una riga
di WireGuard.
