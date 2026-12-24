---
title: "Il controller SDN OpenDaylight in dettaglio"
description: "Un'analisi tecnica del controller SDN OpenDaylight, una piattaforma open source modulare per la network automation."
slug: "opendaylight-sdn-controller"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - OpenDaylight
    - SDN
    - SDN Controller
image: "cover.png"
---

## Introduzione a OpenDaylight

OpenDaylight è un controller SDN open source e un progetto della Linux Foundation. È una piattaforma modulare ed estensibile per la network automation, e può gestire apparati di rete sia fisici sia virtuali.

## Architettura di OpenDaylight

L'architettura è costruita attorno al Model-Driven Service Abstraction Layer (MD-SAL), un middleware incentrato sui dati. I componenti non si chiamano direttamente tra loro: comunicano attraverso dati e servizi descritti da modelli comuni.

Le parti principali sono:

*   **L'MD-SAL:** il cuore del controller. Fornisce a tutti gli altri componenti il modello dati comune, scritto in YANG.
*   **I plugin southbound:** comunicano con gli apparati di rete, ciascuno tramite un protocollo specifico, e nascondono i dettagli del protocollo al resto del controller.
*   **RESTCONF (northbound):** l'interfaccia che le applicazioni esterne usano per leggere e modificare via HTTP i dati dell'MD-SAL.
*   **Il livello applicativo:** dove girano le applicazioni di rete, ad esempio per la virtualizzazione di rete, la sicurezza e il traffic engineering.

## Il Model-Driven Service Abstraction Layer (MD-SAL)

L'MD-SAL si basa su YANG, un linguaggio standard per modellare dati di configurazione e di stato.

Fornisce due data store principali:

*   **Il Configuration Data Store:** contiene lo stato desiderato della rete, quello che il controller cerca di raggiungere.
*   **L'Operational Data Store:** contiene lo stato effettivo della rete, come riportato dagli apparati.

L'MD-SAL fornisce anche un servizio di notifica, così i componenti possono essere avvisati quando i dati cambiano.

## I plugin southbound

Ogni plugin southbound comunica con un particolare tipo di apparato di rete e lo presenta all'MD-SAL tramite modelli YANG. In questo modo il controller può gestire apparati diversi in maniera coerente.

Tra i plugin supportati ci sono:

*   **OpenFlow:** gestisce gli switch che supportano OpenFlow.
*   **NETCONF:** gestisce gli apparati che supportano il protocollo NETCONF.
*   **OVSDB:** gestisce i database di Open vSwitch.

## Il Service Abstraction Layer (SAL)

Le descrizioni più vecchie di OpenDaylight citano un Service Abstraction Layer separato, con una propria API. Era il SAL API-driven (AD-SAL), rimosso anni fa. Il suo posto è stato preso dall'MD-SAL, e i servizi comuni sono ora espressi come modelli e dati YANG.

Le funzioni di solito associate a questo livello sono:

*   **Topologia:** una mappa della rete, tenuta aggiornata dai componenti che la rilevano.
*   **Inventario:** l'elenco degli apparati noti al controller.
*   **Policy:** le regole da applicare sulla rete, gestite da applicazioni che girano sopra l'MD-SAL.

## Conclusione

OpenDaylight si capisce meglio partendo dall'MD-SAL: i modelli YANG al centro, i plugin southbound verso gli apparati e RESTCONF verso le applicazioni. Chi legge vecchia documentazione dovrebbe controllare se fa ancora riferimento all'AD-SAL, che non esiste più.
