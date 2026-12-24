---
title: "Il service chaining in NFV"
description: "Panoramica sul service chaining nella Network Function Virtualization (NFV), i componenti ETSI, i meccanismi di inoltro e le sfide operative."
slug: "service-chaining-in-nfv"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - Service Chaining
    - NFV
    - ETSI NFV
image: "cover.png"
---

## Introduzione al service chaining

Il service chaining è un meccanismo fondamentale della Network Function Virtualization (NFV). Consiste nell'instradare il traffico attraverso una sequenza ordinata di Virtualized Network Functions (VNF) per comporre un servizio di rete, ad esempio facendo passare i pacchetti attraverso un firewall, un IDS e un load balancer.

## Tipi di service chain

Le service chain si dividono in due categorie principali:

*   **Service chain statiche:** percorsi predefiniti che non cambiano, adatti a servizi con requisiti stabili.
*   **Service chain dinamiche:** percorsi creati su richiesta e modificabili nel tempo per rispondere a requisiti variabili.

## Componenti principali del service chaining

Nell'architettura ETSI NFV, il service chaining si basa su tre elementi principali:

*   **Network Service Descriptor (NSD):** un template che descrive un servizio di rete, indicando le VNF coinvolte, l'ordine in cui vanno concatenate e le policy da applicare.
*   **VNF Forwarding Graph (VNFFG):** un grafo che rappresenta il flusso del traffico nella catena, dove i nodi corrispondono alle VNF e i collegamenti alle connessioni tra una VNF e l'altra.
*   **NFV Orchestrator (NFVO):** il componente incaricato di orchestrare la service chain, istanziare le VNF, costruire il VNFFG e coordinare l'instradamento del traffico.

## Meccanismi di service chaining

Per instradare il traffico lungo una service chain si possono usare diversi meccanismi di forwarding:

*   **Policy-Based Routing (PBR):** instrada il traffico in base a policy definite su campi come indirizzi IP sorgente e destinazione, porte TCP/UDP o protocolli applicativi.
*   **Software-Defined Networking (SDN):** programma direttamente il forwarding plane dei dispositivi di rete per imporre il percorso della catena.
*   **Network Service Header (NSH):** definito nella RFC 8300 (2018), è un header di incapsulamento aggiunto ai pacchetti che attraversano una service chain. Trasporta metadati tra cui un service path identifier e un service index.

## Sfide del service chaining

La gestione operativa delle service chain presenta diverse criticità:

*   **Interoperabilità:** i componenti dello stack NFV devono integrarsi correttamente, in particolare sulle interfacce tra NFVO, VNFM e VIM.
*   **Complessità:** gestire catene composte da più VNF richiede strumenti dedicati di automazione e orchestrazione.
*   **Prestazioni:** le catene devono rispettare i requisiti delle applicazioni in termini di latenza, jitter e perdita di pacchetti.
*   **Sicurezza:** occorre proteggere sia le comunicazioni tra i componenti dell'architettura NFV sia le singole VNF.

## Conclusione

Il service chaining permette di comporre servizi di rete instradando i pacchetti attraverso sequenze di VNF grazie ai descrittori ETSI NFV e a meccanismi come PBR, SDN o NSH. Portare queste catene in produzione in modo affidabile richiede di gestire interoperabilità, automazione, prestazioni e sicurezza su tutti i livelli dello stack.
