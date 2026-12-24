---
title: "L'architettura ETSI NFV"
description: "Il framework ETSI per la virtualizzazione delle funzioni di rete: NFVI, VNF, MANO e i reference point che li collegano."
slug: "etsi-nfv-architecture"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - ETSI NFV
    - NFV
    - Network Virtualization
image: "cover.png"
---

## Introduzione a ETSI NFV

L'European Telecommunications Standards Institute (ETSI) ha sviluppato un framework standardizzato per la Network Function Virtualization (NFV). È un'architettura funzionale di alto livello che definisce i componenti principali di una soluzione NFV e le interfacce tra di essi.

## Il framework architetturale ETSI NFV

Il framework è composto da tre domini principali:

*   **Network Functions Virtualization Infrastructure (NFVI):** le risorse fisiche hardware e quelle software su cui girano le funzioni di rete virtualizzate.
*   **Virtualized Network Functions (VNF):** le implementazioni software di funzioni di rete come firewall, load balancer e router.
*   **Management and Orchestration (MANO):** il dominio che gestisce e orchestra la NFVI e le VNF.

## Network Functions Virtualization Infrastructure (NFVI)

La NFVI è composta da tre elementi principali:

*   **Risorse hardware:** le risorse di calcolo, storage e rete usate per eseguire le VNF.
*   **Livello di virtualizzazione:** astrae le risorse hardware e crea un ambiente virtuale per le VNF. In genere è un hypervisor, come KVM o VMware ESXi.
*   **Risorse virtuali:** calcolo, storage e rete virtuali che il livello di virtualizzazione mette a disposizione delle VNF.

Il Virtualized Infrastructure Manager (VIM), che controlla queste risorse, non fa parte della NFVI: appartiene al MANO.

## Virtualized Network Functions (VNF)

Le VNF girano sopra la NFVI e possono essere istanziate e scalate su richiesta. In genere sono pacchettizzate come macchine virtuali (VM) o container. Il loro ciclo di vita è gestito da un VNF Manager (VNFM).

## Management and Orchestration (MANO)

Il MANO è composto da tre elementi principali:

*   **NFV Orchestrator (NFVO):** gestisce il ciclo di vita dei servizi di rete, che combinano più VNF, e autorizza l'uso delle risorse della NFVI.
*   **VNF Manager (VNFM):** gestisce il ciclo di vita delle VNF, compresi istanziazione, scaling e terminazione.
*   **Virtualized Infrastructure Manager (VIM):** gestisce le risorse hardware e software della NFVI.

## Reference point ETSI NFV

I reference point sono le interfacce tra i componenti dell'architettura. I più importanti sono:

*   **Or-Vnfm:** tra NFVO e VNFM. L'NFVO lo usa per coordinare con il VNFM il ciclo di vita delle VNF.
*   **Vi-Vnfm:** tra VIM e VNFM. Il VNFM lo usa per le risorse virtuali di cui le VNF hanno bisogno.
*   **Or-Vi:** tra NFVO e VIM. L'NFVO lo usa per gestire le risorse della NFVI.
*   **Ve-Vnfm:** tra la VNF, o il suo Element Manager (EM), e il VNFM.
*   **Nf-Vi:** tra NFVI e VIM.

## Conclusione

L'architettura ETSI separa l'infrastruttura (NFVI), le funzioni di rete (VNF) e la loro gestione (MANO). I reference point definiscono come queste parti comunicano tra loro. Service provider e aziende la usano come modello comune per costruire reti virtualizzate.
