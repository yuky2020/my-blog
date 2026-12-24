---
title: "MPLS L3VPN in dettaglio"
description: "Un'analisi tecnica di MPLS L3VPN, la tecnologia che fornisce servizi VPN di livello 3 su una rete MPLS."
slug: "mpls-l3vpn"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - MPLS L3VPN
    - MPLS
    - VPN
    - BGP
image: "cover.png"
---

## Introduzione a MPLS L3VPN

Una Layer 3 Virtual Private Network (L3VPN) su Multiprotocol Label Switching (MPLS) permette a un service provider di collegare le sedi di molti clienti su un'unica rete MPLS condivisa, tenendo separato il routing di ciascun cliente.

## Architettura di MPLS L3VPN

L'architettura prevede tre tipi di router:

*   **Customer Edge (CE) Router:** si trova nella sede del cliente ed è collegato al router provider edge (PE).
*   **Provider Edge (PE) Router:** si trova al bordo della rete del service provider ed è collegato ai router CE e ai router provider (P).
*   **Provider (P) Router:** si trova nel core della rete del service provider. Inoltra il traffico tra i router PE.

## Componenti principali di MPLS L3VPN

*   **VRF (Virtual Routing and Forwarding):** una tabella di routing virtuale sul router PE che tiene isolate le informazioni di routing. Una VRF si definisce per sede o per gruppo di connessioni, non necessariamente una per cliente.
*   **Route Distinguisher (RD):** un valore anteposto alle rotte del cliente per creare rotte VPNv4 univoche, così che due clienti possano usare gli stessi prefissi.
*   **Route Target (RT):** una extended community BGP che controlla l'importazione e l'esportazione delle rotte tra le VRF.
*   **MP-BGP (Multiprotocol BGP):** un'estensione di BGP che trasporta informazioni di routing per più address family, come IPv4, IPv6 e VPNv4.

## Come funziona MPLS L3VPN

Le rotte vengono distribuite in quest'ordine:

1.  Il router CE annuncia le proprie rotte al router PE.
2.  Il router PE installa le rotte nella VRF associata a quella connessione.
3.  Il router PE aggiunge un route distinguisher alle rotte per creare rotte VPNv4 univoche.
4.  Il router PE annuncia le rotte VPNv4, con i relativi route target e una label VPN, agli altri router PE tramite MP-BGP.
5.  Gli altri router PE importano le rotte VPNv4 nelle VRF i cui route target di importazione corrispondono.
6.  Gli altri router PE annunciano le rotte ai propri router CE.

Quando un cliente invia traffico verso un'altra sede, il pacchetto viene inoltrato così:

1.  Il router CE inoltra il pacchetto al router PE.
2.  Il router PE di ingresso cerca la destinazione nella VRF per trovare il next hop.
3.  Il router PE di ingresso aggiunge due label MPLS e inoltra il pacchetto al router P successivo. La label esterna (di trasporto) porta il pacchetto al PE di uscita; quella interna (VPN) seleziona la VRF o l'uscita su quel PE.
4.  I router P inoltrano il pacchetto guardando solo la label esterna. Spesso è il penultimo router P a rimuoverla (Penultimate Hop Popping, PHP).
5.  Il router PE di uscita legge e rimuove la label VPN, poi inoltra il pacchetto al router CE.

## Vantaggi di MPLS L3VPN

*   **Scalabilità:** i router P non devono conoscere le rotte dei clienti, quindi lo stesso core può servire molti clienti e molte sedi.
*   **Flessibilità:** combinando i route target si possono costruire topologie VPN diverse.
*   **Isolamento:** le rotte e il traffico di ogni cliente restano separati da quelli degli altri. Isolamento però non significa cifratura: le VPN MPLS non cifrano il traffico. Se serve riservatezza, la cifratura va aggiunta sopra.
*   **Quality of Service (QoS):** il traffico può essere trattato in modo diverso a seconda della classe.

## Conclusione

MPLS L3VPN separa i clienti con le VRF, distribuisce le loro rotte con MP-BGP e trasporta i pacchetti con due label. Offre isolamento su una rete condivisa, ma non cifratura.
