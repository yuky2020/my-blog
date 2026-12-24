---
title: "Panoramica su VMware NSX"
description: "Architettura, virtualizzazione di rete con GENEVE, micro-segmentazione e automazione in VMware NSX."
slug: "vmware-nsx"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - VMware NSX
    - SDN
    - Network Virtualization
image: "cover.png"
---

## Introduzione a VMware NSX

VMware NSX (sviluppato da VMware, parte di Broadcom dal novembre 2023) è una piattaforma di virtualizzazione e sicurezza di rete per il software-defined data center (SDDC). Disaccoppia le reti virtuali dallo switching e dal routing fisici, permettendo di gestire in modo centralizzato i carichi virtualizzati.

## Architettura di VMware NSX

NSX crea reti virtuali sopra una rete fisica esistente. Le reti virtuali sono isolate tra loro e configurabili in modo indipendente, ma continuano a dipendere dall'underlay fisico per il trasporto del traffico.

L'architettura si basa su tre componenti principali:

*   **NSX Manager:** il cluster centralizzato che riunisce management plane e control plane. A partire da NSX-T 2.4 (oggi la piattaforma si chiama semplicemente NSX), le funzioni di controller sono state integrate nel cluster NSX Manager, che gestisce configurazione, applicazione delle policy, monitoraggio e stato del routing e dello switching virtuali.
*   **NSX Edge:** fornisce le funzioni di gateway e forwarding tra le reti virtuali e la rete fisica.
*   **Distributed Firewall:** un firewall integrato nell'hypervisor che applica le policy di sicurezza direttamente a livello di macchina virtuale.

## Virtualizzazione di rete

La virtualizzazione di rete permette di definire più reti logiche su una stessa infrastruttura fisica. Ogni rete virtuale è isolata dalle altre e gestita in autonomia, pur appoggiandosi sempre alla rete fisica sottostante per trasportare il traffico overlay.

NSX (in precedenza NSX-T) usa GENEVE come protocollo di incapsulamento overlay per realizzare reti Layer 2 virtuali su un underlay Layer 3. VXLAN, che incapsula frame Ethernet Layer 2 in pacchetti UDP Layer 3, era invece utilizzato da NSX for vSphere, arrivato a end of support nel gennaio 2022.

## Micro-segmentazione

La micro-segmentazione permette di applicare policy di sicurezza granulari alle singole macchine virtuali, anziché affidarsi solo a controlli perimetrali a livello di rete.

In NSX questa funzione è affidata al Distributed Firewall nell'hypervisor, che ispeziona il traffico e applica le regole direttamente sulle interfacce delle macchine virtuali.

## Automazione

NSX espone una RESTful API per automatizzare il provisioning di rete e le policy di sicurezza, riducendo le configurazioni manuali. Si integra inoltre con piattaforme di automazione esterne come VCF Automation (in precedenza vRealize Automation) e Ansible.

## Vantaggi di VMware NSX

Tra i principali vantaggi operativi rientrano:

*   **Provisioning più rapido:** reti virtuali e policy si possono distribuire insieme alle nuove applicazioni senza intervenire manualmente sugli switch fisici.
*   **Sicurezza granulare:** l'applicazione delle regole a livello di hypervisor limita il traffico tra i carichi di lavoro (un firewall da solo non garantisce un modello completo "never trust, always verify", ma fornisce il livello di enforcement per la segmentazione).
*   **Minore carico operativo:** l'automazione via API sostituisce molte attività manuali ripetitive.
*   **Gestione centralizzata:** un unico cluster controlla networking virtuale e sicurezza nell'intero data center.

## Conclusione

VMware NSX offre virtualizzazione di rete basata su GENEVE, micro-segmentazione a livello di hypervisor e automazione via API sopra le reti fisiche esistenti. Con i controller consolidati nel cluster NSX Manager e l'integrazione con strumenti come VCF Automation e Ansible, centralizza la gestione quotidiana del networking virtuale nel data center.
