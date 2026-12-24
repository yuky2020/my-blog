---
title: "Sicurezza BGP: RPKI"
description: "Panoramica tecnica sulla Resource Public Key Infrastructure (RPKI) e sul funzionamento della origin validation in BGP."
slug: "bgp-security-rpki"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Security
tags:
    - BGP Security
    - RPKI
    - BGP
image: "cover.png"
---

## Introduzione alla sicurezza BGP e a RPKI

Il Border Gateway Protocol (BGP) scambia informazioni di routing tra autonomous system (AS) su Internet, ma non integra verifiche crittografiche native. Di conseguenza, BGP è esposto a incidenti e attacchi come il BGP hijacking e i BGP route leak.

La Resource Public Key Infrastructure (RPKI) è un'infrastruttura a chiave pubblica progettata per verificare l'autenticità dell'origine degli annunci BGP. La RPKI origin validation blocca molti hijack BGP, ma non i route leak.

## Come funziona RPKI

RPKI costruisce una catena di fiducia a partire dai Regional Internet Registries (RIR), che assegnano indirizzi IP e numeri di AS. I RIR emettono certificati digitali ai titolari delle risorse, che li usano per firmare i Route Origin Authorizations (ROA). Un ROA è un oggetto firmato digitalmente che autorizza un determinato AS ad annunciare un prefisso fino a una lunghezza massima definita.

Il router BGP non verifica direttamente le firme dei ROA. A farlo è un validatore, che controlla le firme e fornisce al router un elenco di voci validate contenenti prefisso, lunghezza massima e AS di origine. Quando riceve un annuncio BGP, il router lo confronta con questo elenco e assegna uno di tre stati:

*   **Valid:** esiste una voce corrispondente che autorizza l'AS di origine e la lunghezza del prefisso annunciato non supera la lunghezza massima del ROA.
*   **Invalid:** esiste una voce che copre il prefisso, ma l'AS di origine non corrisponde oppure il prefisso annunciato è più specifico rispetto alla lunghezza massima del ROA.
*   **NotFound:** non esiste alcun ROA che copra il prefisso.

## Componenti di RPKI

L'architettura RPKI si compone di quattro elementi principali:

*   **Regional Internet Registries (RIR):** radice della catena di fiducia RPKI; emettono i certificati digitali per gli spazi IP e i numeri di AS assegnati.
*   **Certificate Authorities (CA):** entità che emettono i certificati digitali lungo la catena di fiducia.
*   **Relying Parties (RP):** i validatori (come Routinator o rpki-client), cioè i software che scaricano i repository RPKI, verificano le firme e passano ai router l'elenco validato di prefisso, lunghezza massima e AS di origine tramite il protocollo RTR.
*   **RPKI Cache:** copia locale dei dati validati prodotta dal RP e interrogata dai router per la validazione degli annunci BGP.

## Vantaggi di RPKI

RPKI porta diversi benefici concreti alla sicurezza del routing:

*   **Limita il BGP hijacking:** la origin validation scarta gli annunci provenienti da un AS non autorizzato. Un attaccante che falsifica l'AS di origine corretto nell'AS path riesce comunque a passare.
*   **Blocca molti errori operativi:** un prefisso digitato male o un'origine errata risultano *Invalid* e possono essere scartati. I route leak sono un caso diverso perché l'AS di origine resta corretto e la origin validation non li rileva; a questo problema rispondono i BGP roles (RFC 9234) e ASPA.
*   **Rafforza la sicurezza del routing su Internet:** una validazione diffusa rende più difficile alterare BGP tramite annunci di origine non autorizzati.

## Sfide di RPKI

Le principali difficoltà nell'adozione di RPKI riguardano:

*   **Diffusione:** molte grandi reti oggi scartano le rotte *Invalid*, ma la copertura resta incompleta perché la protezione dipende sia dal titolare del prefisso (creazione dei ROA) sia dalle reti lungo il percorso (validazione).
*   **Complessità:** gestire l'infrastruttura RPKI e mantenere aggiornati i ROA comporta overhead operativo.
*   **Rotte NotFound:** un prefisso non coperto da alcun ROA riceve stato *NotFound*. I router di norma lo accettano, lasciandolo privo di protezione contro gli hijack di origine.

## Conclusione

RPKI utilizza ROA firmati e validatori esterni ai router per classificare gli annunci BGP come Valid, Invalid o NotFound. La origin validation blocca molti hijack ed errori di configurazione, ma una protezione completa richiede un'adozione più ampia e meccanismi dedicati per i route leak.
