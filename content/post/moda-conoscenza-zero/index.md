---
title: "Dimostrare un segreto senza dirne nemmeno un pezzo"
description: "Le prove a conoscenza zero sembrano impossibili finché non se ne fa una. Bastano una moneta, venti giri e un numero primo."
slug: "moda-conoscenza-zero"
date: 2026-12-24T08:54:00+01:00
lastmod: 2026-12-24T08:54:00+01:00
categories:
    - Cryptography
tags:
    - "Zero-knowledge"
    - "Crittografia"
    - "Python"
keywords:
    - "zero-knowledge proof"
    - "Schnorr"
    - "prova interattiva"
    - "zk"
image: "cover.png"
toc: true
links:
  - title: "Zero-knowledge proof"
    description: "La storia dell'idea, dagli anni Ottanta."
    website: https://en.wikipedia.org/wiki/Zero-knowledge_proof
---

## Il problema: "fidati, lo so"

Anna conosce un numero segreto. Bruno vuole una prova. Se Anna lo rivela, il segreto è finito. Se non lo rivela, come fa Bruno a crederle?

Una **prova a conoscenza zero** convince Bruno, e alla fine lui non sa **niente** in più. Non può nemmeno raccontarlo a Carla in modo credibile.

## La grotta

La spiegazione classica è una grotta ad anello, con una porta chiusa in fondo. Anna dice di avere la chiave. Entra da sola e prende un lato a caso. Bruno arriva all'ingresso e grida: "esci da destra!".

Se Anna ha la chiave, può sempre obbedire. Se bluffa, ci riesce solo quando per fortuna era già dal lato giusto: una volta su due. Dopo venti giri senza errori, la fortuna non è più una spiegazione.

```mermaid
sequenceDiagram
    participant A as Utente Anna
    participant B as Utente Bruno
    A->>B: 1. impegno R
    B->>A: 2. moneta: 0 oppure 1
    A->>B: 3. risposta s
    Note over B: controlla,<br/>e si ricomincia
```

L'ordine è tutto. Anna si impegna **prima** di conoscere la moneta. Se la sapesse, potrebbe preparare la risposta giusta senza avere il segreto.

## Lab

La grotta fatta di numeri. Anna conosce `segreto`, tutti conoscono `pubblico`, e passare dal secondo al primo, con numeri abbastanza grandi, è impraticabile. L'impostore prova a indovinare la moneta. I nostri numeri sono piccoli: servono a capire, non a
proteggere. Salvate come `grotta.py`:

```python
import random
import secrets

P = 2**127 - 1                       # un numero primo
G = 3
ORDINE = P - 1

segreto = secrets.randbelow(ORDINE)  # lo conosce solo Anna
pubblico = pow(G, segreto, P)        # lo conoscono tutti

def controlla(R, sfida, s):
    return pow(G, s, P) == R * pow(pubblico, sfida, P) % P

def anna(rng):
    r = secrets.randbelow(ORDINE)
    R = pow(G, r, P)                              # 1. impegno
    sfida = rng.randrange(2)                      # 2. moneta di chi verifica
    return R, sfida, (r + sfida * segreto) % ORDINE   # 3. risposta

def impostore(rng):
    scommessa = rng.randrange(2)                  # deve indovinare la moneta prima
    s = secrets.randbelow(ORDINE)
    R = pow(G, s, P) * pow(pubblico, -scommessa, P) % P
    return R, rng.randrange(2), s

rng = random.Random(9)
print("giri   Anna convince   l'impostore convince")
for giri in (1, 5, 10, 20):
    N = 2000
    a, b = (sum(all(controlla(*chi(rng)) for _ in range(giri))
                for _ in range(N)) / N for chi in (anna, impostore))
    print(f"{giri:4}   {a:13.0%}   {b:20.2%}   (teoria {0.5 ** giri:.4%})")

# Se Anna riusa lo stesso r con due sfide diverse, il segreto esce
r = secrets.randbelow(ORDINE)
s0, s1 = r, (r + segreto) % ORDINE
print("\nstesso r usato due volte, segreto ricavato:", (s1 - s0) % ORDINE == segreto)
```

Eseguitelo con `python3 grotta.py`:

```text
giri   Anna convince   l'impostore convince
   1            100%                 50.35%   (teoria 50.0000%)
   5            100%                  2.55%   (teoria 3.1250%)
  10            100%                  0.10%   (teoria 0.0977%)
  20            100%                  0.00%   (teoria 0.0001%)

stesso r usato due volte, segreto ricavato: True
```

Anna convince sempre. L'impostore una volta su due con un giro, tre su cento con cinque, e con venti giri nessuna delle duemila prove. In teoria una su un milione.

## Perché Bruno non impara niente

Ecco l'argomento più bello. Guardate la funzione `impostore`: quando azzecca la moneta, produce una conversazione **perfettamente valida senza conoscere il segreto**.

Quindi una trascrizione della conversazione non contiene informazioni sul segreto, perché chiunque potrebbe fabbricarne una uguale, scegliendo la moneta da solo. A convincere Bruno non è il testo. È il fatto di aver lanciato lui la moneta, dal vivo.

## L'errore fatale

L'ultima riga mostra che cosa succede se Anna usa due volte lo stesso numero casuale. Due risposte, una sottrazione, e il segreto esce. È lo stesso errore che si vede in
[Due firme, una chiave privata]({{< relref "post/rompere-ecdsa-nonce" >}}).

## A che cosa serve

- **Firme digitali.** Sostituendo la moneta con un'impronta crittografica, che nessuno può pilotare, la conversazione diventa un messaggio solo. Le firme di Schnorr, usate nel capitolo sulle passkey, nascono così.
- **Calcoli delegati.** "Ho eseguito questo programma enorme e il risultato è 7, ecco una prova breve". È la parte di cui si parla di più, soprattutto nelle blockchain. Le tecniche sono molto più complicate, ma il gioco è lo stesso.
- **Identità.** "Ho più di diciotto anni", senza buste e senza una firma riconoscibile. È la strada per superare i limiti visti nel capitolo precedente.

Una prova dimostra esattamente la frase scritta, niente di più. "Conosco il segreto di questa chiave" non vuol dire "sono Anna". Gli errori più seri, in questi sistemi, stanno spesso nella frase da dimostrare e non nella matematica.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora è vera al cento per cento?</summary>
<p>No: resta una probabilità di inganno, che si sceglie. Con venti giri è una su un milione, con centoventotto è così piccola che ha più senso preoccuparsi di un guasto al computer.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Per dimostrare qualcosa di solito si mostrano le carte. Qui si dimostra di saper vincere, sempre, qualunque carta esca.

La serie finisce qui. Dieci parole di moda, e sotto quasi sempre un'idea semplice: firmare una sfida, scrivere un diario, accettare un piccolo errore. La moda passa, quelle restano.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
