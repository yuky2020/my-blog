---
title: "BGP Communities"
description: "Panoramica tecnica su tipi di BGP community, valori well-known, casi d'uso e configurazione su Cisco IOS."
slug: "bgp-communities"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - BGP
    - BGP Communities
image: "cover.png"
---

## Introduzione alle BGP Communities

L'attributo BGP community è un attributo optional transitive usato per etichettare e raggruppare rotte BGP, così da applicare loro policy di routing comuni. Essendo transitive, le community possono essere propagate da un AS all'altro.

## Tipi di BGP Communities

Esistono tre tipi principali di BGP community:

*   **Standard Communities:** valori a 32 bit divisi in due parti da 16 bit, in genere il numero di AS che origina la community seguito da un valore definito dall'AS stesso.
*   **Extended Communities:** valori a 64 bit che trasportano informazioni aggiuntive come l'origine della rotta, il tipo di rotta e l'appartenenza a una VPN tramite route target.
*   **Large Communities (RFC 8092):** valori a 96 bit composti da tre campi da 32 bit, necessari per supportare i numeri di AS a 32 bit.

## BGP Communities Well-Known

Alcune BGP community well-known hanno un significato standardizzato:

*   **NO_EXPORT:** indica al router BGP di non annunciare la rotta al di fuori dell'AS (o della confederation).
*   **NO_ADVERTISE:** indica al router BGP di non annunciare la rotta ad alcun peer BGP.
*   **NO_EXPORT_SUBCONFED:** (chiamata `local-AS` sui dispositivi Cisco) indica al router BGP di non annunciare la rotta al di fuori del sub-AS locale di una confederation.

## Come vengono usate le BGP Communities

Le BGP community vengono impiegate comunemente per:

*   **Filtraggio delle rotte:** accettare o scartare rotte in base alla presenza di determinati valori di community.
*   **Policy di routing:** applicare modifiche, ad esempio impostare `LOCAL_PREF`, a tutte le rotte che portano una certa community.
*   **VPN:** identificare l'appartenenza a una VPN nelle MPLS L3VPN tramite i route target, che sono extended community.

## Configurazione delle BGP Communities

Le BGP community vengono solitamente impostate tramite una route map, che seleziona le rotte e ne modifica gli attributi.

L'esempio seguente imposta la community `100:10` sulle rotte corrispondenti:

```
route-map SET_COMMUNITY permit 10
 set community 100:10
```

Su Cisco IOS, `set community` sostituisce eventuali community già presenti sulla rotta a meno che non si aggiunga la parola chiave `additive`. Inoltre, Cisco IOS invia le community a un peer solo se è configurato il comando `neighbor X send-community`.

## Conclusione

Le BGP community offrono un meccanismo flessibile per raggruppare rotte a fini di filtraggio, policy di traffico e gestione delle VPN. Standard, extended e large community coprono sia gli AS a 16 bit sia quelli a 32 bit, a patto che i peer siano configurati correttamente per scambiarle.
