---
title: "TLS fingerprinting con JA3 e JA4: riconoscere il client senza decifrare"
description: "Il ClientHello TLS viaggia in chiaro e rivela quale libreria lo ha generato. Come funzionano JA3 e JA4, perché la randomizzazione delle estensioni ha rotto JA3, come imitare un browser e come usare gli hash in Zeek e Suricata per individuare malware e C2 cifrati."
slug: "tls-fingerprinting-ja3-ja4"
date: 2026-12-10T09:00:00+02:00
lastmod: 2026-12-10T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Packet Analysis
    - IDS/IPS
keywords:
    - JA3
    - JA4
    - TLS fingerprinting
    - ClientHello
    - GREASE
    - Zeek
    - Suricata
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 8446 — TLS 1.3"
    description: Specifica di TLS 1.3, con il formato del messaggio ClientHello e delle estensioni.
    website: https://www.rfc-editor.org/rfc/rfc8446
  - title: "RFC 8701 — GREASE per TLS"
    description: Valori riservati inseriti a caso nel ClientHello per evitare l'ossificazione del protocollo.
    website: https://www.rfc-editor.org/rfc/rfc8701
  - title: "Salesforce JA3"
    description: Specifica e implementazioni di riferimento del fingerprint JA3.
    website: https://github.com/salesforce/ja3
  - title: "FoxIO JA4+"
    description: Famiglia di fingerprint JA4 (TLS, HTTP, SSH...) con specifica tecnica e script per Zeek e Wireshark.
    website: https://github.com/FoxIO-LLC/ja4
---

## Perché conta

Con TLS 1.3 quasi tutto il traffico è cifrato, e con [Encrypted Client Hello]({{< relref "post/encrypted-client-hello" >}}) anche l'SNI sta per sparire. Eppure il primo messaggio dell'handshake, il **ClientHello**, viaggia ancora in chiaro e contiene scelte che dipendono dalla libreria TLS e dalla sua configurazione: suite offerte, estensioni, curve, ordine. Due programmi diversi (Chrome, `curl`, un implant scritto in Go) producono ClientHello diversi anche quando parlano con lo stesso server.

Il **fingerprinting TLS** trasforma questi campi in un hash corto. Il vantaggio per la difesa è che non serve decifrare nulla (a differenza della [TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}})): basta un sensore passivo come [Zeek]({{< relref "post/zeek-network-security-monitoring" >}}) o [Suricata]({{< relref "post/ids-ips-suricata" >}}) per segnalare "questo client dice di essere un browser ma ha l'impronta di una libreria Python".

## Come funziona

**JA3** concatena cinque campi del ClientHello, separando i valori con `-` e i campi con `,`, e ne calcola l'MD5:

```
SSLVersion,Ciphers,Extensions,EllipticCurves,EllipticCurvePointFormats
771,4865-4866-4867-49195,0-23-65281-10-11-35-16-5-13-18-51-45-43,29-23-24,0
```

I valori GREASE (RFC 8701, del tipo `0x0a0a`, `0x1a1a`...) vengono scartati prima dell'hash. Il limite di JA3 è l'**ordine**: l'hash dipende dalla sequenza esatta delle estensioni. Da Chrome 110 il browser la permuta a ogni connessione. Con $k$ estensioni le sequenze possibili sono $k!$; per $k = 16$ sono

$$
16! \approx 2{,}1 \times 10^{13}
$$

hash JA3 diversi per lo stesso identico browser, e la blocklist di hash diventa inutilizzabile.

**JA4** risolve il problema: ordina suite ed estensioni prima di calcolare l'hash, e antepone una parte in chiaro leggibile.

```
t13d1516h2_8daaf6152771_b186095e22b6
│││ ││││ └ ALPN (h2)       │            └ hash delle estensioni ordinate + signature algorithms
│││ │││└ numero di estensioni  └ hash (12 hex di SHA-256) delle suite ordinate
│││ ││└ numero di suite
││└ SNI presente (d) o assente (i)
│└ versione TLS (13)
└ protocollo: t = TCP, q = QUIC
```

```mermaid
flowchart LR
    C[Client: libreria TLS] -->|ClientHello in chiaro| S[Sensore passivo]
    S --> P[Parser: suite, estensioni, curve, ALPN]
    P --> J3[JA3: MD5 dei campi in ordine]
    P --> J4[JA4: campi ordinati + prefisso leggibile]
    J3 --> L[(Log Zeek / eve.json)]
    J4 --> L
    L --> R[Confronto con baseline o blocklist]
```

## L'attacco

Il fingerprint non è un'autenticazione: lo controlla chi scrive il client. Due scenari reali:

1. **Malware con libreria TLS diversa dal browser.** Un loader scritto in Go o Python ha un'impronta stabile, riconoscibile e condivisa da tutti gli esemplari: ottimo per la detection.
2. **Imitazione del browser.** Strumenti come `utls` (Go) o `curl-impersonate` riproducono byte per byte il ClientHello di Chrome o Firefox, anche per aggirare i WAF che bloccano le librerie note.

Per vedere la propria impronta basta catturare un handshake e leggere i campi con `tshark` (JA4 richiede Wireshark 4.2 o successivo):

```bash
sudo tcpdump -i eth0 -w hello.pcap 'tcp port 443' &
curl -s https://example.org >/dev/null; sleep 1; kill %1

tshark -r hello.pcap -Y 'tls.handshake.type == 1' \
  -T fields -e tls.handshake.extensions_server_name \
            -e tls.handshake.ja3 -e tls.handshake.ja4
```

Ripetendo con `curl-impersonate-chrome` l'impronta JA4 cambia e avvicina quella di un browser vero: dimostrazione pratica del fatto che il fingerprint va trattato come **indizio**, non come prova.

## La difesa

Si raccolgono gli hash e si incrociano con il contesto: SNI, User-Agent HTTP (se visibile), ASN di destinazione. In Zeek, con il pacchetto JA4 di FoxIO, ogni riga di `ssl.log` riceve il campo `ja4`; poi si cerca chi si dichiara browser ma ha un'impronta anomala. In Suricata (7.x con JA3 abilitato in `suricata.yaml`: `app-layer.protocols.tls.ja3-fingerprints: yes`) si scrive una regola sull'hash:

```bash {hl_lines=[3,4]}
# /etc/suricata/rules/local.rules
alert tls $HOME_NET any -> $EXTERNAL_NET 443 (msg:"LOCAL Client TLS non-browser da server"; \
    ja3.hash; content:"<HASH_DELLA_LIBRERIA_INTERNA_NON_AMMESSA>"; \
    flowbits:set,tls.nonbrowser; sid:9100301; rev:1;)
```

E un'analisi di baseline su `ssl.log` per elencare gli hash più rari per host:

```bash {hl_lines=[2]}
zeek-cut id.orig_h ja4 server_name < ssl.log \
  | sort | uniq -c | sort -n | head -20
```

Regole pratiche: tratta l'hash come **feature** da combinare (SNI, frequenza, [beaconing]({{< relref "post/netflow-ipfix-flow-analysis" >}})), costruisci la baseline dei software leciti dell'organizzazione prima di fare allow/deny, usa JA4 e non JA3 per i browser moderni, e non bloccare mai in base al solo fingerprint: i falsi positivi (aggiornamenti di librerie) sono frequenti.

## Lab

Esercizio: in un lab con due VM, genera traffico verso lo stesso sito con `curl`, `python3 -c "import urllib.request..."` e un browser. Cattura con `tcpdump`, estrai gli hash con `tshark` e rispondi: (1) quanti JA3 diversi produce il browser in 10 connessioni consecutive? (2) E quanti JA4? (3) Quale campo del ClientHello distingue più facilmente `curl` da Python?

{{< rawhtml >}}
<details><summary>Soluzione</summary>

<p>(1) Con un Chrome recente il JA3 cambia quasi a ogni connessione (la permutazione delle estensioni è casuale), quindi si osservano fino a 10 hash diversi su 10 connessioni; con Firefox, che non permuta, l'hash è stabile. (2) Il JA4 resta identico su tutte le connessioni perché suite ed estensioni sono ordinate prima dell'hash: è proprio il motivo per cui JA4 è preferibile. (3) Di solito l'<strong>ALPN</strong> e il numero di suite: <code>curl</code> offre <code>h2,http/1.1</code> e molte suite moderne, mentre <code>urllib</code> non offre ALPN per HTTP/2 e usa la lista di default di OpenSSL, per cui il prefisso leggibile di JA4 (<code>t13d..h1</code> contro <code>..h2</code>) li separa a colpo d'occhio.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il fingerprinting TLS è una delle poche fonti di visibilità che sopravvivono alla cifratura: costa poco, è passivo e si integra con Zeek e Suricata. Ma è una firma dichiarata dal client, quindi imitabile; l'ordine delle estensioni ha già fatto invecchiare JA3, e JA4 è più robusto proprio perché normalizza ciò che il client può variare a piacere. Usalo come segnale di contesto in una pipeline di detection, mai come unico criterio di blocco.

**Prossimo nella serie:** … · [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
