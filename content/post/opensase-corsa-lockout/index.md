---
title: "Cinque tentativi, duecento risposte: la corsa contro il lockout"
description: "Dopo cinque password sbagliate l'account si blocca. A meno che non arrivino tutte insieme. Una race condition vera in OpenSASE, la correzione e i limiti che diventano armi."
slug: "opensase-corsa-lockout"
date: 2026-12-23T13:23:00+01:00
lastmod: 2026-12-23T13:23:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Authentication
    - MFA
    - Python
keywords:
    - race condition
    - account lockout
    - TOCTOU
    - brute force parallelo
    - rate limiting
image: "cover.png"
toc: true
links:
  - title: "La correzione"
    description: "La richiesta numero 167, con i test in parallelo."
    website: https://github.com/yuky2020/opensase/pull/167
  - title: "ADR-0061 di OpenSASE"
    description: "Gli utenti locali: password, codici e blocchi."
    website: https://yuky2020.github.io/opensase/adr/0061-local-users/
  - title: "CWE-367"
    description: "Time-of-check time-of-use, la famiglia di questo errore."
    website: https://cwe.mitre.org/data/definitions/367.html
---

## Il problema: una regola che tutti sanno scrivere

Chi non ha un fornitore di identità può creare utenti direttamente in OpenSASE, con una password e un codice
a sei cifre dal telefono. Sei cifre sono un milione di combinazioni: poche, se si può provare all'infinito.

Quindi c'è un blocco. Dopo cinque errori di fila l'account si ferma per quindici minuti. Il codice, a
parole:

1. l'account è bloccato? Se sì, rifiuta;
2. controlla password e codice;
3. se sono sbagliati, aggiungi uno al contatore. A cinque, blocca.

È corretto, passa i test e sembra ovvio. Ha un buco grande quanto il punto 2.

## Tutti dentro insieme

Il punto 2 è **lento di proposito**. Una password si protegge con un
[hash costoso]({{< relref "post/password-hashing-argon2" >}}), qui 600.000 giri di PBKDF2, così chi ruba il
database fatica a indovinarla. Quel ritardo è una difesa.

Ora un attaccante manda duecento tentativi nello stesso istante:

```mermaid
sequenceDiagram
    participant A as Tentativo 1
    participant B as Tentativi 2-200
    participant C as Contatore
    A->>C: bloccato? no (0 errori)
    B->>C: bloccato? no (0 errori)
    Note over A,B: calcolano tutti l'hash
    A->>C: errore, +1
    B->>C: errore, +199
    Note over C: ora blocca, troppo tardi
```

Tutti leggono il contatore quando vale ancora zero. Il blocco scatta, ma le duecento risposte sono già
partite. La difesa lenta ha allargato la finestra che serviva all'attacco.

Questo schema ha un nome, **TOCTOU**: *time of check, time of use*. Tra il momento in cui si controlla e
quello in cui si agisce, il mondo è cambiato. È lo stesso errore visto con
[il DNS rebinding]({{< relref "post/opensase-confini-tenant" >}}), dove a cambiare era un indirizzo.

## La correzione: pagare prima

L'idea è contare il tentativo **prima** di sapere come andrà a finire. Come una cauzione: la versi
all'ingresso, e se la password è giusta te la restituiscono.

1. In un passo solo, indivisibile: se il contatore è sotto cinque, aggiungi uno; altrimenti rifiuta.
2. Controlla password e codice.
3. Se sono giusti, azzera il contatore.

Il "passo solo" deve farlo il database. Un lucchetto nella memoria del programma non basta quando i server
sono più di uno, perché ognuno avrebbe il proprio.

Se il programma si ferma a metà, il tentativo resta contato. È l'errore dal lato giusto.

## I limiti possono diventare armi

Correggendo questo, ne sono emersi altri tre. Ogni limite è anche uno strumento per chi lo fa scattare
apposta.

**Il limite condiviso.** Gli accessi iniziati e non finiti occupano memoria, quindi avevano un tetto:
10.000 in tutta l'installazione. Bastava aprirne diecimila, senza alcuna credenziale, per impedire a
**tutti** i tenant di entrare per dieci minuti. Ora il tetto è per tenant, e quando è pieno esce il più
vecchio invece di respingere il nuovo.

**L'indirizzo che non finisce mai.** Il limite per indirizzo contava quelli IPv6 uno per uno. Ma una normale
linea domestica ne riceve 18 miliardi di miliardi: basta cambiarlo a ogni tentativo. Ora si conta il blocco
/64, cioè la linea.

**La difesa che consuma.** Se ogni tentativo costa un calcolo pesante, mille tentativi bloccano il server.
Ora gli hash girano in un numero limitato di posti, metà dei processori. Chi non trova posto entro cinque
secondi riceve "riprova più tardi".

C'era già invece una scelta contro il dispetto più semplice: bloccare un collega sbagliando la password al
posto suo. Se l'account accetta accessi solo da certe reti, i tentativi dalle altre vengono rifiutati ma
**non contano**.

## Che cosa non copre

- **Il dispetto dalla rete giusta.** Chi si trova in una rete ammessa può ancora bloccare un account per
  quindici minuti. È il prezzo di ogni lockout.
- **L'attacco lento.** Quattro tentativi, poi una pausa. Contro quello servono il secondo fattore e qualcuno
  che guardi il registro, dove ogni rifiuto è scritto con il motivo vero.
- **Il phishing.** Un codice a sei cifre si può farsi dettare. Le passkey resisterebbero, ma per gli utenti
  locali non ci sono ancora.

## Lab

Duecento tentativi contro un limite di cinque, prima uno alla volta e poi insieme. Salvate come `corsa.py`:

```python
import threading
import time

LIMITE = 5


class Account:
    def __init__(self):
        self.falliti, self.risposte = 0, 0
        self.lucchetto = threading.Lock()


def lento_hash():
    time.sleep(0.05)              # il calcolo dell'hash della password


def controlla_poi_conta(a):
    if a.falliti >= LIMITE:       # 1. controllo
        return
    lento_hash()                  # 2. qui passano tutti gli altri
    with a.lucchetto:
        a.risposte += 1
        a.falliti += 1            # 3. conto


def conta_poi_controlla(a):
    with a.lucchetto:             # prenota il tentativo in un passo solo
        if a.falliti >= LIMITE:
            return
        a.falliti += 1
    lento_hash()
    with a.lucchetto:
        a.risposte += 1


for prova in (controlla_poi_conta, conta_poi_controlla):
    for insieme in (1, 200):
        a = Account()
        for _ in range(200 // insieme):
            t = [threading.Thread(target=prova, args=(a,)) for _ in range(insieme)]
            [x.start() for x in t]
            [x.join() for x in t]
        print(f"{prova.__name__:20} {insieme:3} alla volta: {a.risposte:3} password provate")
```

Eseguitelo con `python3 corsa.py`:

```text
controlla_poi_conta    1 alla volta:   5 password provate
controlla_poi_conta  200 alla volta: 200 password provate
conta_poi_controlla    1 alla volta:   5 password provate
conta_poi_controlla  200 alla volta:   5 password provate
```

La prima riga è il test che scrivono tutti: cinque tentativi, blocco, verde. La seconda è lo stesso codice
con gli stessi dati, solo più in fretta: **duecento**.

Un controllo di sicurezza provato solo in sequenza non è provato. Il test aggiunto a OpenSASE lancia
venticinque tentativi in parallelo e pretende al massimo cinque risposte.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non mettere un lucchetto attorno a tutto, controllo e hash compresi?</summary>
<p>Funzionerebbe, con un tentativo alla volta per account. Ma il lucchetto resterebbe chiuso per tutta la
durata dell'hash, e con più server dovrebbe stare nel database, tenendo aperta una transazione per ogni
password sbagliata. Contare prima ottiene lo stesso limite con un aggiornamento che dura un istante.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Ogni volta che leggete "se non ha superato il limite, allora fai", chiedetevi quanti possono leggere quella
riga nello stesso momento. Vale per le password, per i codici sconto e per l'ultimo biglietto di un
concerto.

Con questo si chiude il primo giro di *Dentro OpenSASE*: dal tunnel al browser, passando per i confini e gli
errori. Il secondo comincia dal [prossimo
capitolo]({{< relref "post/opensase-regole-non-linguaggio" >}}): una regola scritta male che nessuno segnala. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
