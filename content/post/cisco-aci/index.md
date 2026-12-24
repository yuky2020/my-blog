---
title: "Cisco ACI (Application Centric Infrastructure)"
description: "Panoramica tecnica su architettura, componenti e automazione basata su policy di Cisco ACI per i data center."
slug: "cisco-aci"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - Cisco ACI
    - SDN
    - Data Center Networking
image: "cover.png"
---

## Introduzione a Cisco ACI

Cisco Application Centric Infrastructure (ACI) è un'architettura di automazione basata su policy per le reti di data center. Offre gestione centralizzata e Application Profile guidati da policy per configurare e gestire la fabric in modo uniforme.

## Architettura di Cisco ACI

Cisco ACI utilizza una topologia spine-leaf a due livelli composta da switch spine e switch leaf. I server si collegano agli switch leaf e ogni leaf si collega agli switch spine, senza collegamenti diretti tra leaf o tra spine.

Spine e leaf eseguono un overlay VXLAN su un underlay IS-IS, utilizzando COOP e MP-BGP. La fabric è gestita centralmente dall'Application Policy Infrastructure Controller (APIC), che si occupa di configurazione, distribuzione delle policy e monitoraggio. Poiché l'inoltro rimane sugli switch, se il cluster APIC va giù il traffico continua a fluire regolarmente.

## Componenti principali di Cisco ACI

I componenti chiave dell'architettura Cisco ACI sono:

*   **Application Policy Infrastructure Controller (APIC):** il cluster di controller centralizzato che funge da unico punto di gestione della fabric.
*   **Spine Switch:** il livello core della fabric, incaricato di inoltrare il traffico tra gli switch leaf.
*   **Leaf Switch:** il livello di accesso della fabric, a cui si collegano server e reti esterne.
*   **Application Profile:** contenitori logici che definiscono i requisiti di rete di un'applicazione raggruppando endpoint group (EPG), contract e policy.
*   **Endpoint Group (EPG):** insiemi di endpoint (server fisici, macchine virtuali o container) che condividono gli stessi requisiti di rete. Gli endpoint nello stesso EPG possono comunicare tra loro per impostazione predefinita.
*   **Contract:** regole che definiscono quali EPG possono comunicare e con quali protocolli. Per impostazione predefinita, gli EPG non possono comunicare tra loro senza un contract.

## Automazione basata su policy

Cisco ACI configura e gestisce la rete attraverso policy centralizzate. Le policy vengono definite sull'APIC e distribuite automaticamente agli switch della fabric, semplificando la gestione quotidiana e automatizzando le attività ripetitive.

## Approccio application-centric

Invece di configurare porte e VLAN apparato per apparato, ACI struttura la rete intorno ai requisiti delle applicazioni. Raggruppare i workload in EPG e collegarli tramite contract rende più coerenti il rilascio e le modifiche nel tempo.

## Vantaggi di Cisco ACI

I principali vantaggi operativi di Cisco ACI comprendono:

*   **Gestione semplificata:** un unico punto di controllo gestisce configurazione e monitoraggio dell'intera fabric.
*   **Maggiore agilità:** profili e contract riutilizzabili accelerano il rilascio di nuove applicazioni.
*   **Maggiore sicurezza:** la comunicazione tra EPG è bloccata di default e consentita solo tramite contract espliciti.
*   **Riduzione dei costi:** l'automazione tramite policy riduce gli interventi manuali ripetitivi.

## Conclusione

Cisco ACI combina una fabric spine-leaf VXLAN con una gestione centralizzata basata su policy tramite APIC. Organizzando i workload in Application Profile, EPG e contract espliciti, standardizza il provisioning del data center mantenendo il data plane indipendente dalla disponibilità del controller.
