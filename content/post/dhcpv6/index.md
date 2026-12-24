---
title: "Come funziona DHCPv6"
description: "DHCPv6 in dettaglio: lo scambio a quattro messaggi, i tipi di messaggio, le opzioni e il rapporto con SLAAC e Router Advertisement."
slug: "dhcpv6"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - IPv6
    - DHCPv6
    - Autoconfiguration
image: "cover.png"
---

## Introduzione a DHCPv6

Il Dynamic Host Configuration Protocol per IPv6 (DHCPv6) è un protocollo client-server che assegna agli host IPv6 indirizzi e altre informazioni di configurazione. Può essere stateful, quando il server assegna gli indirizzi e tiene traccia dei lease, oppure stateless, quando fornisce solo opzioni come i server DNS.

DHCPv6 non fornisce il default gateway: gli host lo ricavano dai Router Advertisement.

## Come funziona DHCPv6

L'assegnazione di un indirizzo usa uno scambio di quattro messaggi, spesso abbreviato in SARR (Solicit, Advertise, Request, Reply). DORA (Discover, Offer, Request, Acknowledge) è l'equivalente in DHCPv4. I client usano la porta UDP 546, i server la porta UDP 547.

1.  **Solicit:** l'host invia un messaggio Solicit a `ff02::1:2`, l'indirizzo multicast di tutti i relay agent e server DHCP.
2.  **Advertise:** i server DHCPv6 rispondono con un messaggio Advertise, che contiene un indirizzo IPv6 e altre informazioni di configurazione.
3.  **Request:** l'host invia un messaggio Request che identifica il server scelto.
4.  **Reply:** il server scelto risponde con un messaggio Reply, che contiene l'indirizzo IPv6 assegnato e le altre informazioni di configurazione.

## Messaggi DHCPv6

I messaggi DHCPv6 più importanti sono:

*   **Solicit:** inviato da un client per scoprire i server DHCPv6.
*   **Advertise:** inviato da un server per offrire un indirizzo IPv6 e altre informazioni di configurazione.
*   **Request:** inviato da un client per richiedere un indirizzo e altre informazioni di configurazione al server scelto.
*   **Reply:** inviato da un server per assegnare un indirizzo e altre informazioni di configurazione.
*   **Renew:** inviato da un client al server che ha assegnato l'indirizzo, per prolungare il lease.
*   **Rebind:** inviato da un client a qualsiasi server disponibile per prolungare il lease, quando il server originale non risponde al Renew.
*   **Release:** inviato da un client per rinunciare al lease di un indirizzo.
*   **Decline:** inviato da un client per comunicare al server che l'indirizzo assegnato è già in uso sul link.

## Opzioni DHCPv6

DHCPv6 trasporta le informazioni di configurazione nelle opzioni. Le più importanti sono:

*   **IA_NA (Identity Association for Non-temporary Addresses):** trasporta indirizzi IPv6 non temporanei.
*   **IA_TA (Identity Association for Temporary Addresses):** trasporta indirizzi IPv6 temporanei.
*   **IA_PD (Identity Association for Prefix Delegation):** delega un prefisso a un router.
*   **DNS_SERVERS:** trasporta gli indirizzi IPv6 dei server DNS.
*   **DOMAIN_SEARCH:** trasporta la lista dei domini di ricerca.

## Vantaggi di DHCPv6

DHCPv6 offre:

*   **Gestione centralizzata:** indirizzi e altre informazioni di configurazione si gestiscono in un unico punto.
*   **Maggiore controllo:** l'amministratore controlla l'assegnazione degli indirizzi più di quanto possa fare con SLAAC.
*   **Prefix delegation:** un router può ricevere un intero prefisso, cosa che SLAAC non permette. Gli indirizzi temporanei, invece, non sono un'esclusiva di DHCPv6: esistono anche in SLAAC (RFC 8981).

Un limite conta nella pratica: Android non supporta l'assegnazione di indirizzi tramite DHCPv6 (IA_NA), quindi una rete che si affida solo a DHCPv6 per gli indirizzi esclude quei dispositivi.

## Conclusione

DHCPv6 offre un controllo centralizzato su indirizzi, opzioni e prefissi delegati. Non sostituisce i Router Advertisement, che restano necessari per il default gateway. Prima di sceglierlo come unica fonte di indirizzi conviene verificare quali client sono presenti in rete, perché Android non supporta IA_NA.
