---
title: "RSVP-TE in dettaglio"
description: "Come il Resource Reservation Protocol - Traffic Engineering (RSVP-TE) segnala i Label Switched Path in una rete MPLS."
slug: "rsvp-te"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - RSVP-TE
    - MPLS
    - Traffic Engineering
image: "cover.png"
---

## Introduzione a RSVP-TE

Resource Reservation Protocol - Traffic Engineering (RSVP-TE) è un protocollo di segnalazione per il traffic engineering MPLS. Estende il protocollo RSVP originale per creare e mantenere Label Switched Path (LSP) in una rete MPLS.

## Architettura di RSVP-TE

I ruoli dei router coinvolti sono tre:

*   **Ingress Label Edge Router (LER):** il router all'inizio di un LSP. Calcola il percorso e avvia la creazione dell'LSP.
*   **Egress Label Edge Router (LER):** il router alla fine di un LSP, dove l'LSP termina.
*   **Label Switching Router (LSR):** un router intermedio di un LSP. Inoltra il traffico in base alle label MPLS.

## Componenti principali di RSVP-TE

I componenti principali di RSVP-TE sono:

*   **Messaggio Path:** inviato dall'ingress LER verso l'egress LER per richiedere la creazione di un LSP. Trasporta oggetti come l'indirizzo di destinazione, i requisiti di banda e il percorso da seguire.
*   **Messaggio Resv:** inviato in senso inverso dall'egress LER verso l'ingress LER, hop by hop, per riservare le risorse. Trasporta la label assegnata da ciascun hop e la banda riservata.
*   **Label Switched Path (LSP):** un percorso unidirezionale attraverso la rete MPLS. Il traffico nella direzione opposta richiede un secondo LSP. Le label sono assegnate hop by hop, quindi cambiano lungo il percorso e un LSP non è identificato da una singola label.

RSVP mantiene un soft state: i messaggi Path e Resv vengono rinnovati periodicamente, e una prenotazione non più rinnovata scade.

## Come funziona RSVP-TE

Prima di qualsiasi segnalazione, l'ingress LER calcola il percorso con CSPF (Constrained Shortest Path First), usando i dati di traffic engineering distribuiti da IS-IS o OSPF. Poi l'LSP viene creato così:

1.  L'ingress LER invia un messaggio Path verso l'egress LER.
2.  Il messaggio Path viene inoltrato dagli LSR lungo il percorso fino all'egress LER.
3.  Ogni LSR lungo il percorso esamina il messaggio Path. Molti router controllano già qui se la banda è disponibile.
4.  Se il controllo riesce, l'LSR inoltra il messaggio Path al next hop.
5.  Se fallisce, l'LSR invia un messaggio PathErr all'ingress LER.
6.  Quando l'egress LER riceve il messaggio Path, risponde con un messaggio Resv.
7.  Il messaggio Resv risale hop by hop lo stesso percorso fino all'ingress LER.
8.  Ogni LSR esegue l'admission control vero e proprio, riserva le risorse per l'LSP e inserisce nel messaggio Resv la label che il vicino upstream dovrà usare.
9.  Quando l'ingress LER riceve il messaggio Resv, l'LSP è stabilito.

## Vantaggi di RSVP-TE

RSVP-TE offre diversi vantaggi:

*   **Traffic engineering:** il traffico può essere deviato dai link congestionati, e si può riservare banda per tipi di traffico diversi.
*   **Fast Reroute (FRR):** un LSP può essere reinstradato rapidamente in caso di guasto di un link o di un nodo.
*   **Constraint-based routing:** un LSP può seguire un percorso che rispetta vincoli come banda o latenza, invece del semplice percorso più breve. L'ingress calcola il percorso e RSVP-TE lo segnala.

## Conclusione

RSVP-TE crea LSP lungo percorsi calcolati, con prenotazione della banda e fast reroute. Il prezzo è uno stato per ogni LSP, rinnovato periodicamente, su tutti i router del percorso. Oggi molti operatori preferiscono Segment Routing per le reti nuove, ma RSVP-TE resta utile da conoscere per chi gestisce una rete MPLS.
