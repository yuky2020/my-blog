---
title: "Trasferimenti di zona DNS: chiudere AXFR con TSIG e TLS"
description: "Un AXFR lasciato aperto consegna in una sola query l'inventario completo dei tuoi host. Come funziona il trasferimento di zona, perché il secondario è spesso l'anello debole e come proteggerlo con TSIG e XoT."
slug: "dns-zone-transfer-axfr-tsig"
date: 2026-12-24T09:00:00+02:00
lastmod: 2026-12-24T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - DNS Security
    - Attacks
    - Hardening
keywords:
    - AXFR
    - IXFR
    - TSIG
    - zone transfer
    - XoT
    - BIND
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 5936 — DNS Zone Transfer Protocol (AXFR)"
    description: "La specifica di AXFR: formato della risposta, SOA in apertura e chiusura, trasporto su TCP."
    website: https://www.rfc-editor.org/rfc/rfc5936.html
  - title: "RFC 8945 — Secret Key Transaction Authentication for DNS (TSIG)"
    description: "Firma HMAC dei messaggi DNS con chiave condivisa, finestra temporale e codici di errore."
    website: https://www.rfc-editor.org/rfc/rfc8945.html
  - title: "RFC 9103 — DNS Zone Transfer over TLS"
    description: "XoT: trasferimenti di zona cifrati, con autenticazione del server e autorizzazione del client."
    website: https://www.rfc-editor.org/info/rfc9103/
  - title: "BIND 9 — Security Configurations"
    description: "La documentazione ufficiale di BIND su ACL, TSIG e chiavi."
    website: https://bind9.readthedocs.io/en/v9.20.30/chapter7.html
---

## Perché conta

Una zona DNS è pubblica un nome alla volta: chi conosce `www.example.test` può chiederne l'indirizzo,
ma non può chiedere "dammi tutto". Il **trasferimento di zona** è l'eccezione: esiste per copiare
l'intera zona dal server primario ai secondari. Se risponde a chiunque, una sola query restituisce
l'inventario completo: la VPN, il vecchio Jenkins mai spento, il database di staging con il suo
indirizzo privato.

Non è una compromissione, ma accorcia la ricognizione, la prima fase della
[Cyber Kill Chain]({{< relref "post/cyber-kill-chain-network-defense" >}}): niente brute force dei
nomi, niente [scansioni]({{< relref "post/port-scanning-nmap-detection" >}}) alla cieca, solo una
connessione TCP dall'aspetto regolare. C'è poi il rischio opposto: se il secondario non autentica il
primario, chi sta sul percorso può consegnargli una zona *falsa*, che verrà servita come autentica.

## Come funziona

Il secondario segue il numero seriale nel record SOA. Quando il primario cambia la zona invia un
**NOTIFY**; il secondario confronta il seriale e, se è più recente, chiede la zona intera (**AXFR**) o
solo le differenze (**IXFR**). AXFR viaggia su TCP e la risposta comincia e finisce con lo stesso
record SOA, che fa da segnale di fine trasferimento.

```mermaid
sequenceDiagram
    participant P as Primario ns1
    participant S as Secondario ns2
    participant A as Attaccante
    P->>S: NOTIFY example.test
    S->>P: query SOA
    P-->>S: SOA seriale 2026122401
    S->>P: AXFR firmato con TSIG
    P-->>S: SOA, tutti i record, SOA
    A->>P: AXFR senza chiave
    P-->>A: rifiutato
    A->>S: AXFR senza chiave
    S-->>A: zona completa, se il secondario non ha ACL
```

**TSIG** (RFC 8945) autentica questi messaggi con una chiave condivisa. Semplificando, a ogni
messaggio $m$ si aggiunge un record con

$$MAC = \text{HMAC-SHA256}(K,\ m \parallel \text{nome chiave} \parallel \text{algoritmo} \parallel t \parallel \text{fudge})$$

e il destinatario accetta solo se il MAC coincide e se il proprio orologio rispetta
$|t_{locale} - t| \le \text{fudge}$. Il valore raccomandato è 300 secondi: limita il replay, ma rende
[NTP]({{< relref "post/ntp-security-nts" >}}) una dipendenza del DNS. Come ogni
[HMAC]({{< relref "post/hmac-autenticazione-messaggi" >}}), TSIG garantisce integrità e origine,
**non** riservatezza: la zona passa comunque in chiaro.

## L'attacco

Si elencano i name server della zona e si prova l'AXFR su **ognuno**, non solo sul primo. Usa questi
comandi solo su zone tue o con autorizzazione:

```bash
ZONA=example.test
for ns in $(dig +short NS "$ZONA"); do
    echo "== $ns"
    dig @"$ns" "$ZONA" AXFR +noall +answer +time=3 +tries=1
done
```

Contro un BIND 9.18 senza la direttiva `allow-transfer`, nel lab di questo articolo la risposta è
stata:

```text {hl_lines=[4,5]}
example.test.             300 IN SOA ns1.example.test. hostmaster.example.test. 2026122401 ...
example.test.             300 IN NS  ns1.example.test.
example.test.             300 IN NS  ns2.example.test.
db-staging.example.test.  300 IN A   10.20.0.15
jenkins-old.example.test. 300 IN A   192.0.2.44
ns1.example.test.         300 IN A   192.0.2.53
...
;; XFR size: 10 records (messages 1, bytes 315)
```

Il default è la trappola: BIND 9.18 trasferisce a chiunque se non gli si dice altro, mentre la
documentazione dei rami più recenti indica i trasferimenti in uscita come disabilitati finché
`allow-transfer` non è impostato. Dichiararlo sempre toglie il dubbio.

L'errore più comune è un altro: il primario è chiuso, il **secondario** no. Ha gli stessi dati, risponde
alla stessa query, e spesso lo gestisce un altro team o un fornitore esterno.

## La difesa

Si genera una chiave **per ogni coppia di server**, così revocarne una non tocca le altre:

```bash
umask 077
tsig-keygen -a hmac-sha256 xfr-ns1-ns2 > xfr-ns1-ns2.key   # poi su entrambi, via canale sicuro
```

Sul primario si autorizza la chiave, non l'indirizzo IP:

```conf {hl_lines=[6,8]}
include "/etc/bind/xfr-ns1-ns2.key";

zone "example.test" {
    type primary;
    file "/etc/bind/db.example.test";
    allow-transfer { key xfr-ns1-ns2; };
    notify explicit;
    also-notify { 198.51.100.53 key xfr-ns1-ns2; };
};
```

Sul secondario la chiave firma le richieste, e la zona non riparte verso nessun altro:

```conf {hl_lines=[6,7]}
include "/etc/bind/xfr-ns1-ns2.key";

zone "example.test" {
    type secondary;
    file "/var/cache/bind/db.example.test";
    primaries { 192.0.2.53 key xfr-ns1-ns2; };
    allow-transfer { none; };
};
```

Attenzione a `allow-transfer { 198.51.100.53; key xfr-ns1-ns2; };`: gli elementi sono in **OR**, quindi
basta l'IP e la chiave diventa facoltativa.

Per la riservatezza serve **XoT** (RFC 9103), il trasferimento su TLS, disponibile in BIND dalla 9.18.
Sul primario si accetta il trasferimento solo su quel trasporto:

```conf {hl_lines=[8,14]}
tls xot {
    cert-file "/etc/bind/ns1.crt";
    key-file "/etc/bind/ns1.key";
    protocols { TLSv1.3; };
};

options {
    listen-on port 853 tls xot { 192.0.2.53; };
    listen-on port 53 { 192.0.2.53; };
};

zone "example.test" {
    type primary;
    allow-transfer port 853 transport tls { key xfr-ns1-ns2; };
    file "/etc/bind/db.example.test";
};
```

Sul secondario si aggiunge `tls` alla riga `primaries`, puntando a un blocco con `ca-file` e
`remote-hostname`: senza questi il canale è cifrato ma il server non è verificato.

Infine, due limiti da conoscere. Bloccare TCP/53 sul firewall **non** è una difesa: rompe le risposte
DNS troppo grandi per UDP. E un AXFR chiuso non rende segreti i nomi: li rivelano anche i log di
[Certificate Transparency]({{< relref "post/certificate-transparency" >}}) e, con
[DNSSEC]({{< relref "post/dns-security-dnssec-doh" >}}), la catena dei record NSEC. I nomi interni
vanno in una zona interna, non in quella pubblica.

## Lab

Con due istanze di BIND 9.18 (bastano due porte diverse su `127.0.0.1`):

1. Avvia il primario senza `allow-transfer` ed esegui un AXFR con `dig`. Poi aggiungi la chiave e
   ripeti senza chiave, con una chiave dallo stesso nome ma segreto diverso, e con quella giusta.
2. Configura il secondario con la chiave ma **senza** `allow-transfer`. Il primario è chiuso: la zona è
   al sicuro?
3. Limita il primario a `transport tls` e prova la chiave giusta sulla porta in chiaro.

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<ol>
<li>Senza direttiva la zona esce per intero. Con la chiave configurata, la richiesta anonima riceve
<code>Transfer failed</code> e il log riporta <code>zone transfer 'example.test/AXFR/IN' denied</code>.
Con il segreto sbagliato <code>dig -k</code> mostra <code>BADSIG</code> e il log
<code>tsig verify failure (BADSIG)</code>. Con quella giusta il trasferimento riesce e in coda compare
il record TSIG con <code>NOERROR</code>.</li>
<li>No. <code>dig @127.0.0.1 -p 5302 example.test AXFR</code> verso il secondario restituisce tutti i
record, senza chiave. Con <code>allow-transfer { none; };</code> il trasferimento fallisce, mentre le
query normali continuano a funzionare.</li>
<li>Il trasferimento è negato anche se la firma è valida: la regola richiede il trasporto TLS. Con
<code>dig +tls -p 853 -k xfr-ns1-ns2.key</code> riesce. <code>dig +tls</code> da solo però non verifica
il certificato: per farlo servono <code>+tls-ca</code> e <code>+tls-hostname</code>.</li>
</ol>
</details>
{{< /rawhtml >}}

I due messaggi di log del punto 1 sono anche il segnale da portare nel
[SIEM]({{< relref "post/siem-log-correlation" >}}): un AXFR negato da un indirizzo che non è un
secondario è quasi sempre qualcuno che sta guardando la tua rete.

## Conclusione

Il trasferimento di zona è una funzione legittima con un'autorizzazione troppo spesso implicita. La
ricetta è breve: `allow-transfer` esplicito su **tutti** i server, una chiave TSIG per coppia, XoT dove
il percorso non è fidato, e un controllo periodico con `dig` dall'esterno contro ogni name server della
zona. È un test di pochi secondi, e conviene farlo prima che lo faccia qualcun altro.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
