---
title: "Slowloris e slow HTTP: esaurire un server con poche connessioni lente"
description: "Slowloris, R.U.D.Y. e Slow Read non saturano la banda ma i slot di connessione del server. Come funzionano, perché bastano poche centinaia di socket e come difendersi con timeout, limiti per IP e reverse proxy in NGINX, Apache e nftables."
slug: "slowloris-slow-http-attacks"
date: 2026-12-09T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Firewall
keywords:
    - Slowloris
    - slow HTTP
    - R.U.D.Y.
    - Slow Read
    - DDoS L7
    - client_header_timeout
    - mod_reqtimeout
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 9112 — HTTP/1.1"
    description: Sintassi dei messaggi HTTP/1.1, inclusi header, body e gestione delle connessioni persistenti.
    website: https://www.rfc-editor.org/rfc/rfc9112
  - title: "Apache — mod_reqtimeout"
    description: Timeout minimi per la ricezione di header e body, la difesa nativa di Apache httpd.
    website: https://httpd.apache.org/docs/2.4/mod/mod_reqtimeout.html
  - title: "NGINX — ngx_http_core_module"
    description: Direttive client_header_timeout, client_body_timeout, send_timeout e keepalive_timeout.
    website: https://nginx.org/en/docs/http/ngx_http_core_module.html
  - title: "NGINX — ngx_http_limit_conn_module"
    description: Limitare il numero di connessioni simultanee per chiave, ad esempio per indirizzo IP.
    website: https://nginx.org/en/docs/http/ngx_http_limit_conn_module.html
---

## Perché conta

Non tutti i DDoS sono un diluvio di pacchetti. Gli attacchi **slow HTTP** consumano la risorsa più scarsa di un web server a thread o a processi: i **slot di connessione**. Un client che apre qualche centinaio di socket e li tiene vivi inviando pochissimi byte ogni tanto può rendere irraggiungibile un server che a banda piena non noterebbe nemmeno un traffico minimo. Ogni richiesta è formalmente valida e i classici contatori volumetrici (vedi [Anatomia dei DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}})) non si accorgono di nulla.

È il cugino a bassa intensità di [HTTP/2 Rapid Reset]({{< relref "post/http2-rapid-reset" >}}) e del [SYN flood]({{< relref "post/syn-flood-syn-cookies" >}}): in tutti i casi l'attaccante sfrutta un limite di *stato* del server, non la banda disponibile.

## Come funziona

Un server HTTP/1.1 (RFC 9112) legge una richiesta fino alla riga vuota che chiude la sezione degli header. Fino a quel momento la connessione resta occupata e il worker aspetta. Se il server ha $N$ slot (thread, processi, o il limite `worker_connections` di un event loop) e ogni connessione lenta ne occupa uno per un tempo medio $T$ prima che il timeout la chiuda, l'attaccante deve aprire nuove connessioni a un tasso

$$
\lambda \gtrsim \frac{N}{T}
$$

per mantenere tutti gli slot occupati. Con $N = 400$ e un timeout lato server $T = 300\,\text{s}$ bastano circa $1{,}3$ connessioni al secondo per saturare il pool: un flusso di pochi byte al secondo. Più il timeout del server è generoso, meno costa l'attacco; è per questo che la mitigazione agisce quasi sempre su $T$.

```mermaid
sequenceDiagram
    participant A as Client malevolo (centinaia di socket)
    participant S as Web server (N slot)
    participant U as Utente legittimo
    A->>S: apre molte connessioni, header incompleti
    loop a intervalli regolari, per ogni socket
        A->>S: un frammento di header (rinnova il timeout lato server)
        Note over S: lo slot resta occupato in attesa del resto della richiesta
    end
    U->>S: nuova richiesta
    S--xU: nessuno slot libero
```

Le tre varianti classiche, descritte per la prima volta pubblicamente tra il 2009 e il 2011:

- **Slowloris**: header HTTP inviati a goccia, senza mai raggiungere la riga vuota che li chiude.
- **R.U.D.Y.** (R-U-Dead-Yet): `POST` con `Content-Length` molto grande e corpo inviato a frammenti minimi.
- **Slow Read**: richiesta completa e valida, ma il client annuncia una finestra TCP ridotta e legge la risposta molto lentamente, tenendo il worker occupato in scrittura.

In tutti i casi il server ha già allocato lo stato della connessione (buffer, thread, oggetto richiesta) prima di sapere che il client non ha intenzione di collaborare.

## Riconoscere l'attacco

Lo strumento più usato per verificare in laboratorio la resistenza di un server è `slowhttptest`, pensato esplicitamente per i test di sicurezza autorizzati su infrastrutture proprie:

```bash
# modalità Slowloris: 500 connessioni, un piccolo header ogni 10 s, test di 2 minuti
slowhttptest -c 500 -H -i 10 -r 100 -t GET -u http://lab.example/ -x 24 -p 3 -l 120
```

Durante il test, sul server si osserva lo stato delle connessioni:

```bash
ss -tn state established '( sport = :80 )' | wc -l
```

Un valore che cresce rapidamente verso il limite di `worker_connections` (o del `MaxRequestWorkers` di Apache), con pochissimo traffico in byte/s misurato da `vnstat` o `iftop`, è la firma tipica di uno slow HTTP attack: tante connessioni, nessuna banda.

## La difesa

Il principio comune è rendere **costoso restare lenti**: imporre un tempo massimo per completare ogni fase della richiesta, non solo un timeout di inattività totale.

Apache httpd usa `mod_reqtimeout`, disponibile di default dalla 2.2.15:

```apache {hl_lines=[2,3]}
<IfModule reqtimeout_module>
    RequestReadTimeout header=20-40,MinRate=500
    RequestReadTimeout body=20,MinRate=500
</IfModule>
```

`header=20-40,MinRate=500` significa: 20 secondi di base per completare gli header, estesi fino a 40 secondi se il client mantiene almeno 500 byte/s di throughput; sotto quella soglia la connessione viene chiusa anche prima del timeout massimo. Questo nega esattamente il trucco di "un header ogni 10 secondi": o il client trasmette a un ritmo minimo accettabile, o viene tagliato.

In NGINX l'equivalente è una combinazione di timeout stretti e limite di connessioni per IP:

```nginx {hl_lines=[4,5,8]}
http {
    limit_conn_zone $binary_remote_addr zone=perip:10m;
    server {
        client_header_timeout 15s;   # tempo massimo per ricevere tutti gli header
        client_body_timeout 15s;     # pausa massima tra due letture del body
        send_timeout 15s;            # pausa massima tra due scritture verso il client

        limit_conn perip 20;         # max 20 connessioni simultanee per indirizzo
    }
}
```

NGINX legge l'intero set di header in un unico buffer prima di passare la richiesta allo stage successivo, quindi è nativamente molto più resistente a Slowloris puro di Apache in modalità prefork; resta comunque esposto a R.U.D.Y. e Slow Read. I timeout su body e scrittura misurano la *pausa* tra due operazioni, non la durata totale: chi manda un byte ogni 14 secondi li rispetta. Per questo il limite di connessioni per IP è parte della difesa, non un extra.

A livello di rete, un reverse proxy o un load balancer davanti al server applicativo assorbe gran parte del problema: termina le connessioni lente con i propri timeout aggressivi e inoltra al backend solo richieste già complete. In più, `nftables` può limitare il numero di connessioni nuove per IP come primo filtro grezzo, prima ancora che raggiungano il livello applicativo:

```nftables {hl_lines=[4]}
table inet filter {
    chain input {
        type filter hook input priority 0;
        tcp dport 80 ct state new meter lente { ip saddr limit rate over 20/second burst 10 packets } counter drop
    }
}
```

## Lab

Avvia un piccolo server HTTP di prova e misura quante connessioni sono necessarie per riempirne i worker (ad esempio un container con un server Apache o NGINX non ancora irrigidito e `worker_connections`/`MaxRequestWorkers` basso, per rendere il test realistico in laboratorio). Esegui `slowhttptest` in modalità Slowloris, osserva con `ss` quante connessioni restano aperte e per quanto tempo, poi applica i timeout di `mod_reqtimeout` o `client_header_timeout` e ripeti il test.

{{< rawhtml >}}
<details><summary>Soluzione</summary>

<p>Senza mitigazioni, il numero di connessioni <code>ss</code> mostra come stabilite cresce fino al limite di worker del server e vi resta per tutta la durata del test (fino a decine di minuti, se il timeout predefinito del server è alto), mentre il traffico in byte/s resta trascurabile: è la firma di uno slow HTTP attack riuscito. Con <code>RequestReadTimeout header=20-40,MinRate=500</code> attivo, le stesse connessioni compaiono e scompaiono in pochi secondi dall'elenco di <code>ss</code>, perché il server le chiude non appena il ritmo di invio scende sotto la soglia minima configurata; il numero di connessioni stabilite in un dato istante resta basso indipendentemente da quante ne apre il client, e il servizio continua a rispondere a richieste legittime in parallelo.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Slowloris e le sue varianti ricordano che un server ha sempre due limiti distinti: la banda che può ricevere e il numero di connessioni che può tenere in stato di attesa. I controlli basati solo sul traffico in byte/s non vedono questa seconda categoria di attacco, perché il traffico resta minimo per costruzione. La difesa efficace sposta il vincolo dal tempo totale di inattività al **ritmo minimo** richiesto per avanzare in ogni fase della richiesta, e usa un reverse proxy come primo filtro per non esporre il backend applicativo a connessioni che non completano mai il proprio turno.

[Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
