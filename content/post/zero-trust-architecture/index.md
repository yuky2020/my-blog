---
title: "Zero Trust Architecture: un nuovo paradigma per la sicurezza di rete"
description: "Dal modello di sicurezza basato sul perimetro a uno in cui nessun utente o dispositivo è considerato attendibile per impostazione predefinita."
slug: "zero-trust-architecture"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Security
tags:
    - Zero Trust
    - ZTA
    - Security
    - Network Security
image: "cover.png"
---

## Il difetto del modello castello e fossato

Per decenni la sicurezza di rete ha seguito il modello "castle-and-moat" (castello e fossato): tutto ciò che è dentro la rete aziendale è attendibile, tutto ciò che è fuori non lo è. Una forte difesa perimetrale, come un firewall, tiene fuori gli attaccanti. Una volta superato il perimetro, però, un attaccante può muoversi lateralmente nella rete con pochi ostacoli.

Con il lavoro da remoto, il cloud e i dispositivi mobili il perimetro stesso si sta dissolvendo, e questo modello non basta più a proteggere le risorse di un'organizzazione.

## Che cos'è la Zero Trust Architecture?

La Zero Trust Architecture (ZTA) si basa sul principio "never trust, always verify" (mai fidarsi, verificare sempre). Nessun utente o dispositivo è considerato attendibile per impostazione predefinita, che si trovi dentro o fuori la rete aziendale. Ogni richiesta di accesso viene trattata come se arrivasse da una rete non attendibile e viene verificata prima di essere concessa. Il documento di riferimento è il NIST SP 800-207.

## I principi fondamentali di Zero Trust

Il modello si basa su pochi principi fondamentali:

*   **Verifica dell'identità:** tutti gli utenti e i dispositivi devono essere autenticati e autorizzati prima di accedere alle risorse, spesso con l'autenticazione a più fattori (MFA) e altri metodi di autenticazione forte.
*   **Privilegio minimo:** utenti e dispositivi ricevono solo l'accesso minimo necessario al loro lavoro. Questo limita i danni se un account viene compromesso.
*   **Micro-segmentazione:** la rete è divisa in piccoli segmenti isolati. Questo limita il movimento laterale di un attaccante che viola un segmento, anche se non lo impedisce del tutto.
*   **Monitoraggio continuo:** il traffico di rete viene monitorato di continuo alla ricerca di attività sospette, in modo che i team di sicurezza possano rilevare le minacce e rispondere rapidamente.

## Implementare Zero Trust

Zero Trust si introduce per fasi, non con un singolo progetto:

1.  **Identificare dati e risorse sensibili:** stabilire che cosa va protetto.
2.  **Mappare i flussi di dati:** capire come i dati si muovono nella rete.
3.  **Progettare una rete Zero Trust:** introdurre la micro-segmentazione e gli altri controlli Zero Trust.
4.  **Creare le policy Zero Trust:** definire le regole che stabiliscono chi può accedere a quali risorse.
5.  **Monitorare e mantenere l'ambiente:** continuare a monitorare l'ambiente e adattarlo quando serve.

## Conclusione

Zero Trust sostituisce la fiducia basata sulla posizione in rete con una verifica esplicita di ogni richiesta di accesso. Non rende impossibili le violazioni, ma ne riduce la probabilità e ne limita l'impatto. Un buon punto di partenza è il NIST SP 800-207, insieme a un inventario dei dati e delle risorse da proteggere.
