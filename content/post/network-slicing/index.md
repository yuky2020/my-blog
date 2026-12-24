---
title: "Una rete, molti servizi: introduzione al network slicing"
description: "Come il network slicing permette di creare più reti virtuali sopra un'unica rete fisica."
slug: "network-slicing"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - Network Slicing
    - 5G
    - Network Virtualization
image: "cover.png"
---

## Il problema di una rete uguale per tutti

Le reti tradizionali sono progettate per servire ogni tipo di applicazione allo stesso modo. È un problema per le applicazioni con requisiti specifici, come bassa latenza o banda elevata.

## Che cos'è il network slicing?

Il network slicing crea più reti virtuali sopra un'unica rete fisica. Ogni rete virtuale, o slice, può essere personalizzata per le esigenze di una particolare applicazione. Lo slicing è definito dal 3GPP per il 5G e richiede il core 5G standalone.

## Come funziona il network slicing?

Il network slicing combina diverse tecnologie:

*   **Software-Defined Networking (SDN):** serve a creare e gestire le reti virtuali.
*   **Network Functions Virtualization (NFV):** serve a virtualizzare le funzioni di rete, come firewall e load balancer.
*   **Orchestrazione:** serve ad automatizzare la creazione e la gestione delle slice.

## Vantaggi del network slicing

*   **Prestazioni migliori:** a un'applicazione si possono assegnare le risorse specifiche di cui ha bisogno.
*   **Maggiore agilità:** si possono creare nuove slice senza costruire una nuova rete fisica.
*   **Costi ridotti:** più applicazioni condividono un'unica rete fisica.
*   **Più sicurezza:** il traffico di applicazioni diverse è isolato. L'isolamento è logico, perché le slice girano su hardware condiviso.

## Conclusione

Il network slicing permette a un'unica rete fisica di offrire servizi con requisiti diversi. Dipende dal core 5G standalone e il suo isolamento è logico, non fisico: conviene verificare entrambi i punti prima di farci affidamento.
