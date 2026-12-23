---
title: "Leggere il nome del sito senza decifrare, e cosa cambia con ECH"
description: "Il traffico è cifrato, ma il primo messaggio dice ancora dove state andando. Come OpenSASE legge SNI in TCP e in QUIC, perché decide prima dell'ultimo pezzo e cosa succede con ECH."
slug: "opensase-sni-ech"
date: 2026-12-23T13:11:00+01:00
lastmod: 2026-12-23T13:11:00+01:00
categories:
    - Networking
    - Security
tags:
    - OpenSASE
    - TLS
    - ECH
    - DNS
keywords:
    - SNI
    - Encrypted Client Hello
    - ClientHello
    - QUIC Initial
    - filtro web senza decifrare
image: "cover.png"
toc: true
links:
  - title: "ADR-0017 di OpenSASE"
    description: "Il controllo del nome senza decifrare."
    website: https://yuky2020.github.io/opensase/adr/0017-web-saas-control-sni/
  - title: "ADR-0030 di OpenSASE"
    description: "ECH e HTTP/3."
    website: https://yuky2020.github.io/opensase/adr/0030-ech-and-http3/
  - title: "RFC 9001"
    description: "Come QUIC usa TLS; la sezione 5.2 spiega le chiavi dei pacchetti iniziali."
    website: https://www.rfc-editor.org/rfc/rfc9001
---

## Il problema: bloccare un nome, non un indirizzo

La regola dice "niente siti di gioco d'azzardo". L'Edge però vede passare indirizzi IP, e dietro lo stesso
indirizzo di una CDN possono esserci diecimila siti diversi.

Il primo aiuto arriva dal DNS. Il dispositivo chiede all'Edge "dove sta `esempio.it`?", l'Edge risponde e
prende nota. Funziona finché il dispositivo chiede. Ma può non farlo: un indirizzo scritto nel codice, una
riga in `/etc/hosts`, una risposta ancora in memoria da ieri.

La via completa sarebbe decifrare tutto. OpenSASE sa farlo, ma solo su richiesta: serve una CA installata
su ogni dispositivo, e l'Edge finisce per vedere anche le password. Per sapere *dove* va una connessione è
uno strumento sproporzionato.

## Il nome è scritto sulla busta

Una connessione [TLS]({{< relref "post/tls-deep-dive" >}}) si apre con un messaggio in chiaro, il
**ClientHello**. Dentro c'è il nome del sito, nel campo **SNI**. Deve esserci, perché un server che ospita
molti siti ha bisogno di sapere quale certificato mostrare prima di poter cifrare qualcosa.

L'Edge legge quel campo e riapplica le regole con il nome vero. Un permesso concesso per un sito non può
più trasportarne un altro.

Sembra facile: si guarda il primo pacchetto. Lo era, prima del post-quantum. Con la chiave di ML-KEM il
ClientHello pesa quasi due kilobyte e non entra più in un pacchetto solo. Arriva a pezzi, magari in
disordine.

## Decidere prima dell'ultimo pezzo

Qui c'è una scelta sottile. Trattenere i pezzi finché il messaggio non è completo rallenterebbe ogni
connessione. Inoltrarli subito vorrebbe dire decidere quando il server ha già ricevuto tutto.

L'Edge fa una via di mezzo:

- i pezzi incompleti passano subito;
- quello che **completa** il messaggio aspetta la decisione.

Se il sito è vietato, il server ha ricevuto solo un frammento inutile e il dispositivo riceve una chiusura.

```mermaid
sequenceDiagram
    participant D as Dispositivo
    participant E as Edge
    participant S as Server
    D->>E: ClientHello, parte 1
    E->>S: parte 1
    D->>E: parte 2 (completa il messaggio)
    Note over E: ora il nome è leggibile:<br/>vietato
    E-->>D: chiusura
    Note over S: non ha mai avuto<br/>un ClientHello intero
```

Resta un trucco possibile: mandare prima l'ultimo pezzo e poi quello in mezzo, così che il messaggio si
completi quando l'Edge non guarda. Per questo un pezzo che arriva dopo un buco non viene inoltrato. TCP lo
rispedirà, nell'ordine giusto.

## QUIC: cifrato con una chiave che hanno tutti

HTTP/3 viaggia su [QUIC]({{< relref "post/quic-http3-security" >}}), che cifra anche il primo messaggio. A
prima vista la storia finisce lì.

Però al primo pacchetto client e server non si conoscono ancora, quindi non possono avere un segreto. Lo
standard deriva la chiave iniziale da due ingredienti: un valore scritto nella specifica e un
identificatore scritto **nel pacchetto stesso**. Chiunque stia in mezzo può ricavarla.

Non è una svista. Quella cifratura protegge dagli apparati che alterano ciò che non capiscono, non da chi
vuole leggere. Da dicembre l'Edge fa proprio questo: calcola la chiave pubblica, apre i pacchetti iniziali e
trova il nome.

## ECH: la busta dentro la busta

[Encrypted Client Hello]({{< relref "post/encrypted-client-hello" >}}) chiude davvero lo spiraglio. Il
client cifra il ClientHello con una chiave del server e lo mette dentro un secondo messaggio, che porta un
nome generico, di solito quello del fornitore.

Per la privacy è una buona notizia: chi sta in mezzo non sa più quali siti visitate. Per chi deve applicare
una regola aziendale, l'Edge diventa cieco.

Ma il client deve pur ottenere quella chiave, e la trova nel DNS. Se l'amministratore lo chiede, il
risolutore dell'Edge toglie la chiave ECH dalle risposte. Il browser non la vede e usa il metodo normale.

È una scelta che toglie privacy, e va detto chiaramente. Per questo è un'opzione del tenant e non un
comportamento nascosto. I tenant nuovi la trovano attiva, insieme a una politica che blocca tutto ciò che
non è previsto; quelli esistenti non sono stati toccati.

## Che cosa non copre

- **Il nome lo scrive il client.** Un programma malevolo può dichiarare un sito e parlare con un altro. SNI
  dice cosa il client *afferma*. Per saperne di più bisogna decifrare.
- **Solo il nome, non la pagina.** `esempio.it/lavoro` ed `esempio.it/giochi` sono uguali.
- **ECH con una chiave già nota.** Se il client l'ha in memoria o scritta nel codice, togliere la risposta
  DNS non serve. L'Edge vede solo il nome esterno.
- **DNS dentro HTTPS.** Per l'Edge è traffico web come un altro. Se il browser chiede i nomi così, la chiave
  ECH arriva lo stesso. Vanno bloccati quei risolutori, ma una lista non è mai completa.

## Lab

Il laboratorio crea un ClientHello **vero** con la libreria TLS di Python, senza usare la rete, e ne estrae
il nome. Salvate come `sni.py`:

```python
import ssl


def client_hello(nome):
    """Il primo messaggio di un client TLS vero, senza usare la rete."""
    ricevuti, spediti = ssl.MemoryBIO(), ssl.MemoryBIO()
    tls = ssl.create_default_context().wrap_bio(ricevuti, spediti, server_hostname=nome)
    try:
        tls.do_handshake()
    except ssl.SSLWantReadError:
        pass                       # ha parlato, ora aspetta il server
    return spediti.read()


class Incompleto(Exception):
    pass


def leggi_sni(dati):
    pos = 0

    def prendi(n):
        nonlocal pos
        if pos + n > len(dati):    # mai fidarsi di una lunghezza ricevuta
            raise Incompleto
        pos += n
        return dati[pos - n:pos]

    def numero(n):
        return int.from_bytes(prendi(n), "big")

    if numero(1) != 22:            # record di tipo "handshake"
        raise ValueError("non è TLS")
    prendi(4)                      # versione e lunghezza del record
    if numero(1) != 1:             # ClientHello
        raise ValueError("non è un ClientHello")
    prendi(3 + 2 + 32)             # lunghezza, versione, numero casuale
    prendi(numero(1))              # id di sessione
    prendi(numero(2))              # cifrari
    prendi(numero(1))              # compressione
    fine = numero(2) + pos
    while pos < fine:
        tipo, lunghezza = numero(2), numero(2)
        corpo = prendi(lunghezza)
        if tipo == 0:              # server_name
            return corpo[5:].decode()
    return None


hello = client_hello("www.esempio.it")
print("ClientHello di", len(hello), "byte, sito:", leggi_sni(hello))

# In rete arriva a pezzi: si decide solo quando il nome è completo
for n in range(0, len(hello) + 1, 40):
    try:
        print(f"primi {n:4} byte:", leggi_sni(hello[:n]))
        break
    except Incompleto:
        print(f"primi {n:4} byte: ancora incompleto")

try:
    leggi_sni(b"SSH-2.0-OpenSSH_10.0\r\n")
except ValueError as e:
    print("SSH:", e)
```

Eseguitelo con `python3 sni.py`:

```text
ClientHello di 1532 byte, sito: www.esempio.it
primi    0 byte: ancora incompleto
primi   40 byte: ancora incompleto
primi   80 byte: ancora incompleto
primi  120 byte: ancora incompleto
primi  160 byte: www.esempio.it
SSH: non è TLS
```

Il messaggio supera i 1500 byte per la chiave post-quantum; con una versione di OpenSSL più vecchia della
3.5 sarà molto più corto. Qui il nome compare presto, ma l'ordine delle estensioni lo decide il client, e
alcuni browser lo mescolano ogni volta. Per questo l'Edge aspetta il messaggio intero.

Guardate la funzione `prendi`. Ogni lunghezza viene dalla rete, quindi da uno sconosciuto. Se non controllate
che i byte ci siano davvero, un ClientHello scritto male diventa un crash, o peggio.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> se il nome può essere falso, a cosa serve controllarlo?</summary>
<p>Serve per il caso di gran lunga più comune: programmi normali che si comportano normalmente. Un browser
non mente su SNI, perché riceverebbe il certificato sbagliato. Per chi mente di proposito valgono gli altri
livelli: gli indirizzi vietati, le categorie sugli IP e, dove serve, l'ispezione completa.</p>
</details>
{{< /rawhtml >}}

## Conclusione

"È cifrato" non vuol dire "non si vede niente". Il primo messaggio racconta molto, e per anni ha reso
possibile filtrare senza decifrare. ECH sta chiudendo quella finestra, ed è giusto che chi la tiene aperta
lo faccia alla luce del sole.

Quando il nome non basta, bisogna guardare dentro. Il [prossimo capitolo]({{< relref "post/opensase-dlp-pdf" >}}) cerca un IBAN in un PDF, che è più
difficile di quanto sembri. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
