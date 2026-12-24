---
title: "MPLS L2VPN: VPWS e VPLS"
description: "Come funzionano i servizi VPN Layer 2 su una rete MPLS: VPWS, VPLS, pseudowire e il passaggio a EVPN."
slug: "mpls-l2vpn"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - MPLS L2VPN
    - MPLS
    - VPN
    - VPLS
    - VPWS
image: "cover.png"
---

## Introduzione a MPLS L2VPN

Multiprotocol Label Switching (MPLS) Layer 2 Virtual Private Network (L2VPN) è una tecnologia con cui i service provider offrono ai clienti servizi VPN Layer 2 su una rete MPLS.

## Tipi di MPLS L2VPN

Esistono due tipi principali di MPLS L2VPN:

*   **Virtual Private Wire Service (VPWS):** servizio punto-punto. Collega due sedi del cliente come se fossero unite da un circuito Layer 2 dedicato.
*   **Virtual Private LAN Service (VPLS):** servizio multipunto-multipunto. Collega più sedi del cliente come se fossero tutte sulla stessa LAN Ethernet.

EVPN (RFC 7432) sta sostituendo VPLS, perché apprende i MAC address tramite BGP.

## Architettura e funzionamento di VPWS

L'architettura VPWS ha tre componenti:

*   **Customer Edge (CE):** il dispositivo nella sede del cliente, router o switch, collegato al router provider edge (PE).
*   **Router Provider Edge (PE):** il router al bordo della rete del provider, collegato al CE e ai router provider (P).
*   **Router Provider (P):** un router nel core della rete del provider, che inoltra il traffico tra i router PE.

VPWS crea uno pseudowire tra due router PE. Uno pseudowire è una connessione virtuale che emula un cavo fisico e trasporta il traffico Layer 2 del cliente tra le due sedi.

## Architettura e funzionamento di VPLS

VPLS usa gli stessi componenti di VPWS, ma i router PE sono in full mesh: ogni PE ha uno pseudowire verso ciascun altro PE dell'istanza VPLS.

Ogni router PE ha una virtual switching instance (VSI), uno switch virtuale che inoltra il traffico Layer 2 del cliente tra le sedi.

Quando un PE riceve un frame Layer 2 da un CE, cerca il MAC address di destinazione nella VSI. Se l'indirizzo è noto, il PE inoltra il frame sullo pseudowire corrispondente. Se non lo è, il PE esegue il flooding del frame verso tutti gli altri PE dell'istanza VPLS.

Per evitare loop, VPLS usa lo split horizon tra gli pseudowire: un frame ricevuto da uno pseudowire non viene inoltrato su un altro pseudowire. È il full mesh a renderlo possibile, perché ogni PE riceve già il frame direttamente dal primo.

## Vantaggi di MPLS L2VPN

MPLS L2VPN offre:

*   **Scalabilità:** la stessa rete MPLS può servire molti clienti e molte sedi.
*   **Flessibilità:** supporta servizi Layer 2 sia punto-punto sia multipunto.
*   **Isolamento:** il traffico di ogni cliente resta separato da quello degli altri. Isolamento non significa cifratura: le VPN MPLS non cifrano, quindi i dati riservati vanno cifrati a parte.
*   **Quality of Service (QoS):** il provider può applicare la QoS al traffico dei diversi clienti.

## Conclusione

VPWS collega due sedi con uno pseudowire, mentre VPLS estende una LAN Ethernet su più sedi. Per i servizi multipunto EVPN sta prendendo il posto di VPLS. In tutti i casi i clienti sono isolati tra loro, ma il loro traffico non è cifrato.
