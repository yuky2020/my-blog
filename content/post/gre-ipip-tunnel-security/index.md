---
title: "Tunnel GRE e IP-in-IP: perché non sono una VPN e come metterli in sicurezza"
description: "GRE e IP-in-IP incapsulano senza autenticare né cifrare: spoofing dell'outer header, bypass dei filtri anti-spoofing e tunnel di default del kernel. Come difenderli con IPsec, nftables e sysctl."
slug: "gre-ipip-tunnel-security"
date: 2026-12-11T09:00:00+02:00
lastmod: 2026-12-11T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - VPN
    - Firewall
    - Hardening
    - Linux
keywords:
    - GRE
    - IP-in-IP
    - tunnel
    - IPsec
    - encapsulation
    - spoofing
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 2784 — Generic Routing Encapsulation (GRE)"
    description: Definizione di GRE; la sezione Security Considerations ammette l'assenza di autenticazione e suggerisce IPsec.
    website: https://www.rfc-editor.org/rfc/rfc2784
  - title: "RFC 2890 — Key and Sequence Number Extensions to GRE"
    description: Il campo Key non è un meccanismo di sicurezza, solo un identificatore di flusso.
    website: https://www.rfc-editor.org/rfc/rfc2890
  - title: "RFC 2003 — IP Encapsulation within IP"
    description: Il tunnel IP-in-IP (protocollo 4) e la gestione del TTL.
    website: https://www.rfc-editor.org/rfc/rfc2003
  - title: "RFC 4301 — Security Architecture for the Internet Protocol"
    description: Architettura IPsec usata per proteggere il traffico incapsulato.
    website: https://www.rfc-editor.org/rfc/rfc4301
---

## Perché conta

GRE ([RFC 2784](https://www.rfc-editor.org/rfc/rfc2784)) e IP-in-IP ([RFC 2003](https://www.rfc-editor.org/rfc/rfc2003)) sono ovunque: collegano sedi, trasportano multicast e routing dinamico, fanno da base per overlay come [VXLAN]({{< relref "post/vxlan-evpn-overlay-security" >}}) e per molte configurazioni SD-WAN. Il problema è che molti li trattano come una "VPN": non lo sono. Non cifrano, non autenticano il peer, non proteggono dal replay. Chi riesce a spedire un pacchetto IP con protocollo 47 (GRE) o 4 (IP-in-IP) verso l'endpoint **inietta traffico nella rete interna** scavalcando i controlli sul perimetro. Il tema si aggancia a [BCP 38 e uRPF]({{< relref "post/anti-spoofing-bcp38-urpf" >}}) e alle differenze tra [IPsec e WireGuard]({{< relref "post/ipsec-vs-wireguard" >}}).

## Come funziona

Il tunnel antepone un *outer header* IP al pacchetto originale (*inner*). L'endpoint rimuove l'outer e instrada l'inner come se fosse arrivato dall'interfaccia del tunnel. Il solo "controllo" è che l'outer abbia sorgente e destinazione attese, cioè due indirizzi che un attaccante può falsificare.

```mermaid
sequenceDiagram
    participant A as Attaccante (spoof src = peer)
    participant E as Endpoint GRE (203.0.113.1)
    participant L as LAN interna
    A->>E: IP(src=198.51.100.7, dst=203.0.113.1, proto=47) / GRE / IP(src=10.0.0.5, dst=10.1.1.10)
    E->>E: decapsula: nessuna autenticazione
    E->>L: inoltra inner 10.0.0.5 → 10.1.1.10
    Note over A,L: la risposta non torna all'attaccante (attacco cieco),<br/>ma UDP, DNS e comandi one-way funzionano
```

L'overhead riduce l'MTU utile. Con outer IPv4 da 20 byte e GRE da 4 (8 con `Key`, [RFC 2890](https://www.rfc-editor.org/rfc/rfc2890)):

$$\text{MTU}_{inner} = M - 20 - h_{GRE}, \qquad M = 1500,\ h_{GRE}=4 \Rightarrow 1476$$

Se si aggiunge ESP in transport mode (circa 36 byte tra header, IV, padding e ICV con AES-GCM) l'MTU scende a circa 1440: un valore sbagliato porta a frammentazione, vedi [frammentazione IP]({{< relref "post/ip-fragmentation-attacks" >}}).

## L'attacco

Il campo `Key` di GRE **non è** una password: è in chiaro e serve a distinguere i flussi. Un attaccante che conosce (o indovina) gli indirizzi dei peer costruisce il pacchetto con scapy:

```python
from scapy.all import IP, GRE, UDP, DNS, DNSQR, send

inner = IP(src="10.0.0.5", dst="10.1.1.10") / UDP(dport=53) / DNS(rd=1, qd=DNSQR(qname="intranet.corp"))
outer = IP(src="198.51.100.7", dst="203.0.113.1") / GRE(key_present=1, key=42)
send(outer / inner, iface="eth0")
```

Il firewall perimetrale vede solo il protocollo 47 verso un endpoint autorizzato e lascia passare; il filtro `rp_filter` sull'inner non scatta se la rotta verso `10.0.0.5` passa proprio per `gre1`. Un secondo problema riguarda il kernel Linux: caricando i moduli `ipip`, `sit`, `ip6_tunnel` o `ip_gre` compaiono dispositivi di fallback (`tunl0`, `sit0`, `gre0`) che **decapsulano pacchetti da qualsiasi sorgente** verso qualsiasi destinazione locale, anche se nessun tunnel è configurato.

```bash
$ lsmod | grep -E 'ipip|ip_gre'
$ ip -d link show tunl0
$ sysctl net.core.fb_tunnels_only_for_init_net
```

## La difesa

Tre livelli, da combinare: cifrare e autenticare il tunnel, filtrare i protocolli, chiudere i fallback.

**1. IPsec sopra GRE** (transport mode, strongSwan), così solo chi possiede la chiave inietta traffico:

```ini
# /etc/swanctl/swanctl.conf
connections {
  gre-protect {
    local_addrs  = 203.0.113.1
    remote_addrs = 198.51.100.7
    proposals    = aes256gcm16-prfsha384-ecp384
    local  { auth = psk; id = hq }
    remote { auth = psk; id = branch }
    children {
      gre {
        mode = transport
        local_ts  = 203.0.113.1[gre]
        remote_ts = 198.51.100.7[gre]
        esp_proposals = aes256gcm16-ecp384
        start_action = start
      }
    }
  }
}
```

**2. nftables**: il protocollo 47 e 4 solo dal peer, ESP/IKE ammessi, il resto scartato:

```nft {hl_lines=[4,5,8]}
table inet tunnel_guard {
  chain input {
    type filter hook input priority 0; policy accept;
    ip saddr 198.51.100.7 ip protocol { gre, esp } accept
    udp dport { 500, 4500 } ip saddr 198.51.100.7 accept
    ip protocol { gre, ipip, ipv6 } counter log prefix "tunnel-drop " drop
  }
  chain forward {
    type filter hook forward priority 0; policy drop;
    iifname "gre1" ip saddr 10.0.0.0/24 ip daddr 10.1.1.0/24 tcp dport 443 accept
    ct state established,related accept
  }
}
```

Con IPsec in transport mode la regola più robusta è accettare GRE **solo se arrivato via ESP**: in nftables si usa `meta ipsec exists` insieme al match sul protocollo. **3. Sysctl**: niente tunnel di fallback e `rp_filter` attivo sull'interfaccia del tunnel.

```bash
# /etc/sysctl.d/90-tunnels.conf
net.core.fb_tunnels_only_for_init_net = 2
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.gre1.rp_filter = 1
```

Infine, se l'unico scopo è cifrare tra due sedi, valutate direttamente [WireGuard]({{< relref "post/wireguard-vpn" >}}), che autentica per chiave pubblica. Per overlay più grandi, [OpenSASE](https://github.com/yuky2020/opensase) mostra un approccio con tunnel autenticati.

## Lab

Con due namespace e `ip netns`, creare un tunnel GRE tra `ns-a` e `ns-b`, poi da un terzo namespace `ns-x` inviare con scapy un pacchetto GRE con `src` falsificato.

1. Dimostrare che il pacchetto interno arriva in `ns-b`.
2. Aggiungere la regola nftables che lo impedisce **senza** IPsec.
3. Spiegare perché la regola 2 non basta contro un attaccante che controlla davvero l'indirizzo del peer.

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<p>1. Con <code>ip netns exec ns-b tcpdump -ni gre1 icmp</code> si vede l'inner in arrivo, e <code>ip -s link show gre1</code> incrementa gli RX packets: il decapsulatore non verifica chi ha mandato l'outer.</p>
<p>2. <code>nft add rule inet tunnel_guard input ip saddr != 198.51.100.7 ip protocol gre drop</code> blocca l'attaccante che non ha l'IP del peer.</p>
<p>3. Il filtro sull'indirizzo sorgente è un controllo di <em>provenienza</em>, non di <em>identità</em>: se l'attaccante è sullo stesso segmento o dietro un router che non applica BCP 38, falsifica l'outer e passa. Solo IPsec (o WireGuard) lega il pacchetto a una chiave segreta.</p>
</details>
{{< /rawhtml >}}

## Conclusione

GRE e IP-in-IP sono ottimi per **trasportare**, pessimi per **proteggere**. Regole pratiche: mai esporre protocollo 47/4 a Internet senza IPsec, accettare i tunnel solo dai peer noti, disattivare i tunnel di fallback del kernel e applicare nel `forward` le stesse policy che si applicherebbero a una LAN. Un tunnel non cifrato resta un cavo: chi riesce a collegarsi, ci passa.
