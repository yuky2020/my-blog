---
title: "Introduzione al serverless networking"
description: "Come il serverless computing cambia la progettazione della rete, il collegamento alle VPC e la connettività gestita dalla piattaforma."
slug: "serverless-networking"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Cloud
tags:
    - Serverless Networking
    - Serverless
    - FaaS
image: "cover.png"
---

## La diffusione del serverless computing

Nel modello serverless si scrive e si distribuisce il codice senza gestire i server. La piattaforma si occupa automaticamente del provisioning dei server, dello scaling e del patching.

## Le sfide del serverless networking

Le applicazioni serverless sono ancora più dinamiche di quelle basate su container: le funzioni possono essere invocate in qualsiasi momento e restano attive per tempi molto brevi. Gli approcci di networking tradizionali, pensati per carichi di lavoro a lunga durata, si adattano male a questo modello di esecuzione.

Quando una funzione deve raggiungere reti private, viene collegata a una VPC (nel caso di AWS Lambda tramite interfacce di rete). Questo collegamento comporta conseguenze pratiche: l'accesso in uscita verso internet richiede in genere un NAT gateway e la gestione delle interfacce di rete può incidere sulla latenza di cold start.

## Cos'è il serverless networking?

Il serverless networking adatta la connettività alle esigenze dei carichi serverless seguendo tre principi:

*   **Event-driven:** i servizi di rete vengono allocati solo quando servono.
*   **Effimero:** i servizi di rete esistono solo per la durata dell'invocazione della funzione.
*   **Gestito:** la piattaforma serverless si fa carico dell'operatività della rete sottostante.

## Tecnologie principali per il serverless networking

Tra le piattaforme serverless più diffuse rientrano:

*   **AWS Lambda:** piattaforma serverless di Amazon Web Services, che accede alle reti private collegandosi a una VPC tramite interfacce di rete.
*   **Azure Functions:** piattaforma serverless di Microsoft Azure.
*   **Cloud Run functions:** piattaforma serverless di Google Cloud (in precedenza Google Cloud Functions).

## Conclusione

Il serverless networking adatta la connettività a funzioni brevi ed event-driven, spostando la gestione ordinaria della rete sulla piattaforma. Collegare le funzioni a una VPC privata introduce vincoli progettuali come l'uso di un NAT gateway per il traffico in uscita e l'impatto sul cold start. La scelta dell'architettura dipende quindi dal compromesso tra semplicità di gestione e requisiti di accesso alle reti private.
