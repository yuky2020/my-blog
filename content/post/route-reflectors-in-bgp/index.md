---
title: "I route reflector in BGP in dettaglio"
description: "Come funzionano i route reflector BGP, come evitano i loop e a cosa fare attenzione quando si scala una rete iBGP."
slug: "route-reflectors-in-bgp"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - BGP
    - Route Reflectors
    - iBGP
image: "cover.png"
---

## Introduzione ai route reflector

Il Border Gateway Protocol (BGP) scambia informazioni di routing tra autonomous system (AS) su internet. Si chiama eBGP quando è usato tra AS diversi e iBGP quando è usato all'interno di un AS.

La regola di split-horizon di iBGP stabilisce che un router non annuncia a un peer iBGP una rotta appresa da un altro peer iBGP. Questo evita i loop di routing all'interno dell'AS, ma obbliga anche tutti i router iBGP a essere in full mesh. In un AS grande il numero di sessioni iBGP diventa molto elevato.

I route reflector risolvono questo problema. Un route reflector è un router BGP autorizzato ad annunciare a un peer iBGP le rotte apprese da un altro, quindi il full mesh non serve più.

## Come funzionano i route reflector

I route reflector dividono un AS in cluster. Ogni cluster ha almeno un route reflector, e gli altri router iBGP del cluster sono i suoi client. I client devono avere una sessione solo con il route reflector, non tra di loro.

Le regole di riflessione dipendono dalla provenienza della rotta:

*   Una rotta ricevuta da un client viene riflessa agli altri client e ai peer iBGP non client.
*   Una rotta ricevuta da un peer iBGP non client viene riflessa solo ai client.

I peer non client, compresi gli altri route reflector, devono comunque restare in full mesh tra di loro.

## Gli attributi dei route reflector

I route reflector usano due attributi BGP per evitare i loop di routing:

*   **ORIGINATOR_ID:** il router ID del router che ha originato la rotta nell'AS locale. Un router ignora una rotta che riporta il proprio ORIGINATOR_ID.
*   **CLUSTER_LIST:** l'elenco dei cluster ID attraversati dalla rotta. Un route reflector scarta una rotta che contiene il proprio cluster ID nella CLUSTER_LIST.

## Configurare i route reflector

Su Cisco IOS un route reflector si configura con il comando `neighbor route-reflector-client`:

```
router bgp 65000
 neighbor 10.0.0.1 remote-as 65000
 neighbor 10.0.0.1 route-reflector-client
```

In questo modo il router locale diventa route reflector per il neighbor 10.0.0.1. Sul client non serve nessuna configurazione particolare.

## Vantaggi dei route reflector

I route reflector offrono diversi vantaggi:

*   **Scalabilità:** il numero di sessioni iBGP non cresce più come in un full mesh.
*   **Semplicità:** per aggiungere un router basta configurare le sessioni verso i route reflector.
*   **Flessibilità:** i cluster possono seguire la struttura fisica o logica della rete.

C'è anche un costo. Un reflector annuncia solo il proprio best path, quindi i client possono ritrovarsi con un'uscita peggiore di quella che avrebbero scelto con un full mesh. L'estensione ADD-PATH aiuta, perché permette di annunciare più di un path. Inoltre un solo reflector è un single point of failure: per la ridondanza ne servono almeno due.

## Conclusione

I route reflector eliminano il full mesh iBGP e rendono gestibili le reti iBGP di grandi dimensioni. Conviene prevederne almeno due e verificare che i client vedano ancora le uscite di cui hanno bisogno.
