---
title: "L'evoluzione della WAN: introduzione a SD-WAN"
description: "Come il Software-Defined Wide Area Networking (SD-WAN) cambia il modo in cui le organizzazioni collegano le sedi periferiche al cloud."
slug: "sd-wan"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - SD-WAN
    - WAN
    - Networking
image: "cover.png"
---

## La WAN tradizionale

La Wide Area Network (WAN) tradizionale è stata progettata per collegare le sedi periferiche a un data center centrale, dove si trovavano tutte le applicazioni e i dati. Questo modello si adatta male alle applicazioni cloud e ai dispositivi mobili, perché buona parte del traffico non ha più bisogno di passare dal data center.

## Che cos'è SD-WAN?

Il Software-Defined Wide Area Networking (SD-WAN) è un approccio alla WAN pensato per l'era del cloud. Costruisce un overlay sopra le connessioni disponibili e lo gestisce in modo centralizzato, rendendo il collegamento delle sedi al cloud più flessibile e spesso più economico.

## Come funziona SD-WAN?

SD-WAN separa il control plane dal data plane. Il control plane è centralizzato e gestisce l'intera rete. Il data plane è distribuito e inoltra il traffico. Questa separazione rende possibili diverse funzionalità:

*   **Gestione centralizzata:** l'intera rete si gestisce da un'unica console.
*   **Selezione dinamica del percorso:** il percorso migliore per ogni tipo di traffico viene scelto dinamicamente, in base a fattori come le prestazioni delle applicazioni e le condizioni della rete.
*   **Zero-touch provisioning:** una nuova sede può essere attivata rapidamente, senza inviare un tecnico sul posto.

## Vantaggi di SD-WAN

SD-WAN può portare diversi vantaggi:

*   **Costi ridotti:** si possono usare tipi di connessione diversi, come la banda larga e il 4G/5G.
*   **Maggiore agilità:** nuove sedi si aggiungono rapidamente.
*   **Prestazioni migliori:** le applicazioni beneficiano della scelta dinamica del percorso migliore.
*   **Più sicurezza:** molti prodotti includono cifratura e firewall. La gestione centralizzata però non basta a rendere privato il traffico: occorre verificare che l'overlay sia cifrato, di solito con IPsec.

## Conclusione

SD-WAN sostituisce una WAN costruita attorno al data center con un overlay gestito centralmente, che può usare qualsiasi connessione disponibile. I vantaggi principali sono costi più bassi, attivazioni più rapide e un uso migliore dei link. Prima di affidargli traffico sensibile, va verificato che l'overlay sia cifrato.
