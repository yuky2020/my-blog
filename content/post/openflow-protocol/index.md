---
title: "Il protocollo OpenFlow in dettaglio"
description: "Come funziona il protocollo OpenFlow: architettura, flow table, tipi di messaggi e il suo ruolo attuale nel Software-Defined Networking (SDN)."
slug: "openflow-protocol"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - OpenFlow
    - SDN
    - Networking Protocols
image: "cover.png"
---

## Introduzione a OpenFlow

OpenFlow è uno dei protocolli fondanti del Software-Defined Networking (SDN). Offre a un controller SDN centrale un modo standard per programmare il forwarding plane di dispositivi di rete come switch e router. La separazione tra control plane e data plane è l'idea centrale dell'SDN, e OpenFlow è il protocollo più noto che la realizza.

## Architettura di OpenFlow

L'architettura di OpenFlow ha tre componenti principali:

*   **Controller OpenFlow:** il software, in esecuzione su un server, che decide come inoltrare il traffico.
*   **Switch OpenFlow:** il dispositivo di rete che inoltra il traffico secondo le regole ricevute dal controller.
*   **Protocollo OpenFlow:** il linguaggio con cui controller e switch comunicano.

Il canale tra controller e switch può essere protetto con TLS, ma nella specifica TLS è opzionale e spesso viene lasciato disattivato. Conviene abilitarlo: chi può scrivere su quel canale può riprogrammare la rete.

## La flow table di OpenFlow

Il cuore di uno switch OpenFlow è la flow table, un elenco di flow entry che indicano allo switch cosa fare con un certo tipo di traffico. Da OpenFlow 1.1 uno switch può avere più flow table, che il pacchetto attraversa in pipeline. Una flow entry ha tre parti principali:

*   **Match Fields:** i campi confrontati con i pacchetti in ingresso, come indirizzi MAC sorgente e destinazione, indirizzi IP sorgente e destinazione, numeri di porta TCP/UDP e VLAN ID.
*   **Priority:** l'ordine con cui vengono confrontate le entry. Quelle a priorità più alta prevalgono su quelle a priorità più bassa.
*   **Instructions:** cosa fare con un pacchetto che corrisponde alla entry, per esempio inoltrarlo a una porta, scartarlo, modificarne gli header o passarlo a un'altra tabella della pipeline.

In OpenFlow 1.3 e successivi, un pacchetto che non corrisponde a nessuna entry viene scartato per impostazione predefinita. Per inviarlo invece al controller serve nella tabella una table-miss entry esplicita che lo preveda.

## Tipi di messaggi OpenFlow

Il protocollo definisce tre tipi di messaggi:

*   **Messaggi Controller-to-Switch:** inviati dal controller per gestire lo switch, interrogarne le capacità e aggiungere, modificare o eliminare flow entry.
*   **Messaggi asincroni:** inviati dallo switch per notificare eventi al controller, come una porta che va down o un pacchetto consegnato da una table-miss entry.
*   **Messaggi simmetrici:** inviati da entrambe le parti, per esempio per keep-alive ed errori.

## I messaggi Controller-to-Switch più da vicino

Sono i messaggi che permettono al controller di programmare il forwarding plane. I più importanti sono:

*   **OFPT_FEATURES_REQUEST:** chiede allo switch le sue capacità. Lo switch risponde con un messaggio `OFPT_FEATURES_REPLY`, che descrive lo switch e le funzionalità supportate. Da OpenFlow 1.3 questa risposta non contiene più le porte: il controller le ottiene con un messaggio multipart `PORT_DESC`.
*   **OFPT_FLOW_MOD:** aggiunge, modifica o elimina flow entry in una flow table.
*   **OFPT_PACKET_OUT:** invia un pacchetto da una determinata porta dello switch. È utile per inviare richieste ARP o per iniettare traffico nella rete.

## I messaggi asincroni più da vicino

I messaggi asincroni permettono allo switch di informare il controller senza essere interrogato. I più importanti sono:

*   **OFPT_PACKET_IN:** consegna un pacchetto al controller, in genere perché non corrisponde a nessun'altra entry e la table-miss entry lo invia lì. Il controller decide cosa farne e può installare una nuova flow entry per i pacchetti simili.
*   **OFPT_PORT_STATUS:** segnala un cambiamento di stato di una porta, per esempio quando va down o torna up.
*   **OFPT_FLOW_REMOVED:** segnala che una flow entry è stata rimossa, per esempio perché è scaduto il suo idle timeout. Lo switch lo invia solo per le entry che il controller ha installato con il flag che richiede questa notifica.

## Conclusione

OpenFlow ha dimostrato che un controller centrale può programmare il forwarding plane di molti dispositivi con un protocollo standard. Oggi è poco usato al di fuori di Open vSwitch e della ricerca, e il suo posto è stato preso da P4, gNMI e NETCONF. Resta un buon modo per capire come l'SDN separa il controllo dall'inoltro.
