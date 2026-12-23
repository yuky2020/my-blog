---
title: "Pubblicare un'app interna senza aprire una porta"
description: "Un'applicazione interna raggiungibile da fuori, con zero porte in ingresso. Come il Connector di OpenSASE chiama l'Edge, scambia i ruoli di HTTP/2 e non si fida di nessuno."
slug: "opensase-connector-ztna"
date: 2026-12-23T13:07:00+01:00
lastmod: 2026-12-23T13:07:00+01:00
categories:
    - Networking
    - Security
tags:
    - OpenSASE
    - ZTNA
    - Zero Trust
    - VPN
keywords:
    - ZTNA connector
    - connessione in uscita
    - HTTP/2 invertito
    - accesso applicazioni interne
    - reverse tunnel
image: "cover.png"
toc: true
links:
  - title: "ADR-0013 di OpenSASE"
    description: "L'accesso alle applicazioni private attraverso i Connector."
    website: https://yuky2020.github.io/opensase/adr/0013-ztna-connector/
  - title: "ADR-0049 di OpenSASE"
    description: "Le applicazioni UDP sulla stessa connessione."
    website: https://yuky2020.github.io/opensase/adr/0049-connector-udp/
  - title: "Il Connector, spiegato a chi lo installa"
    description: "Connessioni, porte e comportamento in caso di guasto."
    website: https://yuky2020.github.io/opensase/components/connector/
---

## Il problema: una porta per ogni servizio

L'intranet sta su un server in ufficio e chi lavora da casa ne ha bisogno. Le due strade classiche hanno
lo stesso difetto:

- **Pubblicarla su Internet.** Una porta aperta riceve le visite di chi la usa e di chiunque scandagli la
  rete. Se il servizio ha una falla, la trovano prima loro.
- **Una VPN tradizionale.** La porta aperta c'è comunque, è quella della VPN. E chi entra si trova *dentro
  la rete*: voleva l'intranet, ha ottenuto anche la stampante, il NAS e il server delle paghe.

Lo [ZTNA]({{< relref "post/ztna-oltre-la-vpn" >}}) promette di meglio: si accede a un'applicazione, non a
una rete. Ma i pacchetti devono pur arrivare. Come si raggiunge un server che non ascolta nessuno?

## La risposta: è il server a chiamare

Quasi tutti i firewall lasciano uscire le connessioni e bloccano quelle in arrivo. OpenSASE mette accanto
all'applicazione un piccolo programma, il **Connector**, che chiama l'Edge e tiene aperta la linea. Quando
un utente vuole l'intranet, la sua richiesta percorre una connessione che esiste già.

```mermaid
flowchart LR
    U["Utente"] == "tunnel" ==> E["Edge"]
    C["Connector"] == "1. chiama lui<br/>TLS in uscita" ==> E
    E -. "2. apri intranet:443" .-> C
    C --> A[("Intranet")]
    style C fill:#e8f0fe,stroke:#1d6fb8
```

Il Connector non apre nessuna porta in ascolto. Chi scandaglia l'indirizzo dell'ufficio non trova nulla,
perché non c'è nulla da trovare.

## Il trucco: scambiare client e server

Resta un problema di forma. Su questa connessione il Connector è il **client**: ha chiamato lui. Ma è
l'Edge che ha richieste da fare, tante e insieme, una per ogni utente. Serve un protocollo in cui chi
risponde al telefono faccia le domande.

Si poteva inventarne uno. La scelta è stata più pigra e più solida: usare HTTP/2 **al contrario**. TLS e
HTTP sono due livelli separati, e nessuno dei due obbliga l'altro ad avere gli stessi ruoli:

| Livello | Connector | Edge |
|---|---|---|
| TCP e TLS | client, chiama | server, riceve |
| HTTP/2 | **server**, risponde | **client**, chiede |

Ogni connessione di un utente diventa una richiesta `POST /v1/dial`, con i dati che scorrono nei due
versi. Dentro HTTP/2 ci sono già le cose difficili da scrivere bene: molti flussi sulla stessa linea, il
controllo di chi va troppo veloce e un ping per accorgersi se la linea è morta. La libreria era già tra le
dipendenze del progetto.

## Indirizzi che non esistono

L'utente scrive `intranet.acme.internal` nel browser. Che indirizzo riceve?

Non quello vero. Il DNS dell'Edge risponde con un indirizzo **finto**, preso da `100.96.0.0/12`, e si
ricorda a quale nome l'ha associato. Quando arriva una connessione verso quell'indirizzo, l'Edge risale al
nome e la affida al Connector giusto.

Sembra una complicazione, invece risolve due problemi:

- **Gli indirizzi interni restano interni.** L'utente non li vede mai, e non può provare quello accanto.
- **Le reti possono sovrapporsi.** Due sedi usano entrambe `192.168.1.0/24`, come mezzo mondo. Non importa,
  perché l'accesso va per nome.

## Due controlli, che non si fidano l'uno dell'altro

Prima di passare una connessione, l'Edge verifica che quell'utente possa usare quell'applicazione su
quella porta. Potrebbe bastare, ma c'è una domanda scomoda: **e se l'Edge venisse compromesso?** Sta su
Internet, ed è il pezzo più esposto. Con una linea aperta verso l'ufficio sarebbe un trampolino perfetto.

Per questo il Connector ha la propria lista, ricevuta dal Control Plane. Se gli chiedono qualcosa che non
c'è, rifiuta. Un Edge ostile può usare le applicazioni già pubblicate, ma non può esplorare la rete.

Lo stesso vale per i nomi che portano a `127.0.0.1` o agli indirizzi link-local. Una pagina interna del
Connector non deve diventare raggiungibile perché un DNS ha dato una risposta bizzarra.

## Il caso UDP, con il suo prezzo

All'inizio passava solo TCP. Poi sono arrivati DNS interni, telefonia e protocolli industriali, che usano
UDP. La soluzione riusa la linea che c'è: ogni datagramma viaggia nel flusso HTTP/2 preceduto dalla sua
lunghezza, due byte, proprio come nel [ripiego su TCP]({{< relref "post/opensase-wireguard-tls-443" >}}).

Il prezzo è noto e scritto nella decisione. Sotto c'è TCP, quindi un pacchetto perso ferma anche quelli
dopo. Per una query DNS non si nota, per una telefonata su una rete che perde pacchetti sì.

## Che cosa non copre

- **Il Connector vede il traffico.** È nella vostra rete e apre lui le connessioni verso le app: va
  trattato come un server importante.
- **Un'app vulnerabile resta vulnerabile.** Non è più esposta a tutta Internet, ma chi ha il permesso di
  usarla può ancora attaccarla.
- **Un solo Connector è un punto di guasto.** Se cade, l'app non si raggiunge. Ne servono due nello stesso
  gruppo. In ogni caso non c'è un ripiego sul DNS pubblico, che vedrebbe i nomi interni.
- **Le reti intere.** Si pubblicano nomi e porte, non sottoreti. Per collegare sedi c'è un altro
  componente.

## Lab

Il principio sta in cinquanta righe: un'app, un Edge e un Connector che chiama verso l'esterno. Salvate
come `connector.py`:

```python
import socket
import threading

CONSENTITE = {"intranet:80"}          # la lista del Connector
pronto, collegamento = threading.Event(), {}


def app_interna(srv):
    while True:
        c, _ = srv.accept()
        c.recv(1024)
        c.sendall(b"ciao dalla intranet")
        c.close()


def edge(srv):
    """Aspetta che il Connector chiami, poi tiene aperta quella connessione."""
    collegamento["c"], _ = srv.accept()
    pronto.set()


def connector(porta_edge, porta_app):
    s = socket.create_connection(("127.0.0.1", porta_edge))   # in USCITA
    while richiesta := s.recv(1024).decode():
        if richiesta not in CONSENTITE:
            s.sendall(b"403 non in lista")
            continue
        with socket.create_connection(("127.0.0.1", porta_app)) as app:
            app.sendall(b"GET /")
            s.sendall(app.recv(1024))


def ascolta():
    s = socket.create_server(("127.0.0.1", 0))
    return s, s.getsockname()[1]


srv_app, porta_app = ascolta()
srv_edge, porta_edge = ascolta()
threading.Thread(target=app_interna, args=(srv_app,), daemon=True).start()
threading.Thread(target=edge, args=(srv_edge,), daemon=True).start()
threading.Thread(target=connector, args=(porta_edge, porta_app), daemon=True).start()
pronto.wait(5)

# Da qui è l'Edge a fare le richieste, sulla connessione aperta dal Connector
for bersaglio in ("intranet:80", "stampante:9100"):
    collegamento["c"].sendall(bersaglio.encode())
    print(f"{bersaglio:16}", collegamento["c"].recv(1024).decode())
```

Eseguitelo con `python3 connector.py`:

```text
intranet:80      ciao dalla intranet
stampante:9100   403 non in lista
```

Guardate le due direzioni. `create_connection` è nel Connector: è lui che chiama. Ma le richieste partono
dall'Edge, sull'altra estremità della stessa linea.

La seconda richiesta mostra il doppio controllo. L'Edge chiede la stampante e il Connector rifiuta, perché
non è nella sua lista. Non ha provato a collegarsi: non sa nemmeno se esista.

È una versione giocattolo. Mancano TLS e certificati, gestisce una richiesta alla volta e si fida dei
confini dei messaggi, che TCP non garantisce.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> non è la stessa cosa di un tunnel SSH inverso?</summary>
<p>L'idea di base sì: anche <code>ssh -R</code> parte da dentro ed espone un servizio fuori. Cambia quello
che c'è intorno. Un tunnel SSH pubblica una porta per chiunque la raggiunga, mentre qui ogni connessione è
legata a un utente e a un permesso. Inoltre il tunnel SSH vive finché qualcuno se ne ricorda, e spesso
nessuno sa che è ancora lì.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Rovesciare la direzione di una connessione elimina la porta aperta. Rovesciare i ruoli di HTTP/2 evita di
inventare un protocollo. Ma la parte che conta di più è la lista nel Connector: chi sta all'interno decide
da solo che cosa concedere, anche se l'ordine arriva da un alleato.

Quell'alleato, poi, può lavorare per più organizzazioni insieme. Che cosa succede quando l'amministratore
di una prova a guardare nella rete di un'altra? È il [prossimo capitolo]({{< relref "post/opensase-confini-tenant" >}}). La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
