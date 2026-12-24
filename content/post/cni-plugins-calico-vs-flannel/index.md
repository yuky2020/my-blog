---
title: "Plugin CNI: Calico e Flannel a confronto"
description: "Confronto tecnico tra due plugin CNI molto diffusi per Kubernetes: Calico e Flannel."
slug: "cni-plugins-calico-vs-flannel"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Cloud
tags:
    - CNI
    - Calico
    - Flannel
    - Kubernetes Networking
image: "cover.png"
---

## Introduzione ai plugin CNI

La Container Network Interface (CNI) è una specifica per configurare le interfacce di rete dei container Linux. Kubernetes la usa per configurare la rete dei pod. Esistono diversi plugin CNI, ognuno con funzionalità differenti. Calico e Flannel sono due dei più diffusi.

## Calico

Calico è un plugin CNI che fornisce a Kubernetes una rete Layer 3. Può instradare il traffico tra i pod con BGP, senza incapsulamento, oppure usare un overlay VXLAN o IP-in-IP. Offre anche un data plane eBPF opzionale.

### Architettura di Calico

I componenti principali sono:

*   **Felix:** daemon che gira su ogni nodo del cluster e programma la rete di quel nodo.
*   **BGP Speaker:** quando si usa BGP, annuncia agli altri nodi del cluster le rotte verso i pod del proprio nodo.
*   **Datastore:** conserva lo stato della rete Calico. Oggi il default è l'API di Kubernetes; etcd è opzionale.

### Funzionalità di Calico

Calico offre:

*   **Prestazioni:** senza overlay non c'è overhead di incapsulamento, e il data plane eBPF è disponibile come opzione.
*   **Sicurezza:** applica le network policy e supporta la cifratura.
*   **Interoperabilità:** funziona con altre soluzioni di rete, come Istio e MetalLB.

## Flannel

Flannel è un plugin CNI che fornisce a Kubernetes una rete semplice. Assegna a ogni nodo una subnet, da cui i pod prendono i loro indirizzi, e trasporta il traffico tra i nodi con un overlay, oppure con semplici rotte se si usa il backend host-gw.

### Architettura di Flannel

I componenti principali sono:

*   **flanneld:** daemon che gira su ogni nodo del cluster, ottiene la subnet del nodo e configura la rete verso gli altri nodi.
*   **Datastore:** conserva lo stato della rete Flannel. Oggi il default è l'API di Kubernetes; etcd è opzionale.

### Backend di Flannel

Flannel supporta diversi backend, tra cui:

*   **VXLAN:** overlay di virtualizzazione di rete che incapsula frame Ethernet Layer 2 in pacchetti UDP.
*   **host-gw:** usa la tabella di routing dell'host per instradare il traffico tra i pod, senza incapsulamento.
*   **UDP:** incapsula il traffico in pacchetti UDP e serve solo per il debug.

### Funzionalità di Flannel

Flannel offre:

*   **Semplicità:** è facile da installare e da usare.
*   **Flessibilità:** supporta diversi backend.
*   **Interoperabilità:** funziona con altre soluzioni di rete.

Flannel non applica le NetworkPolicy. È questa la principale differenza pratica rispetto a Calico.

## Calico e Flannel a confronto

| Caratteristica | Calico | Flannel |
|---|---|---|
| Modello di rete | Layer 3, con routing o overlay | Una subnet per nodo, overlay o semplici rotte |
| Routing | BGP, VXLAN, IP-in-IP | VXLAN, host-gw, UDP (solo debug) |
| Sicurezza | NetworkPolicy: sì | NetworkPolicy: no |
| Semplicità | Media | Alta |

## Conclusione

Calico è adatto ai cluster che richiedono network policy, routing BGP o un numero elevato di nodi. Flannel è adatto ai cluster in cui basta una rete semplice. Se le NetworkPolicy devono essere applicate, Flannel da solo non è sufficiente.
