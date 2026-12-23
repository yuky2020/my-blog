---
title: "Quando l'hotel blocca UDP: WireGuard dentro TLS sulla 443"
description: "Il Wi-Fi lascia passare solo la porta 443 e WireGuard usa UDP. Come OpenSASE ripiega su TCP, come capisce quando tornare indietro, e i due bug nati dal silenzio della rete."
slug: "opensase-wireguard-tls-443"
date: 2026-12-23T12:53:00+01:00
lastmod: 2026-12-23T12:53:00+01:00
categories:
    - Networking
    - Security
tags:
    - OpenSASE
    - WireGuard
    - TLS
    - VPN
keywords:
    - WireGuard su TCP
    - WireGuard porta 443
    - UDP bloccato
    - TCP over TCP
    - ALPN
image: "cover.png"
toc: true
links:
  - title: "ADR-0056 di OpenSASE"
    description: "La decisione, i limiti e i tempi scelti."
    website: https://yuky2020.github.io/opensase/adr/0056-wireguard-over-tls-443/
  - title: "La macchina a stati del ripiego"
    description: "Il file fallback.go, poco più di cento righe."
    website: https://github.com/yuky2020/opensase/blob/main/mobile/fallback.go
  - title: "RFC 7301"
    description: "ALPN, la scelta del protocollo dentro l'handshake TLS."
    website: https://www.rfc-editor.org/rfc/rfc7301
---

## Il problema: una rete che conosce solo il web

Siete in albergo. Il browser funziona, la VPN no. Molte reti per ospiti lasciano uscire solo quello che
serve a navigare, cioè la porta TCP 443. WireGuard parla solo UDP: i suoi pacchetti partono e nessuno
risponde.

Il primo progetto di OpenSASE aveva già un piano per questo caso: incapsulare il tunnel in QUIC, il
protocollo moderno del web. Sembrava perfetto, finché non si guarda dove viaggia
[QUIC]({{< relref "post/quic-http3-security" >}}): su UDP 443. Dove UDP è bloccato, è bloccato anche lui.
Serviva proprio TCP.

## Perché TCP è l'ultima scelta

Far passare un tunnel in TCP ha un costo noto. Dentro il tunnel ci sono quasi sempre altre connessioni
TCP, quindi se si perde un pacchetto lo ritrasmettono in due: la connessione esterna e quella interna, che
nel frattempo vede solo un ritardo e rallenta. Su una rete che perde pacchetti l'effetto si sente, come
già visto con i [tunnel SSH]({{< relref "post/ssh-tunneling-pivoting" >}}).

Da qui la regola: **UDP quando si può, TCP quando si deve, e tornare a UDP appena possibile**. Il
trasporto è la parte facile. Quella difficile è capire in quale dei tre casi ci si trova.

## Una porta sola, due protocolli

L'Edge ha già un server TLS: quello su cui il client apre la sessione e ricava la
[chiave post-quantum]({{< relref "post/opensase-wireguard-post-quantum" >}}). Il tunnel di riserva usa la
stessa porta.

A distinguere i due usi è **ALPN**, il campo di TLS con cui il client dichiara che protocollo vuole
parlare. I browser lo usano per scegliere HTTP/2. Qui `h2` porta alle API, mentre `opensase-wg/1` porta al
tunnel.

```mermaid
flowchart LR
    C["Client"] -->|"UDP 51820<br/>prima scelta"| W["WireGuard<br/>sull'Edge"]
    C -->|"TLS 443<br/>opensase-wg/1"| T["Tunnel TCP"]
    C -->|"TLS 443<br/>h2"| A["API di sessione"]
    T --> W
    style W fill:#fde2e4,stroke:#e63946
```

WireGuard non si accorge di niente. Stesse chiavi, stesso handshake, stessi pacchetti cifrati: cambia
solo chi li trasporta. Se il client passa da un trasporto all'altro, l'Edge lo segue con il roaming che
WireGuard ha di serie, perché risponde sempre al percorso da cui è arrivato l'ultimo pacchetto autentico.

Resta un dettaglio. UDP consegna messaggi, TCP consegna un flusso di byte senza confini. Davanti a ogni
pacchetto c'è quindi la sua lunghezza, in due byte. È tutto il protocollo:

```text
┌───────────┬──────────────────────┬───────────┬─────────────
│ lunghezza │ pacchetto WireGuard  │ lunghezza │ pacchetto …
│  2 byte   │     n byte           │  2 byte   │
└───────────┴──────────────────────┴───────────┴─────────────
```

## Decidere quando cambiare

Una rete che blocca UDP non lo dice: scarta i pacchetti e tace. Il client può solo aspettare e trarre
conclusioni. Queste sono le regole:

| Situazione | Che cosa fa il client |
|---|---|
| Rete nuova, nessuna risposta via UDP per 5 secondi | passa a TCP |
| UDP funzionava, silenzio per 135 secondi | passa a TCP |
| È su TCP da 5 minuti | sonda UDP, senza fermare il traffico |
| La sonda non riceve risposta entro 150 secondi | resta su TCP, raddoppia l'attesa (fino a 30 minuti) |
| Cambia la rete | ricomincia da UDP |

I 135 secondi non sono un numero a caso. Quando c'è traffico WireGuard rinnova l'handshake ogni due minuti.
Un limite più basso scambierebbe una normale pausa tra due rinnovi per un guasto.

Durante la sonda, il traffico resta su TCP. Su UDP va solo una copia dei pacchetti piccoli: handshake e
keepalive. Se torna anche una sola risposta, UDP funziona e si cambia. Se non torna, l'utente non ha
notato nulla.

L'attesa che raddoppia serve contro le reti instabili. Senza, il client rimbalzerebbe di continuo tra i
due trasporti.

## Il primo bug: il silenzio non è un blocco

La regola dei 5 secondi sembrava innocua. Poi è emerso questo caso: rete perfetta, UDP libero, tunnel
fermo perché nessuno sta usando il dispositivo. Cambia il Wi-Fi, il client riparte da UDP e aspetta una
prova che funzioni.

Non arriva niente. Non perché UDP sia bloccato, ma perché l'Edge **non ha nulla da dire**. Dopo 5 secondi
il client concludeva "bloccato" e passava alla strada lenta, su una rete che andava benissimo.

La correzione è fare una domanda invece di ascoltare: quando UDP è da verificare, il client avvia un
handshake. A quello l'Edge deve rispondere. Ora il silenzio vuol dire qualcosa.

## Il secondo bug: la connessione morta che sembrava viva

Il portatile va in sospensione con il tunnel su TCP. Al risveglio il router ha dimenticato quella
connessione. Per il sistema operativo, però, è ancora aperta: nessuno ha mandato una chiusura. Il client
continua a scrivere e TCP ritrasmette con pazienza. Il tunnel poteva restare muto per tre minuti.

La soluzione istintiva è un timeout in lettura: se non arriva nulla per un po', chiudi. Ma è di nuovo il
primo bug. Su un tunnel fermo l'Edge non manda nulla, quindi si chiuderebbero anche le connessioni sane.

C'è però qualcosa che una connessione viva deve sempre fare: **confermare i byte ricevuti**. Se ne occupa
il sistema operativo dall'altra parte, anche quando il programma non ha niente da rispondere. Su Linux e
Android l'opzione `TCP_USER_TIMEOUT` dice proprio questo: se i dati inviati restano senza conferma per 20
secondi, chiudi.

```go
unix.SetsockoptInt(int(fd), unix.IPPROTO_TCP,
	unix.TCP_USER_TIMEOUT, int(d.Milliseconds()))
```

Adesso il recupero richiede circa 45 secondi. La correzione è già nel codice, ma è arrivata dopo la
versione 1.1.0: sarà nella prossima.

I due bug hanno la stessa radice. L'assenza di traffico non è un'informazione, a meno che non abbiate
fatto una domanda a cui l'altro è obbligato a rispondere.

## Aprire una porta in più senza regalarla

Un secondo ingresso al tunnel è anche una superficie d'attacco in più. L'Edge lo limita così:

- Serve il certificato del dispositivo, e una sessione **già aperta** con quello stesso certificato. Chi
  arriva dal nulla viene chiuso.
- Il controllo si ripete ogni 30 secondi. È la lezione del
  [certificato rubato]({{< relref "post/opensase-certificato-rubato" >}}): verificare solo all'ingresso
  non basta.
- Ogni dispositivo ha al massimo due connessioni. La terza chiude la più vecchia, così chi si ricollega
  dopo una caduta non resta fuori per colpa della propria connessione morta.
- Il lettore delle lunghezze è sottoposto a fuzzing, perché riceve byte dalla rete.

## Che cosa non copre

- **Reti che ispezionano TLS o impongono un proxy.** Un apparato che fa
  [TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}) si mette in mezzo, e il client
  rifiuta. Non c'è un ripiego più debole, per scelta.
- **Nascondersi.** Il nome `opensase-wg/1` è visibile nell'handshake. Serve a passare dove è aperta solo
  la 443, non a ingannare chi vuole bloccare le VPN.
- **Un vero PC Windows.** Il ripiego è provato su Linux e Android; su Windows manca ancora la prova su una
  macchina reale.

E una condizione pratica: chi gestisce l'installazione deve pubblicare Edge e Control Plane sulla porta
443. Quella predefinita dell'Edge è la 8443, che in albergo è bloccata come le altre.

## Lab

Perché servono quei due byte di lunghezza? Si vede in poche righe di Python. Salvate come `frames.py`:

```python
import socket
import struct

PACCHETTI = [b"handshake", b"dati-dati-dati", b"keepalive"]


def leggi_esatti(s, n):
    """Legge n byte, anche se TCP li consegna a pezzi."""
    out = b""
    while len(out) < n:
        pezzo = s.recv(n - len(out))
        if not pezzo:
            raise EOFError("connessione chiusa a metà")
        out += pezzo
    return out


def leggi_frame(s):
    (n,) = struct.unpack("!H", leggi_esatti(s, 2))
    if n == 0:
        raise ValueError("frame vuoto")
    return leggi_esatti(s, n)


# 1. Senza confini: tre invii, quanti messaggi arrivano?
a, b = socket.socketpair()
for p in PACCHETTI:
    a.sendall(p)
print("ingenuo:", b.recv(2048))

# 2. Con la lunghezza davanti, spedendo apposta un byte alla volta
a, b = socket.socketpair()
flusso = b"".join(struct.pack("!H", len(p)) + p for p in PACCHETTI)
for i in range(len(flusso)):
    a.sendall(flusso[i:i + 1])
print("a frame:", [leggi_frame(b) for _ in PACCHETTI])

# 3. Un solo byte perso nella lunghezza e il flusso non si recupera più
a, b = socket.socketpair()
a.sendall(flusso[1:])
a.close()
try:
    while True:
        print("sfasato:", leggi_frame(b))
except (EOFError, ValueError) as e:
    print("sfasato:", e)
```

Eseguitelo con `python3 frames.py`:

```text
ingenuo: b'handshakedati-dati-datikeepalive'
a frame: [b'handshake', b'dati-dati-dati', b'keepalive']
sfasato: connessione chiusa a metà
```

Nel primo caso tre invii diventano un blocco unico. Nel secondo i messaggi tornano separati, anche
spedendo un byte alla volta.

Il terzo è il più istruttivo. Manca un solo byte, e il lettore interpreta come lunghezza `0x0968`: aspetta
2408 byte che non arriveranno mai. Non c'è modo di ritrovare il punto giusto, quindi OpenSASE, dopo un
errore di lettura, butta la connessione e ne apre un'altra.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> TLS e WireGuard cifrano entrambi. Perché non togliere una delle due cifrature e risparmiare?</summary>
<p>Perché hanno compiti diversi. Togliendo quella di WireGuard, i pacchetti
via TCP seguirebbero regole diverse da quelli via UDP: due formati, due gestioni delle chiavi, due modi di
sbagliare. Togliendo TLS, si perderebbe il motivo per cui la rete lascia passare la connessione, insieme al
controllo del certificato all'ingresso. Il doppio lavoro costa un po' di CPU e qualche byte, ma lascia
WireGuard identico in entrambi i casi. Per una strada di riserva è un buon affare.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il trasporto sta in due byte di intestazione. Il lavoro vero è stato decidere: quando cambiare, quando
tornare, e come distinguere una rete che blocca da una che semplicemente tace.

Tra un trasporto e l'altro, però, passano dei secondi in cui il tunnel non c'è. Dove va il traffico in
quel momento? Se ne occupa il [kill switch]({{< relref "post/opensase-kill-switch" >}}), nel prossimo capitolo. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
