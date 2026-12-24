---
title: "Il controller SDN ONOS in dettaglio"
description: "Un'analisi tecnica del controller SDN ONOS, una piattaforma open source distribuita che oggi conviene studiare più che adottare."
slug: "onos-sdn-controller"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - ONOS
    - SDN
    - SDN Controller
image: "cover.png"
---

## Introduzione a ONOS

ONOS (Open Network Operating System) è un controller SDN open source pensato per le reti dei service provider, con alta disponibilità, scalabilità e prestazioni come obiettivi. È stato sviluppato sotto la Open Networking Foundation (ONF), confluita nella Linux Foundation alla fine del 2023.

Lo sviluppo di ONOS è rallentato molto. Oggi è un progetto da studiare, perché il suo design distribuito è istruttivo, e non una prima scelta per una rete nuova.

## Architettura di ONOS

ONOS è un sistema distribuito: più istanze del controller girano su server separati e lavorano insieme come cluster. Aggiungere istanze aumenta la capacità del controller.

L'architettura è anche modulare. Le parti più importanti sono:

*   **Il core:** fornisce i servizi di base necessari a tutti gli altri sottosistemi.
*   **L'interfaccia southbound:** comunica con gli apparati di rete. ONOS supporta diversi protocolli southbound, tra cui OpenFlow, NETCONF e OVSDB.
*   **L'interfaccia northbound:** espone le funzionalità del controller alle applicazioni. ONOS fornisce una API RESTful per gestire il controller e la rete.
*   **Il livello applicativo:** dove girano le applicazioni di rete, ad esempio per la virtualizzazione di rete, la sicurezza e il traffic engineering.

## Alta disponibilità

ONOS replica le strutture dati importanti su più server. Se un server si guasta, un'altra istanza può prendere in carico gli apparati che gestiva.

Le tecniche principali sono:

*   **Leader election:** la mastership viene eletta per singolo apparato. Per ogni apparato un'istanza è il master e altre possono essere in standby, quindi istanze diverse sono master di apparati diversi. Non esiste un unico master per l'intero controller.
*   **Replica dei dati:** le strutture dati importanti sono copiate su più server.
*   **Rilevamento dei guasti:** il cluster rileva quando un server si è guastato, così la mastership può passare a un'altra istanza.

## Scalabilità

ONOS scala orizzontalmente dividendo dati e lavoro tra i server del cluster. Usa:

*   **Data store distribuito:** lo stato è mantenuto dal cluster e non da un singolo server.
*   **Comunicazione asincrona:** le istanze si scambiano dati senza bloccarsi in attesa di una risposta.
*   **Bilanciamento del carico:** il carico è distribuito tra i server, ad esempio ripartendo la mastership degli apparati.

## Prestazioni

Per le prestazioni ONOS si basa su:

*   **Data store in memoria:** le strutture dati importanti sono tenute in memoria.
*   **Comunicazione asincrona:** le operazioni non si bloccano in attesa che altre finiscano.
*   **Multi-threading:** il controller usa più core della CPU.

## Conclusione

ONOS mostra come un controller SDN possa essere distribuito su più server, con la mastership eletta apparato per apparato e lo stato replicato. Resta un buon progetto da studiare. Per una rete nuova, il rallentamento dello sviluppo è un motivo per valutare prima altre opzioni.
