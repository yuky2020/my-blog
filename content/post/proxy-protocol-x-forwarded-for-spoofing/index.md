---
title: "X-Forwarded-For e PROXY protocol: chi è davvero il client?"
description: "Dietro un reverse proxy l'indirizzo del client è solo un dato scritto da qualcuno. Come si falsificano X-Forwarded-For e PROXY protocol per aggirare allowlist e rate limit, e come configurare nginx, HAProxy e nftables per fidarsi solo dell'edge."
slug: "proxy-protocol-x-forwarded-for-spoofing"
date: 2026-12-25T09:00:00+02:00
lastmod: 2026-12-25T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Firewall
keywords:
    - X-Forwarded-For
    - PROXY protocol
    - reverse proxy
    - set_real_ip_from
    - nginx
    - HAProxy
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 7239 — Forwarded HTTP Extension"
    description: "La versione standard di X-Forwarded-For, con una sezione sulla validità e integrità dell'header."
    website: https://datatracker.ietf.org/doc/html/rfc7239
  - title: "The PROXY protocol, Versions 1 & 2"
    description: "La specifica di HAProxy: formato testuale e binario, e obblighi di chi riceve l'header."
    website: https://www.haproxy.org/download/1.8/doc/proxy-protocol.txt
  - title: "nginx — Module ngx_http_realip_module"
    description: "Documentazione ufficiale di set_real_ip_from, real_ip_header e real_ip_recursive."
    website: https://nginx.org/en/docs/http/ngx_http_realip_module.html
  - title: "MDN — X-Forwarded-For"
    description: "Come scegliere l'indirizzo giusto dalla lista e quando nessuno è affidabile."
    website: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-For
---

## Perché conta

Molti controlli partono da una domanda semplice: da quale indirizzo arriva la richiesta? La usano le
allowlist di `/admin`, il [rate limiting]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}}) sul
login, i ban automatici e le correlazioni del [SIEM]({{< relref "post/siem-log-correlation" >}}).

Finché il client si collega direttamente, la risposta la dà TCP: per completare l'handshake bisogna
ricevere i pacchetti di ritorno, quindi falsificare l'indirizzo di una connessione è molto difficile.
Con un reverse proxy o un load balancer davanti, però, il server vede solo l'indirizzo del proxy.
Quello del client arriva come **testo**, dentro un header. E un testo può scriverlo chiunque.

## Come funziona

Ci sono due modi comuni per trasportare l'indirizzo originale:

- **`X-Forwarded-For`** (XFF) è un header HTTP. Ogni proxy aggiunge in coda l'indirizzo di chi si è
  collegato a lui. La versione standard è `Forwarded`, definita nella RFC 7239.
- **PROXY protocol** lavora un livello più in basso: il proxy invia una riga (v1) o un blocco binario
  (v2) all'inizio della connessione TCP, prima di qualunque altro dato. Funziona quindi anche con TLS
  passante, SMTP o database.

```mermaid
flowchart LR
    A["Client 127.0.0.10<br/>invia XFF: 10.0.0.5"] -->|"via normale"| E["Edge 127.0.0.2"]
    E -->|"XFF: 10.0.0.5, 127.0.0.10"| B["Backend 127.0.0.1"]
    A -->|"via diretta<br/>XFF: 10.0.0.5"| B
    B --> D{"Chi ha scritto<br/>l'indirizzo?"}
    D -->|"l'edge"| OK["affidabile"]
    D -->|"il client"| NO["falsificabile"]
```

La lista XFF si legge da **destra**. Se è $x_1, x_2, \dots, x_k$ e davanti al backend ci sono $n$ proxy
fidati, ognuno dei quali aggiunge un elemento, l'indirizzo da usare è

$$x_{client} = x_{k-n+1}$$

Con un solo proxy è l'ultimo elemento. Tutto ciò che sta più a sinistra è arrivato già scritto dal
client. La formula vale solo se il backend è raggiungibile **esclusivamente** attraverso quei proxy:
sulla via diretta nessun elemento è affidabile.

## L'attacco

Ecco una configurazione nginx che si trova spesso, di solito nata per "far tornare gli IP giusti nei
log":

```nginx {hl_lines=[3,4]}
server {
    listen 127.0.0.1:8081;
    set_real_ip_from 0.0.0.0/0;          # ci si fida di chiunque
    real_ip_header X-Forwarded-For;
    real_ip_recursive on;

    location / { return 200 "ip=$remote_addr peer=$realip_remote_addr\n"; }
    location /admin {
        allow 10.0.0.0/8;                # "solo rete interna"
        deny all;
        try_files /nope @admin;
    }
    location @admin { return 200 "admin ip=$remote_addr\n"; }
}
```

Con `real_ip_recursive on` nginx scorre la lista da destra saltando gli indirizzi fidati. Qui sono
fidati tutti, quindi arriva fino al primo, quello scelto dal client. Provalo solo su sistemi tuoi o con
autorizzazione:

```bash
curl --interface 127.0.0.10 http://127.0.0.1:8081/admin                                    # 403
curl --interface 127.0.0.10 -H 'X-Forwarded-For: 10.0.0.5' http://127.0.0.1:8081/admin     # admin ip=10.0.0.5
```

Passare dall'edge non aiuta: il backend riceve `10.0.0.5, 127.0.0.10` e sceglie comunque il primo.
Lo stesso trucco svuota il rate limiting. Nel lab, con un limite di una richiesta al minuto per IP, cinque
login consecutivi danno `200 503 503 503 503`; cambiando XFF a ogni richiesta danno cinque `200`.

Il PROXY protocol ha lo stesso problema. Se la porta che lo accetta è raggiungibile da chiunque, basta
scrivere la riga a mano, o lasciarlo fare a `curl` (dalla 8.2):

```bash
printf 'PROXY TCP4 10.0.0.5 127.0.0.1 40000 8083\r\nGET / HTTP/1.0\r\n\r\n' | nc 127.0.0.1 8083
curl --haproxy-clientip 10.0.0.5 http://127.0.0.1:8083/
```

C'è anche un danno più discreto: nei log finisce l'indirizzo falso. Chi indaga insegue un innocente, e
un ban automatico può essere usato per bloccare qualcun altro.

## La difesa

**1. L'edge riscrive, non aggiunge.** Il primo proxy esposto a Internet non ha motivo di conservare
l'XFF ricevuto. `$proxy_add_x_forwarded_for` accoda, `$remote_addr` sostituisce:

```nginx {hl_lines=[4]}
location / {
    proxy_pass http://127.0.0.1:8082;
    proxy_bind 127.0.0.2;                # serve solo nel lab: sorgente fissa dell'edge
    proxy_set_header X-Forwarded-For $remote_addr;
}
```

Se davanti all'edge c'è una CDN, l'edge deve prima ricavare il client con `set_real_ip_from` limitato
agli intervalli pubblicati dalla CDN; altrimenti inoltrerebbe l'indirizzo della CDN.

**2. Il backend si fida solo dell'edge.** Si elencano gli indirizzi esatti, non "tutta la rete privata":

```nginx {hl_lines=[3]}
server {
    listen 127.0.0.1:8082;
    set_real_ip_from 127.0.0.2;
    real_ip_header X-Forwarded-For;
    real_ip_recursive on;
    location / { return 200 "ip=$remote_addr peer=$realip_remote_addr\n"; }
}
```

**3. Con il PROXY protocol si filtra la sorgente.** La specifica è esplicita: chi riceve deve essere
configurato per aspettarsi sempre l'header, senza provare a indovinare se c'è, e dovrebbe accettarlo
solo da proxy fidati. In HAProxy la condizione si scrive così:

```haproxy {hl_lines=[3]}
frontend app
    bind 127.0.0.1:7001
    tcp-request connection expect-proxy layer4 if { src 127.0.0.2 }
    http-request return status 200 content-type text/plain lf-string "ip=%[src]\n"
```

Un client qualsiasi che invia l'header riceve un `400`, perché per lui quei byte sono HTTP non valido.
In nginx, invece, `listen ... proxy_protocol` legge l'header da **chiunque**. `set_real_ip_from` decide
solo se copiarlo in `$remote_addr`: la variabile `$proxy_protocol_addr` contiene sempre il valore
dichiarato, anche se falso. Non usarla per decisioni di sicurezza.

**4. Il firewall chiude la via diretta.** È la difesa che rende vere le altre:

```nft {hl_lines=[8,9]}
table inet backend {
    set edge {
        type ipv4_addr
        elements = { 127.0.0.2 }
    }
    chain input {
        type filter hook input priority filter; policy accept;
        tcp dport 8081-8084 ip saddr != @edge counter reject with tcp reset
        tcp dport 8081-8084 meta nfproto ipv6 counter reject with tcp reset
    }
}
```

La seconda regola non è superflua: `ip saddr` riguarda solo IPv4, e senza di essa un backend in ascolto
anche su IPv6 resterebbe scoperto.

Un indirizzo fidato non basta quando è **condiviso**. Gli intervalli di una CDN servono tutti i suoi
clienti, compreso chi la usa per raggiungere il tuo backend con una propria configurazione. Lì serve
un'autenticazione dell'edge, per esempio [mTLS]({{< relref "post/mtls-service-to-service" >}}). E
un'area `/admin` protetta solo dall'indirizzo sorgente resta fragile: l'IP è un segnale, non un'identità.

## Lab

Su Linux tutta la rete `127.0.0.0/8` risponde in locale, quindi bastano nginx e `curl`: `127.0.0.10` è il
client, `127.0.0.2` l'edge, `127.0.0.1` il backend.

1. Avvia i server sulle porte 8081 e 8082 e, sull'edge, un proxy verso 8082 che usa
   `$proxy_add_x_forwarded_for`. Invia XFF `10.0.0.5` direttamente e attraverso l'edge: che IP vede il
   backend corretto?
2. Aggiungi `listen 127.0.0.1:8084 proxy_protocol` con `set_real_ip_from 127.0.0.2` e
   `real_ip_header proxy_protocol`. Stampa `$remote_addr` e `$proxy_protocol_addr` mentre falsifichi
   l'header.
3. Un backend sta dietro una CDN e un edge, che accodano entrambi. Riceve
   `10.0.0.5, 198.51.100.7, 203.0.113.20`. Qual è il client?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<ol>
<li>In entrambi i casi <code>127.0.0.10</code>. Sulla via diretta il peer non è fidato e l'header viene
ignorato. Attraverso l'edge la lista è <code>10.0.0.5, 127.0.0.10</code>: nginx parte da destra e si ferma
al primo indirizzo non fidato, che è quello vero.</li>
<li><code>$remote_addr</code> vale <code>127.0.0.10</code>, mentre <code>$proxy_protocol_addr</code> vale
<code>10.0.0.5</code>: il valore falso è comunque disponibile alla configurazione. Senza header PROXY la
connessione viene chiusa e il log riporta <code>broken header ... while reading PROXY protocol</code>.</li>
<li>I proxy fidati sono due e gli elementi tre, quindi la posizione è 3 − 2 + 1 = 2:
<code>198.51.100.7</code>. L'elemento <code>203.0.113.20</code> è la CDN, aggiunta dall'edge;
<code>10.0.0.5</code> l'ha scritto il client. Il risultato vale solo se nessuno può saltare la CDN.</li>
</ol>
</details>
{{< /rawhtml >}}

Per il monitoraggio, registra sempre due campi: `$remote_addr` e `$realip_remote_addr`, il peer TCP
reale. Un peer che non è l'edge significa che qualcuno ha trovato la via diretta.

## Conclusione

L'indirizzo del client dietro un proxy è una dichiarazione, e vale quanto chi la fa. Le regole sono
poche: l'edge riscrive l'header, il backend si fida di indirizzi precisi, la lista si legge da destra e il
firewall impedisce di saltare il proxy. Per un primo controllo basta un `curl` con un XFF inventato: se
l'indirizzo falso compare nei log come client, hai trovato il problema.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
