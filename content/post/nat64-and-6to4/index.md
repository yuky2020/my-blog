---
title: "NAT64 e 6to4: i meccanismi di transizione in dettaglio"
description: "Un'analisi tecnica di NAT64 e 6to4, due meccanismi per la transizione da IPv4 a IPv6: il primo è in uso oggi, il secondo è obsoleto."
slug: "nat64-and-6to4"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - IPv6
    - NAT64
    - 6to4
    - IPv6 Transition
image: "cover.png"
---

## Introduzione ai meccanismi di transizione a IPv6

La transizione da IPv4 a IPv6 è lunga, ed esistono diversi meccanismi per accompagnarla. Questo articolo ne esamina due che risolvono problemi diversi: NAT64, che traduce tra i due protocolli, e 6to4, che trasporta IPv6 dentro IPv4 ed è ormai obsoleto.

## NAT64

NAT64 traduce tra IPv6 e IPv4. È un meccanismo di NAT stateful che permette a client solo IPv6 di comunicare con server solo IPv4.

### Come funziona NAT64

Il traduttore NAT64 è un dispositivo collocato al confine tra una rete IPv6 e una rete IPv4.

Quando un client solo IPv6 vuole raggiungere un server solo IPv4, invia una query DNS per il nome del server. Il server DNS64 risponde con un indirizzo IPv6 sintetico che contiene l'indirizzo IPv4 del server, in genere all'interno del prefisso `64:ff9b::/96`. L'indirizzo è creato dal server DNS64, non dal traduttore NAT64.

Il client invia il pacchetto all'indirizzo sintetico. Il routing lo porta al traduttore NAT64, che lo traduce in un pacchetto IPv4 e lo inoltra al server.

La risposta del server torna al traduttore NAT64, che la traduce in un pacchetto IPv6 e la inoltra al client.

### DNS64

DNS64 sintetizza record AAAA a partire da record A. Si usa comunemente insieme a NAT64.

Quando un client chiede un record AAAA, il server DNS64 controlla prima se ne esiste uno. Se esiste, lo restituisce invariato. Se non esiste, cerca un record A, ne ricava un record AAAA sintetico e lo restituisce al client.

DNS64 ha due limiti:

*   Rompe la validazione DNSSEC sul client, perché il record sintetico non è quello firmato dal proprietario del dominio.
*   Non aiuta quando un'applicazione usa direttamente un indirizzo IPv4 letterale, perché non viene fatta alcuna query DNS. Questo caso è coperto da 464XLAT.

## 6to4

6to4 trasporta traffico IPv6 in un tunnel su una rete IPv4. È un meccanismo stateless che permette a siti IPv6 di comunicare tra loro attraverso IPv4. È obsoleto e non va usato in reti nuove.

### Come funziona 6to4

6to4 usa un prefisso speciale, `2002::/16`. L'indirizzo IPv4 del sito è incorporato subito dopo `2002`, quindi ogni sito con un indirizzo IPv4 pubblico ottiene un proprio prefisso IPv6.

Quando un router 6to4 riceve un pacchetto per una destinazione in `2002::/16`, legge dall'indirizzo IPv6 l'indirizzo IPv4 del sito di destinazione, incapsula il pacchetto in IPv4 e lo invia direttamente a quel sito. Il router all'altro capo lo decapsula. Tra due siti 6to4 non serve alcun relay.

### Router relay 6to4

Un router relay 6to4 è collegato sia alla rete IPv4 sia alla rete IPv6 nativa. Serve solo quando un sito 6to4 comunica con un host IPv6 nativo.

In passato i relay pubblici erano raggiungibili tramite l'indirizzo anycast `192.88.99.1`. La RFC 7526 li ha deprecati nel 2015.

## NAT64 e 6to4 a confronto

| Caratteristica | NAT64 | 6to4 |
|---|---|---|
| Tipo | NAT stateful | Tunneling stateless |
| Caso d'uso | Da client solo IPv6 a server solo IPv4 | Da siti IPv6 a siti IPv6 su una rete IPv4 |
| DNS64 | Comune, non strettamente necessario | Non necessario |
| Router relay | Non necessario | Solo verso IPv6 nativo |
| Stato | In uso | Obsoleto |

## Conclusione

NAT64, di solito insieme a DNS64, permette ai client solo IPv6 di raggiungere server solo IPv4 ed è una scelta valida oggi. 6to4 è utile da conoscere quando lo si incontra in una rete vecchia, ma non va adottato in una nuova.
