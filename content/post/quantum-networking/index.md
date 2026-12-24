---
title: "Il salto quantistico: introduzione al quantum networking"
description: "Cosa sono le reti quantistiche, a cosa potrebbero servire e quali problemi restano aperti."
slug: "quantum-networking"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - Quantum Networking
    - Quantum Computing
    - Quantum Cryptography
image: "cover.png"
---

## I limiti delle reti classiche

In una rete classica l'informazione è codificata in bit, ciascuno dei quali vale 0 oppure 1. È un modello che funziona molto bene, ma ha un limite: chi intercetta il traffico può farlo senza essere scoperto.

Se il traffico è protetto da una cifratura moderna, può essere intercettato ma non letto. Il rischio a lungo termine è un computer quantistico in grado di violare RSA ed ECC. La risposta pratica a questo rischio, oggi, è la crittografia post-quantum, che funziona sulle reti classiche.

## Che cos'è il quantum networking?

Il quantum networking si basa sui principi della meccanica quantistica. L'informazione è codificata in qubit. Un qubit si trova in una sovrapposizione degli stati 0 e 1, e misurandolo si ottiene uno dei due valori. Le applicazioni principali sono:

*   **Crittografia quantistica:** l'esempio più noto è la Quantum Key Distribution (QKD), in cui un tentativo di intercettazione sul canale quantistico disturba i qubit e può essere rilevato. La QKD protegge solo lo scambio delle chiavi: ha comunque bisogno di un canale classico autenticato e non sostituisce la cifratura.
*   **Calcolo quantistico distribuito:** più computer quantistici potrebbero essere collegati per lavorare come uno solo, per affrontare problemi intrattabili per i computer classici.
*   **Sensori più sensibili:** sensori quantistici collegati tra loro potrebbero raggiungere una sensibilità maggiore, con usi che vanno dall'imaging medico al monitoraggio ambientale.

## Le sfide del quantum networking

Il quantum networking è ancora in una fase iniziale, e prima di una diffusione su larga scala restano da risolvere diversi problemi:

*   **Costruire i quantum repeater:** il segnale si indebolisce con la distanza perché lungo il percorso si perdono fotoni. Non si può copiare e amplificare come in una rete classica, perché uno stato quantistico sconosciuto non può essere clonato (teorema di no-cloning). Per estendere la portata servono i quantum repeater.
*   **Sviluppare software quantistico:** serve nuovo software per controllare e gestire le reti quantistiche.
*   **Integrare reti quantistiche e classiche:** per essere utili, le reti quantistiche devono funzionare insieme a quelle classiche.

## Conclusione

Il quantum networking è un campo di ricerca promettente, ma non è pronto per una diffusione su larga scala, e i repeater sono uno dei principali problemi aperti. Per proteggere i dati dai futuri computer quantistici, il passo da fare oggi è la crittografia post-quantum.
