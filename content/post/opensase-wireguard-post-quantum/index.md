---
title: "WireGuard post-quantum senza toccare WireGuard"
description: "Il traffico registrato oggi può essere decifrato domani. OpenSASE protegge i tunnel WireGuard con una chiave ricavata da TLS 1.3 ibrido: l'idea, i limiti e un laboratorio in Go."
slug: "opensase-wireguard-post-quantum"
date: 2026-12-23T12:10:00+01:00
lastmod: 2026-12-23T12:10:00+01:00
categories:
    - Security
    - Networking
    - Cryptography
tags:
    - OpenSASE
    - WireGuard
    - Post-Quantum
    - TLS
keywords:
    - WireGuard post-quantum
    - X25519MLKEM768
    - TLS exporter
    - ML-KEM
    - pre-shared key
image: "cover.png"
math: true
toc: true
links:
  - title: "ADR-0002 di OpenSASE"
    description: "La decisione originale, con le alternative scartate."
    website: https://yuky2020.github.io/opensase/adr/0002-client-tunnel-wireguard-pq-psk/
  - title: "RFC 8446, sezione 7.5"
    description: "Gli exporter di TLS 1.3."
    website: https://www.rfc-editor.org/rfc/rfc8446#section-7.5
  - title: "WireGuard: protocollo e crittografia"
    description: "L'handshake e il ruolo della chiave pre-condivisa."
    website: https://www.wireguard.com/protocol/
---

## Il problema: chi registra oggi

Qualcuno cattura il traffico cifrato della vostra VPN. Non riesce a leggerlo, ma lo spazio su disco
costa poco: lo conserva e aspetta un computer quantistico abbastanza grande. È lo scenario
"harvest now, decrypt later", già visto parlando di
[crittografia post-quantum]({{< relref "post/crittografia-post-quantum" >}}).

WireGuard è esposto proprio qui. Il suo handshake concorda le chiavi con X25519, che l'algoritmo di
Shor saprebbe rompere. Per un documento che deve restare riservato dieci anni, il problema è già
cominciato.

La soluzione ovvia sarebbe mettere un algoritmo post-quantum dentro WireGuard. OpenSASE non lo fa.

## Perché non modificare WireGuard

Il primo ostacolo è lo spazio. Il messaggio con cui WireGuard apre l'handshake è di 148 byte. La sola
chiave pubblica di ML-KEM-768 ne occupa 1184:

$$148 + 1184 = 1332 > 1280$$

1280 byte è la MTU minima garantita da IPv6. Il messaggio non ci starebbe più con certezza in un
pacchetto, e addio alla semplicità di un handshake fatto di due soli datagrammi.

Il secondo ostacolo pesa di più: un WireGuard modificato non è più WireGuard. Si perdono il modulo del
kernel e le revisioni fatte sul protocollo originale, e resta un fork da mantenere su ogni sistema.

L'alternativa più seria era [Rosenpass](https://rosenpass.eu/), un protocollo separato e analizzato
formalmente che fornisce a WireGuard chiavi post-quantum. Però aggiunge un secondo demone su ogni
dispositivo. Nel progetto è rimasto il piano B, da riprendere se la strada scelta non reggesse a una
revisione.

## La porta che WireGuard lascia aperta

WireGuard accetta, per ogni peer, una **chiave pre-condivisa** (PSK) facoltativa di 32 byte. La mescola
nel calcolo delle chiavi di sessione, insieme ai risultati di X25519. In forma semplificata:

$$K = \mathrm{KDF}(\text{segreti X25519},\ \text{PSK})$$

Per ricostruire $K$ bisogna conoscere entrambi gli ingredienti. Se la PSK è segreta e nasce da uno
scambio post-quantum, rompere X25519 non basta più.

Il problema si sposta: come far arrivare la stessa PSK ai due lati, cambiandola spesso, senza mai
spedirla?

## Il canale c'era già

Prima di aprire il tunnel, il client deve comunque parlare con l'Edge. Gli consegna la propria chiave
pubblica WireGuard e riceve indirizzo e configurazione. Lo fa su TLS 1.3 con certificato del
dispositivo, e OpenSASE accetta su quel canale un solo scambio di chiavi: **X25519MLKEM768**, che
combina la curva classica e ML-KEM.

I due lati condividono quindi già un segreto ibrido. TLS 1.3 prevede un modo pulito per ricavarne
altri: gli **exporter**. Client ed Edge fanno lo stesso calcolo, ciascuno per conto proprio.

```mermaid
sequenceDiagram
    participant C as Client
    participant E as Edge
    C->>E: TLS 1.3, solo X25519MLKEM768
    C->>E: la mia chiave pubblica WireGuard
    E->>C: sessione, epoca, chiave dell'Edge
    Note over C,E: ognuno calcola la PSK<br/>con l'exporter TLS
    C->>E: handshake WireGuard con la PSK
    Note over C,E: ogni 10 minuti: nuovo TLS, nuova PSK
```

La PSK non attraversa mai la rete, nemmeno cifrata. Nel codice il cuore è questo:

```go
func Harden(cfg *tls.Config) *tls.Config {
	cfg.MinVersion = tls.VersionTLS13
	cfg.MaxVersion = tls.VersionTLS13
	cfg.CurvePreferences = []tls.CurveID{tls.X25519MLKEM768}
	return cfg
}
```

Conta quello che manca: nell'elenco non c'è una seconda voce. Un client che non conosce ML-KEM non
ottiene un tunnel più debole, non ottiene nessun tunnel. Un ripiego classico sarebbe comodo, ma
diventerebbe il primo posto da attaccare.

## I dettagli che fanno la differenza

**Il contesto.** L'exporter riceve le due chiavi pubbliche WireGuard, l'identificativo di sessione e un
numero di epoca. Ogni campo variabile è preceduto dalla sua lunghezza. Senza, `ab` + `c` e `a` + `bc`
darebbero la stessa sequenza di byte. Così una PSK vale per una sola coppia di chiavi, in una sola
sessione.

**La rotazione.** Ogni 10 minuti il client apre una connessione TLS *nuova*, senza riusare quella di
prima. È un vincolo voluto: ogni epoca parte da un nuovo scambio ML-KEM, quindi scoprire una PSK non
aiuta con la successiva.

**La risposta persa.** L'Edge installa la nuova PSK, ma la risposta si perde per strada. Ora i due lati
hanno chiavi diverse e il tunnel morirebbe al successivo handshake. Per questo l'Edge accetta anche una
richiesta ripetuta per l'epoca corrente, e ricalcola la chiave sulla nuova connessione. Tenete a mente
questo caso: nel prossimo capitolo la stessa gentilezza, applicata ai certificati, diventa una falla.

## Che cosa non copre

- **L'autenticazione resta classica.** I certificati usano firme che un computer quantistico potrebbe
  falsificare. L'attaccante, però, dovrebbe averlo *durante* la connessione: il traffico registrato oggi
  resta protetto.
- **Il canale TLS diventa critico.** Un errore lì compromette anche la PSK. È il prezzo di non avere un
  protocollo dedicato.
- **La revisione esterna non c'è ancora stata.** Se è il vostro mestiere, la
  [issue #117](https://github.com/yuky2020/opensase/issues/117) elenca da dove cominciare.

## Lab

Servono solo Go 1.24 o successivo e la libreria standard. Il programma apre due sessioni TLS in memoria,
calcola la PSK dai due lati e poi prova con un client solo classico. Salvatelo come `main.go`:

```go
package main

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"fmt"
	"math/big"
	"net"
	"time"
)

const label = "EXPORTER-demo-wg-psk-v1"

// Solo TLS 1.3 e solo scambio ibrido: nessun ripiego classico.
func harden(c *tls.Config) *tls.Config {
	c.MinVersion = tls.VersionTLS13
	c.CurvePreferences = []tls.CurveID{tls.X25519MLKEM768}
	return c
}

func selfSigned() tls.Certificate {
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	check(err)
	t := &x509.Certificate{SerialNumber: big.NewInt(1), DNSNames: []string{"edge.test"},
		NotAfter: time.Now().Add(time.Hour)}
	der, err := x509.CreateCertificate(rand.Reader, t, t, key.Public(), key)
	check(err)
	return tls.Certificate{Certificate: [][]byte{der}, PrivateKey: key}
}

// session apre un TLS nuovo e restituisce la PSK calcolata dai due lati.
func session(server, client *tls.Config, context string) (srv, cli []byte, err error) {
	a, b := net.Pipe()
	defer a.Close()
	defer b.Close()
	s, c := tls.Server(a, server), tls.Client(b, client)
	done := make(chan error, 1)
	go func() { done <- s.Handshake() }()
	if err = c.Handshake(); err != nil {
		return nil, nil, err
	}
	if err = <-done; err != nil {
		return nil, nil, err
	}
	ss, cs := s.ConnectionState(), c.ConnectionState()
	if srv, err = ss.ExportKeyingMaterial(label, []byte(context), 32); err != nil {
		return nil, nil, err
	}
	cli, err = cs.ExportKeyingMaterial(label, []byte(context), 32)
	return srv, cli, err
}

func main() {
	cert := selfSigned()
	pool := x509.NewCertPool()
	leaf, err := x509.ParseCertificate(cert.Certificate[0])
	check(err)
	pool.AddCert(leaf)
	server := harden(&tls.Config{Certificates: []tls.Certificate{cert}, SessionTicketsDisabled: true})
	client := harden(&tls.Config{RootCAs: pool, ServerName: "edge.test"})

	for epoch := 0; epoch < 2; epoch++ {
		srv, cli, err := session(server, client, fmt.Sprintf("chiaveA|chiaveB|sessione-1|%d", epoch))
		check(err)
		fmt.Printf("epoca %d  edge %x…  client %x…  uguali: %v\n",
			epoch, srv[:6], cli[:6], string(srv) == string(cli))
	}

	classic := &tls.Config{RootCAs: pool, ServerName: "edge.test",
		CurvePreferences: []tls.CurveID{tls.X25519}}
	_, _, err = session(server, classic, "x")
	fmt.Println("client solo X25519:", err)
}

func check(err error) {
	if err != nil {
		panic(err)
	}
}
```

Lanciatelo con `go run main.go`. Le chiavi cambiano a ogni esecuzione, il resto no:

```text
epoca 0  edge 79d9b0ac9c6c…  client 79d9b0ac9c6c…  uguali: true
epoca 1  edge 63e8ec0f8315…  client 63e8ec0f8315…  uguali: true
client solo X25519: remote error: tls: handshake failure
```

Il programma stampa una parte delle chiavi solo perché sono finte. Con quelle vere non fatelo mai.

Poi provate due modifiche:

1. Date ai due lati un contesto diverso, per esempio epoca 0 da una parte e 1 dall'altra. Le chiavi non
   coincidono più, e nessuno dei due riceve un errore.
2. Aggiungete `tls.X25519` in coda all'elenco di `harden`. Il client classico ora entra.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> nel primo esperimento le chiavi divergono senza errori. In un tunnel vero, come se ne accorge qualcuno?</summary>
<p>Dal silenzio. WireGuard non risponde a un messaggio che non riesce ad autenticare: è una scelta
voluta, che lo rende invisibile a chi scansiona. Con PSK diverse l'handshake semplicemente non si
completa. Dall'esterno è indistinguibile da una porta UDP bloccata o da un Edge spento. Per questo il
client non può limitarsi ad aspettare: deve controllare quando è avvenuto l'ultimo handshake riuscito e,
se passa troppo tempo, ricominciare da una sessione nuova.</p>
</details>
{{< /rawhtml >}}

## Conclusione

WireGuard è rimasto intatto. Il segreto post-quantum arriva da un canale TLS che serviva comunque, ed
entra da un campo che il protocollo prevedeva già. L'idea utile anche altrove è questa: prima di
modificare un protocollo solido, cercate il punto in cui accetta un ingrediente in più.

Quel canale si fida di un certificato. Che cosa succede se qualcuno lo copia? È la storia del
[prossimo capitolo]({{< relref "post/opensase-certificato-rubato" >}}).
