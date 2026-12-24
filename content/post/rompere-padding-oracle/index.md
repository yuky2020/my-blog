---
title: "Leggere un cookie cifrato chiedendo solo sì o no"
description: "Un server che distingue un riempimento valido da uno sbagliato permette di decifrare un messaggio CBC senza la chiave. Il laboratorio legge un cookie intero."
slug: "rompere-padding-oracle"
date: 2026-12-23T18:30:00+01:00
lastmod: 2026-12-23T18:30:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
    - TLS
keywords:
    - padding oracle
    - CBC
    - POODLE
    - cifratura autenticata
image: "cover.png"
toc: true
links:
  - title: "This POODLE Bites"
    description: "L'attacco del 2014 a SSL 3.0."
    website: https://www.openssl.org/~bodo/ssl-poodle.pdf
  - title: "RFC 7366"
    description: "Prima cifrare, poi autenticare, in TLS."
    website: https://www.rfc-editor.org/rfc/rfc7366
---

## Il problema: un messaggio di errore troppo onesto

Un sito conserva i dati della sessione in un cookie cifrato. La chiave è lunga 256 bit e sta solo sul server.
Se il cookie è rovinato, il server risponde "riempimento non valido". Altrimenti prosegue.

Quella differenza basta per leggere l'intero cookie, senza la chiave. L'attacco si chiama **padding oracle**, è
stato descritto da Serge Vaudenay nel 2002, ed è tornato nel 2014 con il nome POODLE.

## Due dettagli della modalità CBC

**Il riempimento.** Un cifrario a blocchi lavora su 16 byte alla volta. Se il testo finisce prima, si completa
con byte che dicono quanti ne mancano: `01`, oppure `02 02`, oppure `03 03 03`. Dopo la decifratura il server
controlla che la coda sia fatta così.

**Lo XOR.** In CBC ogni blocco decifrato viene combinato in XOR con il blocco cifrato *precedente*:

```text
testo = decifra(blocco) XOR blocco_precedente
```

Il blocco precedente viaggia nel cookie, quindi l'attaccante può cambiarlo. Se ne modifica un bit, cambia
esattamente lo stesso bit del testo. Non sa che cosa c'è scritto, ma può spostarlo.

## Il gioco delle 256 domande

L'attaccante prende un blocco e gli mette davanti un blocco inventato. Prova tutti i 256 valori dell'ultimo
byte. Per uno di questi il testo finirà con `01`, e il server dirà che il riempimento è corretto.

```mermaid
sequenceDiagram
    participant A as Attaccante
    participant S as Server
    A->>S: ultimo byte = 00
    S-->>A: riempimento non valido
    A->>S: ultimo byte = 01
    S-->>A: riempimento non valido
    Note over A,S: ...altri tentativi...
    A->>S: ultimo byte = 9c
    S-->>A: valido
    Note over A: 9c XOR 01 = byte prima dello XOR
```

A quel punto sa che `decifra(blocco) XOR 9c` fa `01`, e ricava il valore decifrato. Con lo XOR del *vero* blocco
precedente ottiene il testo. Poi punta a `02 02` per il penultimo byte, e risale fino al primo.

Senza questo appiglio, un blocco avrebbe 2¹²⁸ possibilità. Così ne bastano al massimo 256 per byte.

## Lab

Salvate come `padding.py`:

```python
import hashlib
import hmac
import secrets

B = 16
CHIAVE = secrets.token_bytes(32)


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def giro(i, meta):
    return hmac.digest(CHIAVE, bytes([i]) + meta, "sha256")[:8]


def cifra_blocco(b):
    s, d = b[:8], b[8:]
    for i in range(8):
        s, d = d, xor(s, giro(i, d))
    return s + d


def decifra_blocco(b):
    s, d = b[:8], b[8:]
    for i in reversed(range(8)):
        s, d = xor(d, giro(i, s)), s
    return s + d


def cifra(testo):
    n = B - len(testo) % B
    testo += bytes([n]) * n
    out = [secrets.token_bytes(B)]
    for i in range(0, len(testo), B):
        out.append(cifra_blocco(xor(testo[i:i + B], out[-1])))
    return b"".join(out)


domande = 0


def server(cookie):
    """Dice solo se il riempimento è corretto. Non mostra mai il testo."""
    global domande
    domande += 1
    blocchi = [cookie[i:i + B] for i in range(0, len(cookie), B)]
    ultimo = xor(decifra_blocco(blocchi[-1]), blocchi[-2])
    n = ultimo[-1]
    return 1 <= n <= B and ultimo.endswith(bytes([n]) * n)


def attacca_blocco(precedente, blocco):
    interno = bytearray(B)  # il blocco decifrato, prima dello XOR
    for pos in reversed(range(B)):
        n = B - pos  # il riempimento che vogliamo ottenere
        falso = bytearray(secrets.token_bytes(B))
        for j in range(pos + 1, B):
            falso[j] = interno[j] ^ n
        for prova in range(256):
            falso[pos] = prova
            if not server(bytes(falso) + blocco):
                continue
            if pos:  # è davvero n, o un caso fortunato?
                falso[pos - 1] ^= 1
                if not server(bytes(falso) + blocco):
                    continue
            interno[pos] = prova ^ n
            break
    return xor(interno, precedente)


cookie = cifra("utente=giulia; ruolo=ospite; pin=4417".encode())
pezzi = [cookie[i:i + B] for i in range(0, len(cookie), B)]
chiaro = b"".join(attacca_blocco(a, b) for a, b in zip(pezzi, pezzi[1:]))
print("cookie:  ", cookie.hex()[:48] + "...")
print("trovato: ", chiaro[:-chiaro[-1]].decode())
print("domande: ", domande, f"({domande / len(chiaro):.0f} per byte)")
```

Eseguitelo con `python3 padding.py`:

```text
cookie:   a699eb0e90a2d8e78afa842c4bf6b895019913aad3c6ff06...
trovato:  utente=giulia; ruolo=ospite; pin=4417
domande:  6583 (137 per byte)
```

In media 128 tentativi per byte, più qualche verifica. Il cookie intero costa poche migliaia di richieste, un
numero che un server web riceve in pochi minuti senza farci caso.

La funzione `attacca_blocco` non usa mai `CHIAVE` e non sa nulla del cifrario. Con AES al suo posto non
cambierebbe una riga.

## La correzione

Nascondere il messaggio di errore non basta. Se il server impiega un tempo diverso nei due casi, la risposta sì
o no c'è ancora.

La soluzione è **non decifrare mai dati che qualcuno ha modificato**. Una cifratura autenticata, come AES-GCM o
ChaCha20-Poly1305, controlla prima un codice di integrità. Il blocco inventato viene scartato subito, e sempre
nello stesso modo. TLS 1.3 ammette solo cifrari di questo tipo. Il funzionamento è in
[Cifratura simmetrica e AEAD]({{< relref "post/cifratura-simmetrica-e-aead" >}}).

Se si è costretti a usare CBC, l'ordine conta: prima si cifra, poi si calcola il codice sul testo cifrato, e lo
si verifica prima di ogni altra cosa.

## Che cosa è semplificato

- **Il cifrario è fatto in casa**, una piccola rete di Feistel costruita con HMAC. Serve a non installare
  librerie. Non usatelo altrove.
- **Il server risponde sempre e in modo esplicito.** Nella realtà il sì o no si deduce da un codice HTTP, da un
  reindirizzamento o dal tempo di risposta.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché il programma fa una seconda verifica quando il server risponde "valido"?</summary>
<p>Cercando <code>01</code> si può finire per caso su <code>02 02</code>, che è valido anch'esso. Il programma
cambia il penultimo byte e chiede di nuovo. Se la coda era davvero <code>01</code>, il penultimo byte non conta e
la risposta resta "valido". Se era <code>02 02</code>, il riempimento si rompe e il tentativo viene
scartato.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il cifrario ha retto. A tradire il testo è stato un controllo di cortesia, fatto prima di sapere se i dati
erano autentici.

Nel [prossimo capitolo]({{< relref "post/rompere-compressione" >}}) il server non risponde nemmeno sì o no.
L'attaccante guarda solo quanti byte passano.
