---
title: "Due firme, una chiave privata"
description: "In ECDSA un numero ripetuto basta per calcolare la chiave privata. È successo alla PlayStation 3. Il laboratorio la ricava da due firme e ne falsifica una terza."
slug: "rompere-ecdsa-nonce"
date: 2026-12-23T18:20:00+01:00
lastmod: 2026-12-23T18:20:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - ECDSA
    - nonce riusato
    - RFC 6979
    - PlayStation 3
image: "cover.png"
toc: true
links:
  - title: "RFC 6979"
    description: "ECDSA con k ricavato dal messaggio."
    website: https://www.rfc-editor.org/rfc/rfc6979
  - title: "Console Hacking 2010"
    description: "La presentazione al 27C3."
    website: https://media.ccc.de/v/27c3-4087-en-console_hacking_2010
  - title: "PuTTY: vuln-p521-bias"
    description: "La falla delle chiavi P-521."
    website: https://www.chiark.greenend.org.uk/~sgtatham/putty/wishlist/vuln-p521-bias.html
---

## Il problema: una firma perfetta, usata due volte

Alla fine del 2010, a una conferenza di Berlino, un gruppo di ricercatori mostrò come firmare software per la
PlayStation 3 al posto di Sony. Non avevano rubato la chiave. L'avevano **calcolata**, partendo da firme che
chiunque possedeva.

L'algoritmo era ECDSA, lo stesso usato ancora oggi da molti certificati TLS. Era sano. L'errore stava in un
numero che doveva cambiare a ogni firma, ed era sempre uguale.

## Il numero che nessuno guarda

Per firmare un messaggio, ECDSA usa la chiave privata `d` e un numero casuale `k`, nuovo ogni volta. La firma
è una coppia di valori:

- `r` dipende solo da `k`;
- `s = (h + r·d) / k`, dove `h` è l'hash del messaggio. I conti si fanno modulo un numero primo `n`, pubblico.

Chi riceve la firma conosce `r`, `s` e `h`. Mancano `d` e `k`: un'equazione, due incognite. Non si risolve.

Ora firmiamo un secondo messaggio con lo stesso `k`:

```text
s1 = (h1 + r·d) / k
s2 = (h2 + r·d) / k
```

Due equazioni, due incognite. È algebra delle medie: si sottrae la seconda dalla prima e `d` sparisce.

```text
k = (h1 − h2) / (s1 − s2)
d = (s1·k − h1) / r
```

```mermaid
flowchart LR
    F1["ico:documento Firma 1<br/>r, s1"] --> X["ico:lente Stesso r?"]
    F2["ico:documento Firma 2<br/>r, s2"] --> X
    X -- "sì" --> K["k"]
    K --> D["ico:chiave Chiave<br/>privata"]
    style D fill:#fde2e4,stroke:#e63946
```

L'indizio è in piena vista: se due firme della stessa chiave hanno lo stesso `r`, il danno è fatto.

## Lab

Salvate come `nonce.py`. Le prime funzioni sono ECDSA sulla curva P-256, scritta da zero. L'attacco vero sono
due righe verso la fine:

```python
import hashlib
import secrets

# Curva P-256: parametri pubblici
P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
G = (0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
     0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)


def somma(a, b):
    if a is None or b is None:
        return a or b
    if a[0] == b[0] and (a[1] + b[1]) % P == 0:
        return None
    if a == b:
        m = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, P) % P
    else:
        m = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (m * m - a[0] - b[0]) % P
    return x, (m * (a[0] - x) - a[1]) % P


def per(k, punto):
    r = None
    while k:
        if k & 1:
            r = somma(r, punto)
        punto, k = somma(punto, punto), k >> 1
    return r


def h(msg):
    return int.from_bytes(hashlib.sha256(msg).digest())


def firma(d, msg, k):
    r = per(k, G)[0] % N
    return r, pow(k, -1, N) * (h(msg) + r * d) % N


def verifica(Q, msg, r, s):
    w = pow(s, -1, N)
    return somma(per(h(msg) * w % N, G), per(r * w % N, Q))[0] % N == r


# Il produttore: chiave segreta d, chiave pubblica Q
d = secrets.randbelow(N - 1) + 1
Q = per(d, G)

# L'errore: lo stesso k per due firme
k = secrets.randbelow(N - 1) + 1
m1, m2 = b"aggiornamento 1.0", b"aggiornamento 1.1"
r1, s1 = firma(d, m1, k)
r2, s2 = firma(d, m2, k)
print("firme valide:  ", verifica(Q, m1, r1, s1), verifica(Q, m2, r2, s2))
print("r identico:    ", r1 == r2)

# L'attaccante ha solo messaggi e firme
k_trovato = (h(m1) - h(m2)) * pow(s1 - s2, -1, N) % N
d_trovato = (s1 * k_trovato - h(m1)) * pow(r1, -1, N) % N
print("chiave trovata:", d_trovato == d)

# E adesso firma quello che vuole
falso = b"aggiornamento 6.6.6"
r, s = firma(d_trovato, falso, secrets.randbelow(N - 1) + 1)
print("falso accettato:", verifica(Q, falso, r, s))
```

Eseguitelo con `python3 nonce.py`:

```text
firme valide:   True True
r identico:     True
chiave trovata: True
falso accettato: True
```

Le due firme sono valide, quindi nessun test se ne sarebbe accorto. Dopo l'attacco è valida anche quella
dell'aggiornamento falso, e chi verifica non ha modo di distinguerla.

## La correzione

Un generatore buono riduce il rischio, ma non protegge da un bug o da una macchina virtuale ripristinata da
uno snapshot, che può ripetere gli stessi numeri. Meglio togliere il caso dalla formula.

**RFC 6979** ricava `k` dalla chiave privata e dal messaggio, con un HMAC. Messaggi diversi danno `k` diversi,
sempre. **Ed25519** segue la stessa idea fin dall'inizio, e per un progetto nuovo è una buona scelta.

Non serve nemmeno una ripetizione esatta. Nel 2024 si scoprì che PuTTY, con le chiavi P-521, generava `k` con
i primi 9 bit sempre a zero. Bastavano circa 60 firme per ricavare la chiave privata.

## Che cosa è semplificato

- **La curva è scritta per essere letta.** Non è a tempo costante e non controlla i dati in ingresso. Per il
  codice vero si usa una libreria.
- **Il `k` ripetuto è voluto.** Con numeri casuali corretti, una ripetizione su P-256 non capita.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> se firmo due volte lo stesso messaggio con lo stesso k, perdo la chiave?</summary>
<p>No. Le due firme sono identiche, quindi la seconda equazione è una copia della prima e non aggiunge nulla.
È quello che succede con RFC 6979: stesso messaggio, stesso <code>k</code>, stessa firma. Il pericolo nasce
quando <code>k</code> resta uguale e il messaggio cambia.</p>
</details>
{{< /rawhtml >}}

## Conclusione

La sicurezza di una chiave da 256 bit dipendeva da un secondo numero, che nel codice sembrava un dettaglio. Come
funzionano le firme quando tutto va bene è in
[Firme digitali]({{< relref "post/firme-digitali" >}}).

Nel [prossimo capitolo]({{< relref "post/rompere-padding-oracle" >}}) non serve nemmeno un'equazione: basta un
server che risponde sì o no.
