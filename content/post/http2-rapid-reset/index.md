---
title: "HTTP/2 Rapid Reset: quando il limite sugli stream non basta"
description: "CVE-2023-44487: aprire e annullare stream HTTP/2 in sequenza aggira MAX_CONCURRENT_STREAMS e produce DDoS da milioni di richieste al secondo. Come funziona l'attacco, perché rompe il modello di costo e come limitare i reset lato server e proxy."
slug: "http2-rapid-reset"
date: 2026-12-08T09:00:00+02:00
lastmod: 2026-12-08T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - TLS
    - Hardening
keywords:
    - HTTP/2
    - Rapid Reset
    - CVE-2023-44487
    - RST_STREAM
    - DDoS L7
    - MAX_CONCURRENT_STREAMS
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 9113 — HTTP/2"
    description: La specifica corrente di HTTP/2, con stream, flow control e frame RST_STREAM.
    website: https://www.rfc-editor.org/rfc/rfc9113
  - title: "NVD — CVE-2023-44487"
    description: Scheda ufficiale della vulnerabilità HTTP/2 Rapid Reset.
    website: https://nvd.nist.gov/vuln/detail/CVE-2023-44487
  - title: "Cloudflare — Technical breakdown: HTTP/2 Rapid Reset"
    description: Analisi tecnica dell'attacco da parte di uno dei primi operatori colpiti.
    website: https://blog.cloudflare.com/technical-breakdown-http2-rapid-reset-ddos-attack/
  - title: "NGINX — ngx_http_v2_module"
    description: Direttive di configurazione HTTP/2 di NGINX.
    website: https://nginx.org/en/docs/http/ngx_http_v2_module.html
---

## Perché conta

Nell'autunno 2023 diversi operatori hanno subito attacchi L7 con picchi oltre i 200 milioni di richieste al secondo, generati da botnet relativamente piccole. Il vettore era **HTTP/2 Rapid Reset** (CVE-2023-44487): non un bug di memoria, ma un difetto di *design* nel modo in cui il protocollo contabilizza il costo di una richiesta.

La lezione è generale: un limite che conta le risorse *attive* (stream aperti) non protegge dal lavoro che il server ha già svolto su richieste *già annullate*. Per l'inquadramento dei DDoS volumetrici e applicativi vedi [Anatomia dei DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}}); qui scendiamo nel protocollo.

## Come funziona

HTTP/2 (RFC 9113) multiplexa molte richieste su una sola connessione TCP+TLS. Ogni richiesta è uno **stream** con un identificatore dispari scelto dal client. Il server annuncia `SETTINGS_MAX_CONCURRENT_STREAMS` per limitare quanti stream possono essere aperti insieme. Il client può chiudere uno stream in qualsiasi momento con un frame `RST_STREAM`, ad esempio perché l'utente ha lasciato la pagina.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server / proxy
    participant B as Backend
    C->>S: HEADERS (stream 1, GET /)
    S->>B: richiesta inoltrata
    C->>S: RST_STREAM (stream 1)
    Note over S: lo stream 1 non conta più come aperto
    C->>S: HEADERS (stream 3, GET /)
    S->>B: richiesta inoltrata
    C->>S: RST_STREAM (stream 3)
    Note over C,S: il limite di concorrenza non scatta mai
```

Senza reset, il throughput è frenato dal limite $C$ di stream concorrenti: in un RTT il client può avere al massimo $C$ richieste in volo, quindi

$$
R_{\text{normale}} \approx \frac{C}{\text{RTT}}
$$

Con $C=100$ e $\text{RTT}=50\,\text{ms}$ sono circa 2000 richieste/s per connessione. Con il reset ogni stream si libera subito dopo l'apertura, quindi il vincolo diventa la banda disponibile: un frame `HEADERS` compresso con HPACK pesa poche decine di byte e un `RST_STREAM` ne pesa 13 (9 di header di frame + 4 di error code). Il client può quindi inviare migliaia di coppie apri/annulla per RTT, mentre il server ha già fatto il parsing degli header, l'allocazione dello stream e spesso l'inoltro al backend prima che il reset arrivi.

## Il meccanismo dell'attacco

Il pattern osservato da Cloudflare, Google e AWS nell'ottobre 2023 è semplice da descrivere: il client apre uno stream con una richiesta valida e, senza attendere la risposta, invia immediatamente `RST_STREAM` sullo stesso stream. Ripetuto migliaia di volte sulla stessa connessione TCP, questo produce un volume enorme di lavoro lato server (routing, autenticazione, chiamate al backend) con un numero di stream *concorrenti* che resta sempre basso, perché ogni stream vive per una frazione di millisecondo.

Il costo per il client è minimo: comporre `HEADERS` + `RST_STREAM` non richiede attendere nulla dalla rete, quindi una singola macchina può saturare molte connessioni in parallelo. Una botnet anche modesta (poche migliaia di nodi) ha generato picchi record perché il collo di bottiglia si è spostato dal client al server: il backend deve comunque elaborare ogni richiesta prima che il reset la invalidi.

Il problema radice, secondo l'analisi RFC 9113 §5.1 sul ciclo di vita di uno stream, è che lo stato "closed" di uno stream libera subito il suo slot di conteggio, ma non annulla retroattivamente il lavoro già pianificato per servirlo. Il protocollo non distingue "stream mai aperto" da "stream aperto e poi annullato dal client dopo che il server ha già cominciato a lavorare".

## La difesa

La mitigazione non è un singolo patch ma un insieme di contatori aggiuntivi, oggi presenti nelle versioni corrette dei principali server HTTP/2. L'idea comune: non limitarsi a contare gli stream *aperti*, ma anche la *velocità di reset* e il rapporto fra stream creati e stream effettivamente completati.

Esempio di configurazione NGINX (dalla versione con la mitigazione, 1.25.3+):

```nginx {hl_lines=[3,4,5]}
http {
    server {
        http2_max_concurrent_streams 100;   # limite "classico", insufficiente da solo
        # mitigazioni introdotte per CVE-2023-44487:
        keepalive_requests 1000;            # chiude la connessione dopo troppe richieste
        limit_req_zone $binary_remote_addr zone=h2reset:10m rate=50r/s;

        location / {
            limit_req zone=h2reset burst=20 nodelay;
            proxy_pass http://backend;
        }
    }
}
```

Lo stesso principio vale a livello di libreria: Envoy e gRPC-Go hanno introdotto un contatore di `RST_STREAM` ricevuti per connessione in una finestra temporale, chiudendo la connessione TCP se il tasso supera una soglia, indipendentemente dal numero di stream concorrenti dichiarati. In pseudocodice il controllo aggiunto è:

```text
reset_count_in_window++
if reset_count_in_window > MAX_RESETS_PER_WINDOW:
    close_connection(GOAWAY, "excessive stream resets")
```

Altre misure complementari:
- **Terminare la connessione, non solo lo stream**, quando il tasso di reset supera una soglia (molti server ora chiudono l'intera connessione TCP, costringendo l'attaccante a rinegoziare TLS, che è molto più costoso di un reset).
- **Rate limiting a livello di connessione** sul numero totale di richieste per secondo per connessione, oltre al limite di stream concorrenti.
- **WAF e reverse proxy** (es. Cloudflare, AWS Shield) che osservano il rapporto stream-aperti/stream-completati come segnale di anomalia, indipendentemente dal payload applicativo.

## Lab

Verifica se un server HTTP/2 che gestisci risponde correttamente a un flusso di reset usando `h2load` (parte di `nghttp2`), con un numero di richieste molto superiore al limite di concorrenza dichiarato, e osserva se la connessione viene chiusa prima di esaurire le risorse lato server:

```bash
h2load -n 100000 -c 1 -m 100 --rate=1 https://target.example.com/
```

Confronta il comportamento con `curl --http2 -v` su una singola richiesta per leggere `SETTINGS_MAX_CONCURRENT_STREAMS` annunciato dal server, e cerca nei log se esiste un contatore o un messaggio di chiusura legato a troppi `RST_STREAM`.

{{< rawhtml >}}
<details><summary>Soluzione</summary>

<p>Un server vulnerabile accetta il traffico senza differenze visibili rispetto a un carico normale: la CPU e le connessioni al backend salgono in proporzione al numero di richieste inviate, non al numero di stream concorrenti configurato. Un server mitigato, invece, dopo poche centinaia o migliaia di reset in rapida sequenza risponde con un frame <code>GOAWAY</code> e chiude la connessione TCP, oppure applica un rate limit che fa comparire risposte <code>429</code> prima che il backend venga saturato. La differenza si vede confrontando il numero di richieste effettivamente arrivate al backend (nei log applicativi) con il numero di richieste inviate da <code>h2load</code>: se sono quasi identiche nonostante un tasso di reset elevatissimo, il server non ha la mitigazione attiva.</p>
</details>
{{< /rawhtml >}}

## Conclusione

HTTP/2 Rapid Reset ha reso visibile un'assunzione implicita di molte implementazioni: che il costo di una richiesta sia proporzionale al numero di stream aperti in un dato istante. Il reset rompe quell'assunzione separando "slot occupato" da "lavoro svolto". La difesa efficace sposta il conteggio dal numero di stream concorrenti al tasso di eventi (reset, nuove richieste) nel tempo, e tratta la connessione TCP sottostante, non il singolo stream, come unità da proteggere quando il comportamento diventa anomalo.

**Prossimo nella serie:** … · [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
