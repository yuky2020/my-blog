---
title: "Il modello di rete di Kubernetes"
description: "Come comunicano container, pod e service in un cluster Kubernetes, e il ruolo dei plugin CNI e del service discovery."
slug: "kubernetes-networking-model"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Cloud
tags:
    - Kubernetes Networking
    - CNI
    - Service Discovery
image: "cover.png"
---

## Introduzione al modello di rete di Kubernetes

Il modello di rete di Kubernetes è un insieme di regole che definisce come container, pod e service comunicano tra loro in un cluster. È pensato per essere semplice e piatto.

## Principi chiave del modello di rete di Kubernetes

Il modello si basa su pochi principi chiave:

*   **Ogni pod ha il proprio indirizzo IP:** ciascun pod ha un indirizzo unico nel cluster. Questo semplifica la comunicazione tra pod e il debug dei problemi di rete.
*   **I pod comunicano con tutti gli altri pod senza NAT:** i pod si raggiungono direttamente, senza Network Address Translation (NAT).
*   **I service forniscono un endpoint stabile per un insieme di pod:** un service ha un indirizzo IP e una porta stabili, quindi i client raggiungono i pod che gli stanno dietro anche mentre vengono creati e distrutti.

## Tipi di comunicazione in un cluster Kubernetes

Il modello copre quattro tipi di comunicazione:

*   **Comunicazione da container a container:** i container dello stesso pod condividono lo stesso network namespace e comunicano tramite localhost.
*   **Comunicazione da pod a pod:** i pod comunicano direttamente, usando i loro indirizzi IP.
*   **Comunicazione da pod a service:** i pod usano l'indirizzo IP e la porta del service, e il traffico viene bilanciato tra i pod del service.
*   **Comunicazione dall'esterno a un service:** i client esterni raggiungono un service solo se è esposto fuori dal cluster. Usano il suo indirizzo IP esterno e la sua porta, e il traffico viene bilanciato tra i pod del service.

## La Container Network Interface (CNI)

La Container Network Interface (CNI) è una specifica per configurare le interfacce di rete dei container Linux. Kubernetes la usa per configurare la rete dei pod.

Esistono diversi plugin CNI, ognuno con funzionalità differenti. Tra i più diffusi:

*   **Calico:** una rete scalabile con supporto per le network policy.
*   **Flannel:** una rete semplice e facile da usare.
*   **Cilium:** una rete basata su eBPF, con supporto per le network policy.

Weave Net, citato spesso nelle guide meno recenti, non è più mantenuto: Weaveworks, l'azienda che lo sviluppava, ha chiuso nel 2024.

La scelta del plugin incide anche sulla sicurezza: una NetworkPolicy funziona solo se il plugin CNI la applica. Flannel, per esempio, non lo fa.

## Service discovery

Il service discovery è il processo con cui si trova l'indirizzo IP di un service. Kubernetes offre due meccanismi:

*   **DNS:** un servizio DNS nel cluster risolve i nomi dei service nei loro indirizzi IP.
*   **Variabili d'ambiente:** un insieme di variabili nei container del pod fornisce l'indirizzo IP e la porta dei service.

## Conclusione

Il modello di Kubernetes si regge su poche regole: un indirizzo IP per pod, nessun NAT tra i pod e i service come endpoint stabili. La rete dei pod è realizzata dal plugin CNI. Prima di affidarsi alle NetworkPolicy conviene verificare che il plugin scelto le applichi.
