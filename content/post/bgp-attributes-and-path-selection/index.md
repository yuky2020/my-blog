---
title: "Attributi BGP e selezione del percorso"
description: "Panoramica tecnica sugli attributi BGP e sull'algoritmo di selezione del best path."
slug: "bgp-attributes-and-path-selection"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - BGP
    - BGP Attributes
    - BGP Path Selection
image: "cover.png"
---

## Introduzione agli attributi BGP e alla selezione del percorso

Il Border Gateway Protocol (BGP) scambia informazioni di routing tra autonomous system (AS) su Internet. Come protocollo path-vector, BGP associa a ogni rotta una serie di attributi che descrivono il percorso verso la destinazione e li utilizza per scegliere il percorso migliore.

## Attributi BGP

Gli attributi BGP si dividono in due categorie principali, ciascuna suddivisa in due sottocategorie:

*   **Attributi well-known:** devono essere riconosciuti da tutte le implementazioni BGP. Si dividono in **mandatory** e **discretionary**.
*   **Attributi optional:** non devono necessariamente essere riconosciuti da tutte le implementazioni BGP. Si dividono in **transitive** e **non-transitive**.

Tra gli attributi BGP principali figurano:

*   **AS_PATH:** elenco degli AS attraversati da una rotta, utilizzato per prevenire loop di routing.
*   **NEXT_HOP:** indirizzo IP del router next hop per raggiungere la destinazione.
*   **LOCAL_PREF:** valore usato all'interno di un AS per preferire un percorso di uscita rispetto a un altro.
*   **MED (Multi-Exit Discriminator):** suggerimento inviato a un AS vicino per indicare il punto di ingresso preferito. Vince il valore più basso e, per impostazione predefinita, il MED viene confrontato solo tra rotte ricevute dallo stesso AS vicino.
*   **COMMUNITY:** etichetta usata per raggruppare rotte e applicare policy comuni.

## Il processo di selezione del percorso BGP

Quando esistono più rotte verso lo stesso prefisso, BGP confronta gli attributi in sequenza fino a individuare un unico best path. I passi seguenti seguono l'ordine usato da Cisco, dove WEIGHT è locale al router e specifico di Cisco; altri vendor ordinano alcuni passaggi in modo leggermente diverso.

1.  **WEIGHT più alto:** attributo locale al singolo router e specifico di Cisco; preferisce la rotta con peso maggiore.
2.  **LOCAL_PREF più alto:** preferisce la rotta con local preference più elevata all'interno dell'AS.
3.  **Percorso originato localmente:** preferisce le rotte originate dal router locale.
4.  **AS_PATH più corto:** preferisce il percorso che attraversa il minor numero di AS.
5.  **ORIGIN più basso:** indica come la rotta è entrata in BGP (IGP, EGP o INCOMPLETE).
6.  **MED più basso:** preferisce il valore MED inferiore come suggerimento del neighbor; di default viene confrontato solo tra rotte provenienti dallo stesso AS vicino.
7.  **eBGP su iBGP:** preferisce le rotte apprese via eBGP (tra AS) rispetto a quelle apprese via iBGP (interno all'AS).
8.  **Metrica IGP più bassa verso il next hop BGP:** preferisce il percorso con il costo IGP (Interior Gateway Protocol) minore per raggiungere il next hop.
9.  **Rotta eBGP più vecchia:** preferisce il percorso eBGP più stabile per limitare il route flapping.
10. **Router ID più basso:** usa l'identificativo univoco del router che annuncia la rotta come tie-breaker.
11. **Cluster list più corta:** preferisce la rotta che ha attraversato meno route reflector.
12. **Indirizzo del neighbor più basso:** risolve l'eventuale parità residua confrontando l'indirizzo IP del neighbor BGP che ha annunciato la rotta.

## Conclusione

BGP usa attributi well-known e optional per descrivere la raggiungibilità e applicare policy di routing. Conoscere come questi attributi entrano nell'algoritmo di selezione permette di prevedere e verificare con precisione il percorso del traffico in una rete BGP.
