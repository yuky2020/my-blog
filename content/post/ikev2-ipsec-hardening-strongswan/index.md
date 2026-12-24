---
title: "IKEv2 e IPsec hardening: PSK, cookie e proposal con strongSwan"
description: "Come si attacca un VPN IPsec (PSK craccabile offline, aggressive mode IKEv1, half-open SA flood, downgrade degli algoritmi) e come si blinda IKEv2 con certificati, cookie, proposal rigide e PFS in strongSwan, con lab e soluzione."
slug: "ikev2-ipsec-hardening-strongswan"
date: 2026-12-17T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - VPN
    - Attacks
    - Hardening
    - Linux
keywords:
    - IKEv2
    - IPsec
    - strongSwan
    - PSK
    - ike-scan
    - perfect forward secrecy
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 7296 — Internet Key Exchange Protocol Version 2 (IKEv2)"
    description: "Lo standard IKEv2: scambio di messaggi, cookie anti-DoS, autenticazione."
    website: https://www.rfc-editor.org/rfc/rfc7296
  - title: "RFC 8247 — Algorithm Implementation Requirements and Usage Guidance for IKEv2"
    description: Algoritmi raccomandati e deprecati per IKEv2.
    website: https://www.rfc-editor.org/rfc/rfc8247
  - title: "RFC 8784 — Mixing Preshared Keys in IKEv2 for Post-quantum Security"
    description: Come aggiungere una PSK al key exchange per resistere ai computer quantistici.
    website: https://www.rfc-editor.org/rfc/rfc8784
  - title: "strongSwan documentation"
    description: Documentazione ufficiale di strongSwan e del formato swanctl.conf.
    website: https://docs.strongswan.org/docs/latest/
---

## Perché conta

IPsec è ancora il VPN site-to-site dominante: firewall, router, cloud gateway lo parlano tutti. Il [confronto con WireGuard]({{< relref "post/ipsec-vs-wireguard" >}}) mostra che la sua complessità è il prezzo della flessibilità, e la flessibilità si paga in superficie d'attacco: moltissime configurazioni reali usano una **pre-shared key (PSK)** debole, proposal di cifratura obsolete (3DES, DH group 2) o l'*aggressive mode* di IKEv1 per compatibilità con apparati vecchi.

Il piano di controllo di IPsec è **IKE** (UDP 500, e 4500 con NAT-T). Se IKE cede, i tunnel ESP non servono: l'attaccante ottiene la chiave o impedisce la negoziazione. Questo articolo guarda IKEv2 (RFC 7296) dal punto di vista di chi lo attacca e di chi lo deve configurare bene.

## Come funziona

IKEv2 stabilisce due tipi di SA: la IKE SA (protegge la negoziazione) e le CHILD SA (ESP, il traffico utente). Il minimo sono quattro messaggi:

```mermaid
sequenceDiagram
    participant I as Initiator
    participant R as Responder
    I->>R: IKE_SA_INIT (proposal, KE, Ni)
    Note over R: sotto carico: risponde COOKIE
    R->>I: IKE_SA_INIT (scelta, KE, Nr)
    Note over I,R: SKEYSEED da Diffie-Hellman, canale cifrato
    I->>R: IKE_AUTH (ID, AUTH, proposal CHILD_SA)
    R->>I: IKE_AUTH (ID, AUTH, CHILD_SA)
    Note over I,R: ESP attivo
```

I primi due messaggi sono in chiaro e servono a scegliere gli algoritmi e a scambiare i valori Diffie-Hellman ([scambio di chiavi e forward secrecy]({{< relref "post/scambio-chiavi-forward-secrecy" >}})). Il payload `AUTH` dimostra la conoscenza della chiave: una **firma** con certificato oppure un MAC calcolato con la PSK sui messaggi di `IKE_SA_INIT`.

Il punto debole della PSK è matematico. Se l'`AUTH` è un MAC sulla PSK, chi lo cattura può provare password candidate offline. Per una PSK casuale di $L$ caratteri su alfabeto di $A$ simboli, con un cracker che prova $R$ tentativi al secondo, il tempo medio è

$$t \approx \frac{A^{L}}{2R}$$

Con $A=62$, $R=10^{10}$ H/s (un piccolo cluster GPU) e $L=8$ si ha $t \approx 62^8 / (2\cdot 10^{10}) \approx 1{,}1\cdot 10^{4}$ s, circa tre ore. Con $L=20$ si superano i $10^{18}$ anni. Una PSK umana ("Azienda2024!") cade in secondi con un dizionario: l'entropia reale è molto minore di $\log_2 A^L$.

## L'attacco

**1. Aggressive mode di IKEv1.** In IKEv1 aggressive mode il responder risponde subito con l'hash che dipende dalla PSK, senza che l'initiator si sia autenticato: chiunque può raccogliere l'hash. `ike-scan` lo automatizza:

```bash
# individua gateway IKE e modalità supportate
ike-scan -M 203.0.113.1

# aggressive mode con group ID candidato, salva l'hash per il cracking
ike-scan --aggressive --id=vpn-clients --pskcrack=hash.txt 203.0.113.1

# cracking offline
psk-crack -d /usr/share/wordlists/rockyou.txt hash.txt
```

**2. Responder malevolo con IKEv2.** In IKEv2 il responder non rivela nulla prima che l'initiator mandi il proprio `AUTH`. Ma un attaccante che dirotta il traffico (rogue AP, [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}), DNS) e si finge il gateway riceve un `AUTH` calcolato con la PSK e può craccarlo offline. Con i **certificati** questo scenario non esiste: la firma non è attaccabile con un dizionario.

**3. Half-open SA flood.** Ogni `IKE_SA_INIT` con IP spoofato fa allocare al gateway uno stato e un calcolo Diffie-Hellman costoso: stessa logica di un [SYN flood]({{< relref "post/syn-flood-syn-cookies" >}}). Si verifica con `scapy`:

```python
from scapy.all import *
pkt = IP(src=RandIP(), dst="203.0.113.1")/UDP(sport=500, dport=500)/Raw(
    load=open("ike_sa_init.bin", "rb").read())   # IKE_SA_INIT catturato
send(pkt, loop=1, inter=0.001)
```

**4. Downgrade degli algoritmi.** Se il gateway accetta proposal deboli (DH group 2, 3DES, SHA-1, `null` encryption), un attaccante attivo può spingere verso la meno sicura. Il controllo si fa con `ike-scan --trans=...` provando le combinazioni.

## La difesa

**1. Certificati al posto della PSK**, emessi da una [CA interna]({{< relref "post/internal-pki-acme-step-ca" >}}); se la PSK è inevitabile, almeno 20+ caratteri casuali e una PSK diversa per ogni peer.

**2. Proposal rigide e PFS.** Si permette un solo insieme moderno (RFC 8247) e si impone Perfect Forward Secrecy anche sulle CHILD SA, così la compromissione di una chiave non apre il traffico passato. Per resistere a un attaccante quantistico futuro, vedi [crittografia post-quantum]({{< relref "post/crittografia-post-quantum" >}}) e RFC 8784.

```text {hl_lines=[4,5,9,10,13]}
# /etc/swanctl/swanctl.conf (strongSwan)
connections {
  site-a {
    version = 2
    proposals = aes256gcm16-prfsha384-x25519
    local_addrs = 203.0.113.1
    remote_addrs = 198.51.100.7
    dpd_delay = 30s
    local  { auth = pubkey; certs = gw-a.pem }
    remote { auth = pubkey; id = "C=IT, O=Example, CN=gw-b" }
    children {
      net {
        esp_proposals = aes256gcm16-x25519
        local_ts  = 10.1.0.0/16
        remote_ts = 10.2.0.0/16
        start_action = start
        dpd_action = restart
      }
    }
  }
}
```

**3. Cookie anti-DoS.** strongSwan risponde con un `COOKIE` (RFC 7296 §2.6) quando le half-open SA superano una soglia: lo stato non viene allocato finché l'initiator non prova di ricevere i pacchetti. Si regola in `strongswan.conf`:

```text {hl_lines=[3,4]}
charon {
  dos_protection = yes
  cookie_threshold = 10
  block_threshold = 5
  init_limit_half_open = 1000
}
```

**4. Filtro di rete.** UDP 500/4500 e il protocollo ESP (50) vanno aperti solo verso i peer noti, con rate limit sul resto ([rate limiting]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}})):

```bash
nft add rule inet filter input ip saddr @vpn_peers udp dport { 500, 4500 } accept
nft add rule inet filter input ip saddr @vpn_peers ip protocol esp accept
nft add rule inet filter input udp dport { 500, 4500 } limit rate 10/second accept
```

**5. Evitare IKEv1 e aggressive mode**: `version = 2` e disabilitare IKEv1 sui gateway dove possibile; un tunnel instabile da debuggare non giustifica una PSK in aggressive mode.

## Lab

Obiettivo: verificare cosa espone un gateway strongSwan di test. In [containerlab]({{< relref "post/network-security-roadmap" >}}) crea `gw`, `peer` e `attacker` e carica la configurazione sopra con una PSK `pass1234`.

1. Dall'`attacker` esegui `ike-scan -M gw`: quali trasformazioni vede?
2. Riconfigura il gateway con `auth = psk` e prova a catturare l'`AUTH` contro un responder falso: quanto impiega un dizionario a trovare la chiave?
3. Quanto durerebbe un brute force su una PSK casuale di 10 caratteri alfanumerici a $10^{10}$ H/s?

{{< rawhtml >}}
<details>
<summary>Soluzione</summary>

<p>(1) Nessuna: <code>ike-scan</code> parla IKEv1, e con <code>version = 2</code> il gateway non completa l'handshake (al massimo risponde con una notifica di errore). L'opzione <code>--ikev2</code>, sperimentale, propone algoritmi vecchi e riceve <code>NO_PROPOSAL_CHOSEN</code>. Un gateway che accettasse ancora IKEv1 mostrerebbe invece la trasformazione scelta, per esempio 3DES/SHA-1.</p>
<p>(2) <code>pass1234</code> sta in qualunque wordlist: il cracking richiede secondi. Passando a certificati (<code>auth = pubkey</code>) non c'è alcun segreto da attaccare offline.</p>
<p>(3) $t \approx 62^{10} / (2\cdot 10^{10}) \approx 4{,}2\cdot 10^{7}$ s, circa 1,3 anni di media: accettabile, ma con $L=20$ il problema scompare. La PSK deve comunque essere casuale e non una parola.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un VPN IPsec sicuro è soprattutto una questione di scelte, non di algoritmi esotici: IKEv2, certificati, un solo proposal moderno con PFS, cookie attivi e UDP 500/4500 aperte solo ai peer. La PSK è il primo anello debole da eliminare; per i tunnel in chiaro leggeri come [GRE e IP-in-IP]({{< relref "post/gre-ipip-tunnel-security" >}}), IPsec resta la protezione standard.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
