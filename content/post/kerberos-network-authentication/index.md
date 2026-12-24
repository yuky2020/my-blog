---
title: "Kerberos: autenticazione di rete senza mai mandare la password"
description: "Come funziona Kerberos (AS-REQ/TGT, TGS-REQ/TGT, Service Ticket), perché la pre-autenticazione e la crittografia AES contano più della password, e come configurare un KDC MIT con policy sicure e monitoraggio dei ticket anomali."
slug: "kerberos-network-authentication"
date: 2026-11-30T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Attacks
    - Linux
keywords:
    - Kerberos
    - KDC
    - TGT
    - Service Ticket
    - pre-autenticazione
    - kerberoasting
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 4120 — The Kerberos Network Authentication Service (V5)"
    description: Specifica completa del protocollo, scambi AS/TGS/AP e formati dei messaggi.
    website: https://www.rfc-editor.org/rfc/rfc4120
  - title: "RFC 3961 — Encryption and Checksum Specifications for Kerberos 5"
    description: Framework crittografico generico e tipi di cifratura ammessi (incluso l'abbandono di DES/RC4).
    website: https://www.rfc-editor.org/rfc/rfc3961
  - title: "RFC 6113 — A Generalized Framework for Kerberos Pre-Authentication"
    description: Framework FAST per la pre-autenticazione, pensato anche a protezione dagli attacchi offline sulla password.
    website: https://www.rfc-editor.org/rfc/rfc6113
  - title: "MIT Kerberos Documentation — Encryption types"
    description: Elenco dei tipi di cifratura supportati e indicazioni sulla loro robustezza.
    website: https://web.mit.edu/kerberos/krb5-latest/doc/admin/enctypes.html
---

Nella rete aziendale la password non dovrebbe mai attraversare il filo. **Kerberos** (RFC 4120) risolve questo problema dal 1988: autentica utenti e servizi scambiando *ticket* cifrati, non segreti in chiaro, e lo fa con un solo login per sessione (single sign-on). È il protocollo sotto Active Directory e sotto molti ambienti Unix con MIT Kerberos o Heimdal. Completa il quadro AAA già visto con [TACACS+ e RADIUS]({{< relref "post/tacacs-radius-aaa-network-devices" >}}): lì si autenticano amministratori verso apparati, qui utenti e servizi tra loro, su una rete che si assume ostile.

## Perché conta

L'idea di fondo è la **fiducia transitiva su una terza parte**: client e servizio non si scambiano mai un segreto diretto, ma si fidano entrambi del **KDC** (Key Distribution Center), che conosce le chiavi di tutti. Il client dimostra la sua identità al KDC una volta, ottiene un *Ticket Granting Ticket* (TGT) e lo usa per chiedere ticket per ogni servizio successivo, senza ridigitare la password.

La sicurezza del sistema poggia su un'ipotesi precisa: ogni principal (utente o servizio) condivide con il KDC una chiave a lungo termine $K$, derivata dalla password: con AES da una funzione lenta (PBKDF2), con il vecchio RC4 da un semplice hash veloce. Se $K$ è debole (password corta, cifrario obsoleto) tutto il castello crolla, perché ogni ticket è, in ultima analisi, cifrato a catena a partire da quella chiave.

## Come funziona

```mermaid
sequenceDiagram
    participant C as Client
    participant AS as KDC (Authentication Server)
    participant TGS as KDC (Ticket Granting Server)
    participant S as Servizio

    C->>AS: AS-REQ (principal, timestamp cifrato con K_client)
    AS->>C: AS-REP (TGT cifrato con K_tgs, session key cifrata con K_client)
    Note over C: il client decifra solo la session key, non il TGT

    C->>TGS: TGS-REQ (TGT + Authenticator, nome del servizio)
    TGS->>C: TGS-REP (Service Ticket cifrato con K_service, nuova session key)

    C->>S: AP-REQ (Service Ticket + Authenticator)
    S->>C: AP-REP (opzionale, mutua autenticazione)
    Note over C,S: da qui in poi comunicano con la session key del ticket
```

Tre scambi, tre ruoli:

1. **AS-REQ / AS-REP**: il client prova di conoscere $K_\text{client}$ cifrando un timestamp (*pre-autenticazione*, RFC 6113). Il KDC risponde con il **TGT**, cifrato con la chiave del servizio `krbtgt` che solo il KDC conosce — il client non può né leggerlo né modificarlo.
2. **TGS-REQ / TGS-REP**: il client presenta il TGT per chiedere un ticket per un servizio specifico. Non serve ridigitare la password: il TGT dimostra già chi è.
3. **AP-REQ / AP-REP**: il client presenta il *Service Ticket* al servizio, che lo decifra con la propria chiave e verifica l'*Authenticator* (timestamp cifrato con la session key) per escludere un replay.

L'Authenticator è protetto da una finestra di tempo molto stretta: se $\Delta$ è lo sfasamento massimo d'orologio tollerato (tipicamente $\Delta = 5\,\text{min}$ in Active Directory), un ticket con timestamp fuori da $[t - \Delta,\, t + \Delta]$ viene scartato. È il motivo per cui un KDC e i suoi client **devono** avere orologi sincronizzati via NTP: senza questo, l'intera difesa anti-replay smette di funzionare.

## L'attacco

Il punto debole storico non è il protocollo ma **cosa viene cifrato con cosa**. Un Service Ticket per un account di servizio è cifrato con la chiave derivata dalla password di quell'account: chiunque possa chiederlo (qualunque utente autenticato, per design) può portarselo via e tentare un attacco offline sulla password, senza toccare il KDC una seconda volta. Questa tecnica è nota come *kerberoasting*:

```text
# un utente qualsiasi, già autenticato nel dominio, chiede
# un Service Ticket per un account con uno SPN registrato
TGS-REQ  sname = HTTP/app01.example.local
# il KDC risponde con un Service Ticket cifrato con
# la chiave dell'account di servizio: l'utente se lo salva
# e prova offline password candidate contro quel blob,
# senza generare altri scambi con il KDC
```

Il risultato dipende tutto dalla robustezza di $K$. Con RC4-HMAC (enctype 23, oggi deprecato) la chiave è un semplice NT hash della password: niente salt, verifica rapidissima. Con AES256-CTS-HMAC-SHA1-96 (enctype 18) la chiave deriva da PBKDF2 con salt legato al nome del principal: il costo di verifica per candidato sale di ordini di grandezza, e il sale rende inutile una rainbow table condivisa fra account.

Un secondo vettore, simmetrico, è il *AS-REP roasting*: se un account ha la pre-autenticazione disabilitata, l'attaccante ottiene l'AS-REP (cifrato con la chiave dell'**utente**, non del servizio) senza nemmeno conoscere una password valida, perché il primo scambio da RFC 6113 esiste apposta per impedire questo caso.

## La difesa

Le difese agiscono sullo stesso punto: rendere $K$ troppo costosa da forzare offline, e restringere chi può anche solo chiederla.

```ini {hl_lines=[4,6]}
# /etc/krb5kdc/kdc.conf — profilo del realm
[realms]
    EXAMPLE.LOCAL = {
        supported_enctypes = aes256-cts-hmac-sha1-96:normal
        # richiedi pre-autenticazione per ogni nuovo principal
        default_principal_flags = +preauth
        max_renewable_life = 7d 0h 0m 0s
        max_life = 10h 0m 0s
    }
```

```ini {hl_lines=[3]}
# account di servizio: niente SPN su utenti con privilegi,
# e password gestita come un segreto lungo e ruotato, non digitata
# kadmin.local -q "ank -e aes256-cts-hmac-sha1-96:normal -randkey svc-http"
# ktutil per esportare la keytab, non la password in chiaro
```

Quattro livelli complementari:

- **Crittografia**: disabilitare RC4 e DES a livello di realm (`supported_enctypes`, che vale per le chiavi **nuove**: quelle esistenti cambiano solo al prossimo cambio password), così ogni Service Ticket rubato richiede di forzare AES con PBKDF2, non un hash NT nudo.
- **Pre-autenticazione obbligatoria**: elimina l'AS-REP roasting di default per ogni nuovo account.
- **Account di servizio come segreti gestiti**: password lunghe e casuali (generate con `-randkey`), mai scelte da una persona, con rotazione periodica tramite vault o Managed Service Account.
- **Monitoraggio**: un KDC degno di questo nome registra ogni TGS-REQ con `sname`. Un singolo account che richiede ticket per decine di SPN diversi in pochi minuti, o repliche massive di AS-REQ fallite per pre-autenticazione, sono segnali da inviare al SIEM — vedi [SIEM e correlazione log]({{< relref "post/siem-log-correlation" >}}).

## Lab

In un lab containerlab con un KDC MIT (`krb5-kdc`, `krb5-admin-server`) e due client, crea un principal con enctype `rc4-hmac` e un secondo con `aes256-cts-hmac-sha1-96`. Esporta con `kvno` il Service Ticket di entrambi dal client e confrontane la dimensione del blob cifrato (`klist -e`). Poi rispondi: perché il *tipo di cifratura* visibile nel ticket (non la password) ti dice già quale dei due account è più esposto a un attacco offline, anche senza provare a forzarlo?

{{< rawhtml >}}
<details><summary>Soluzione</summary>

Con `klist -e` il campo `Ticket Server` mostra l'enctype negoziato per quel Service Ticket, perché è cifrato con la chiave a lungo termine dell'account — non con una chiave di sessione negoziata ad hoc. Un ticket con `rc4-hmac` significa che la chiave di quell'account è (a meno di non aver forzato `supported_enctypes`) l'NT hash non salato della password: la verifica offline di un candidato costa un singolo MD4+RC4, migliaia di volte più rapida di PBKDF2.

Un ticket `aes256-cts-hmac-sha1-96` significa invece che la chiave deriva da PBKDF2 con iterazioni fisse e salt = nome del realm + principal: stesso lavoro del KDC, ma il costo di ogni tentativo di cracking offline sale di ordini di grandezza, e il salt specifico per principal impedisce di riusare un dizionario precalcolato fra account diversi. La differenza non è nella forza della password scelta, ma nell'enctype permesso dal realm: è una proprietà di configurazione, verificabile *prima* che qualcuno rubi un ticket.

</details>
{{< /rawhtml >}}

## Conclusione

Kerberos sposta il problema dell'autenticazione di rete da "non far vedere la password sul filo" (già risolto bene dal 1988) a "non far dipendere la sicurezza del sistema dalla password più debole cifrata con l'algoritmo più debole". La pre-autenticazione chiude l'AS-REP roasting per default; gli enctype moderni rendono il kerberoasting costoso anche quando un ticket viene comunque sottratto. Per l'autenticazione degli apparati di rete, piuttosto che degli utenti verso i servizi, resta il caso d'uso di [TACACS+ e RADIUS]({{< relref "post/tacacs-radius-aaa-network-devices" >}}).

[Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})

