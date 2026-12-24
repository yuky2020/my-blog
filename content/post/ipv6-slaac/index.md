---
title: "IPv6 Stateless Address Autoconfiguration (SLAAC)"
description: "Come gli host IPv6 configurano da soli i propri indirizzi con SLAAC: Router Advertisement, interface identifier, DAD e protezione dai rogue RA."
slug: "ipv6-slaac"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - IPv6
    - SLAAC
    - Autoconfiguration
image: "cover.png"
---

## Introduzione a IPv6 Stateless Address Autoconfiguration (SLAAC)

IPv6 Stateless Address Autoconfiguration (SLAAC) è il meccanismo che permette agli host IPv6 di configurare da soli i propri indirizzi IP, senza un server DHCP.

## Come funziona SLAAC

SLAAC combina due elementi:

*   **Neighbor Discovery Protocol (NDP):** il protocollo con cui gli host IPv6 scoprono i vicini e i router presenti sul link.
*   **Interface identifier:** la parte da 64 bit dell'indirizzo che l'host genera da sé. Il metodo storico è Modified EUI-64, un formato (non un protocollo) che ricava l'identificatore dal MAC address a 48 bit. Non è più quello tipico, perché espone il MAC address. I sistemi moderni usano identificatori opachi stabili (RFC 7217) e indirizzi temporanei (RFC 8981).

Passo per passo:

1.  L'host invia un messaggio Router Solicitation (RS) all'indirizzo multicast all-routers.
2.  I router sul link rispondono con un messaggio Router Advertisement (RA). L'RA contiene il prefisso da usare per l'autoconfigurazione, la durata del prefisso e le informazioni sul default router.
3.  L'host combina il prefisso con un interface identifier a 64 bit per creare un indirizzo. Per questo SLAAC richiede un prefisso /64.
4.  L'host esegue la Duplicate Address Detection (DAD) per assicurarsi che l'indirizzo non sia già in uso sul link. Invia un messaggio Neighbor Solicitation (NS) all'indirizzo multicast solicited-node. Se non arriva in risposta alcun Neighbor Advertisement (NA), può usare l'indirizzo.

Gli host si fidano degli RA che ricevono, quindi un rogue RA è un attacco reale: un dispositivo sul link può annunciarsi come router o distribuire un prefisso falso. La contromisura è RA Guard sugli switch.

## Tipi di indirizzi configurati con SLAAC

SLAAC si applica a tre tipi di indirizzi:

*   **Indirizzi link-local:** usati per comunicare su un singolo link e mai instradati. L'host li forma da solo, senza un router.
*   **Indirizzi unique local:** usati nelle reti private e non instradabili su internet. Si possono configurare con SLAAC quando il router annuncia un prefisso unique local.
*   **Indirizzi global unicast:** instradabili su internet. Si possono configurare con SLAAC o DHCPv6.

## Vantaggi di SLAAC

SLAAC offre:

*   **Semplicità:** gli host si configurano da soli con le informazioni contenute nell'RA.
*   **Nessun server DHCP necessario:** c'è un servizio in meno da gestire.
*   **Scalabilità:** nessun server deve mantenere uno stato per ogni indirizzo, quindi funziona con un numero molto elevato di host.

## SLAAC e DHCPv6 a confronto

SLAAC è stateless: nessun server tiene traccia degli indirizzi. DHCPv6 può essere stateful, quando assegna gli indirizzi, o stateless, quando fornisce solo opzioni.

SLAAC è una buona scelta dove contano semplicità e scalabilità. DHCPv6 stateful è una buona scelta dove serve più controllo sull'assegnazione degli indirizzi.

## Conclusione

SLAAC permette a un host di costruire i propri indirizzi a partire da un prefisso /64 annunciato dal router, senza un server DHCP. I sistemi moderni non ricavano più l'indirizzo dal MAC, a tutela della privacy. Nelle reti con dispositivi non fidati conviene attivare RA Guard sugli switch.
