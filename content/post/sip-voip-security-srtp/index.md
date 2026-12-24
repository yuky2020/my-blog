---
title: "SIP e VoIP security: digest, toll fraud e SRTP"
description: "Come si attaccano i server SIP (enumerazione, brute force del digest, toll fraud, flood di INVITE) e come si difendono con TLS, SRTP, rate limiting e policy in Kamailio e nftables, con lab e soluzione."
slug: "sip-voip-security-srtp"
date: 2026-12-18T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Attacks
    - Hardening
    - Linux
keywords:
    - SIP
    - VoIP
    - SRTP
    - toll fraud
    - digest authentication
    - Kamailio
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 3261 — SIP: Session Initiation Protocol"
    description: Lo standard SIP, incluso il digest authentication e SIPS.
    website: https://www.rfc-editor.org/rfc/rfc3261
  - title: "RFC 3711 — The Secure Real-time Transport Protocol (SRTP)"
    description: Cifratura, autenticazione e protezione da replay del flusso media.
    website: https://www.rfc-editor.org/rfc/rfc3711
  - title: "RFC 5763 — Framework for Establishing an SRTP Security Context Using DTLS"
    description: DTLS-SRTP, scambio chiavi legato al certificato e al fingerprint in SDP.
    website: https://www.rfc-editor.org/rfc/rfc5763
  - title: "RFC 8760 — SIP Digest Access Authentication: SHA-256 e SHA-512/256"
    description: Aggiornamento del digest SIP con algoritmi diversi da MD5.
    website: https://www.rfc-editor.org/rfc/rfc8760
---

## Perché conta

Un centralino VoIP esposto su Internet è uno dei bersagli più redditizi: una PBX compromessa non serve solo a spiare, serve a **telefonare a pagamento a spese della vittima**. Il *toll fraud* verso numerazioni premium o internazionali può generare migliaia di euro in poche ore, tipicamente nel weekend, quando nessuno guarda i CDR. A differenza di una web app, qui l'attaccante non cerca una vulnerabilità: gli basta un'estensione con password debole.

SIP (RFC 3261) è un protocollo testuale in stile HTTP, nato per la flessibilità e non per la sicurezza. Questo articolo guarda signaling e media, e affianca il discorso su [rate limiting]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}}) e [TLS]({{< relref "post/tls-deep-dive" >}}).

## Come funziona

Il signaling (SIP, UDP/TCP 5060, TLS 5061) negozia la sessione; il media (RTP, porte UDP dinamiche) trasporta la voce. Le due parti si descrivono con SDP dentro l'INVITE.

```mermaid
sequenceDiagram
    participant A as Telefono
    participant P as Proxy/Registrar
    participant B as Chiamato
    A->>P: REGISTER
    P->>A: 401 Unauthorized (nonce)
    A->>P: REGISTER (digest response)
    P->>A: 200 OK
    A->>P: INVITE (SDP)
    P->>B: INVITE
    B->>P: 200 OK (SDP)
    P->>A: 200 OK
    A-->>B: RTP (media diretto)
```

L'autenticazione è un **digest** challenge-response: il server manda un `nonce`, il client risponde con

$$\text{response} = H\big(H(\text{user}:\text{realm}:\text{pass}) : \text{nonce} : H(\text{method}:\text{uri})\big)$$

Con $H = \text{MD5}$ (default storico) chiunque sniffi un REGISTER ottiene tutto il necessario per un attacco **offline** sulla password. Se la password ha entropia $E$ bit e l'attaccante prova $r$ ipotesi/s, il tempo medio è $T \approx 2^{E-1}/r$: con una GPU che fa miliardi di MD5/s, una password di 8 caratteri minuscoli ($E \approx 37.6$) cade in pochi secondi.

## L'attacco

Il flusso tipico: scoperta, enumerazione delle estensioni, brute force, chiamata a pagamento. Con SIPVicious:

```bash
# 1. scoperta dei server SIP nella rete
svmap 192.0.2.0/24 -p 5060-5062

# 2. enumerazione estensioni (risposte 401/403/404 diverse tradiscono l'esistenza)
svwar -e100-199 -m REGISTER 192.0.2.10

# 3. brute force della password dell'estensione trovata
svcrack -u 105 -d passwords.txt 192.0.2.10

# 4. cattura di un REGISTER per craccare offline
tcpdump -ni eth0 -w sip.pcap udp port 5060
```

Una volta ottenuta l'estensione, l'attaccante registra un softphone e fa partire INVITE verso numeri premium. Altri attacchi frequenti: **flood di INVITE** (esaurimento del proxy e delle linee), **registration hijacking** (un REGISTER che sovrascrive il contatto) e **eavesdropping** sull'RTP in chiaro, che con Wireshark (*Telephony → RTP → Play Streams*) si ascolta direttamente.

Il punto debole sistematico è la differenza di risposta: se il server risponde `404` per un'estensione inesistente e `401` per una esistente, l'enumerazione è gratuita.

## La difesa

Quattro livelli: non esporre, autenticare bene, cifrare, limitare. Prima di tutto il firewall: SIP in chiaro solo dai trunk noti, SIP su TLS aperto ai client con un limite di nuove connessioni per indirizzo. Il firewall non distingue i REGISTER: quelli li limita il proxy.

```bash {hl_lines=[8,9]}
table inet voip {
  set trunk { type ipv4_addr; flags interval; elements = { 198.51.100.0/28 } }
  set sip_flood { type ipv4_addr; flags dynamic; size 65535; }
  chain input {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    iif "lo" accept
    udp dport 5060 ip saddr @trunk accept
    tcp dport 5061 ct state new add @sip_flood { ip saddr limit rate over 5/second } drop
    tcp dport 5061 accept
    udp dport 10000-20000 accept
  }
}
```

Poi il proxy. Kamailio con `pike` contro i flood e una risposta uniforme anti-enumerazione. Il ban temporaneo con `htable` e l'obbligo di TLS per i client si aggiungono a parte, qui non ci sono:

```cfg {hl_lines=[3,5,6]}
request_route {
    if (!is_method("REGISTER|INVITE|ACK|BYE|CANCEL")) { sl_send_reply("405", "Method Not Allowed"); exit; }
    if (!pike_check_req()) { xlog("L_WARN", "flood da $si\n"); exit; }
    if (is_method("REGISTER|INVITE")) {
        if (!auth_check("$fd", "subscriber", "1")) {
            auth_challenge("$fd", "1");   # sempre 401, mai 404 su utente inesistente
            exit;
        }
    }
    if (is_method("INVITE") && !($rU =~ "^\+?[0-9]{3,15}$")) { sl_send_reply("484", "Address Incomplete"); exit; }
}
```

Sul media, **SRTP** (RFC 3711) cifra con AES e autentica con HMAC-SHA1 troncato. Le chiavi non devono viaggiare in chiaro: con SDES (RFC 4568) la chiave sta nell'SDP (`a=crypto:`) e quindi **va protetta con SIP su TLS**; con **DTLS-SRTP** (RFC 5763) la chiave nasce da un handshake DTLS sul canale media, ed è la scelta di WebRTC. Altre regole: password lunghe e generate (almeno 16 caratteri), digest SHA-256 dove i telefoni lo supportano (RFC 8760), blocco dei prefissi premium non necessari, limite di spesa e allarme sui CDR per ora e destinazione, e un SBC (*Session Border Controller*) al perimetro. Il rilevamento degli scan si integra bene in [fail2ban/CrowdSec]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}}) con i log di Kamailio.

## Lab

In un lab isolato (containerlab con due nodi, un Kamailio e un attaccante) esegui `svwar` contro il proxy prima e dopo la configurazione sopra.

1. Perché il `404` su estensione inesistente è un problema anche con password forti?
2. Una password di 10 caratteri alfanumerici ($62^{10}$ combinazioni) viene craccata offline a $10^{10}$ MD5/s. Quanto serve in media?
3. SDES su SIP UDP in chiaro: SRTP protegge il media?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<p><strong>1.</strong> Permette di costruire la lista degli utenti validi, riducendo il brute force a un solo asse e facilitando phishing e attacchi mirati. Con risposta uniforme (sempre <code>401</code>) l'attaccante non distingue.</p>
<p><strong>2.</strong> $T \approx 62^{10}/2/10^{10} \approx 4.2\times 10^{7}$ s, circa 1,3 anni con una sola GPU: ma con cento bastano cinque giorni. Con 16 caratteri casuali si passa a decine di miliardi di anni.</p>
<p><strong>3.</strong> No: la chiave SRTP viaggia nell'SDP, quindi chi sniffa il signaling la ottiene e decifra il media. SDES richiede TLS; altrimenti serve DTLS-SRTP.</p>
</details>
{{< /rawhtml >}}

## Conclusione

VoIP unisce due problemi classici: un protocollo di controllo testuale e verboso, facile da enumerare, e un flusso media in tempo reale che va cifrato end-to-end con chiavi gestite correttamente. Le difese efficaci sono poche e di buon senso: non esporre SIP a tutti, risposte uniformi, TLS + SRTP (o DTLS-SRTP), rate limiting e monitoraggio dei costi. Chi trascura il monitoraggio dei CDR scopre l'intrusione dalla fattura.

**Prossimo nella serie:** [IKEv2 e IPsec hardening]({{< relref "post/ikev2-ipsec-hardening-strongswan" >}}) · [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
