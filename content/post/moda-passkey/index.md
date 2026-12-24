---
title: "Una password che non si può raccontare a nessuno"
description: "Le passkey non viaggiano, non si riusano e non funzionano sui siti sosia. Le tre proprietà, ricostruite in un programma."
slug: "moda-passkey"
date: 2026-12-24T08:09:00+01:00
lastmod: 2026-12-24T08:09:00+01:00
categories:
    - Security
tags:
    - "Passkey"
    - "Autenticazione"
    - "Python"
keywords:
    - "passkey"
    - "WebAuthn"
    - "FIDO2"
    - "phishing"
    - "firma digitale"
image: "cover.png"
toc: true
links:
  - title: "WebAuthn livello 3"
    description: "La specifica del W3C."
    website: https://www.w3.org/TR/webauthn-3/
---

## Il problema: un segreto che si dice ad alta voce

Una password è un segreto strano: per usarlo bisogna **dirlo**. Lo dite al sito, che lo riceve. Se il sito è una copia ben fatta, lo avete detto a un ladro. Se il sito vero viene violato, qualcuno trova di che lavorare.

Con una passkey il segreto non lo dite mai. Dimostrate di averlo.

## La sfida

```mermaid
sequenceDiagram
    participant S as Sito
    participant B as Browser
    participant T as Telefono
    S->>B: sfida casuale
    B->>T: sfida + nome del sito
    Note over T: impronta o PIN,<br/>poi firma
    T-->>S: firma
    Note over S: verifica con la<br/>chiave pubblica
```

Alla registrazione il telefono crea **due chiavi**. Quella privata resta lì. Quella pubblica va al sito, e serve solo a controllare le firme.

A ogni accesso il sito manda un numero casuale, il telefono lo firma, il sito verifica. Il numero cambia sempre, quindi una firma rubata ieri oggi non vale niente.

## Il pezzo geniale è il browser

Chi scrive il nome del sito nella firma? Non voi, e non la pagina. **Il browser**, che sa a quale indirizzo è collegato davvero.

Su `bnaca.example` il browser scrive `bnaca.example`, e il telefono non ha nessuna chiave per quel nome. Non c'è niente da riconoscere, niente a cui stare attenti. Il phishing non fallisce perché siete bravi: fallisce
perché non c'è nulla da rubare.

## Lab

Una firma vera ma con numeri piccoli, adatta a capire e non a proteggere. Salvate come `passkey.py`:

```python
import hashlib
import json
import secrets

# Firma di Schnorr su un gruppo piccolo: solo per capire, non per usarla.
Q = 2**127 - 1
def primo(n):
    return n > 3 and n % 2 and all(pow(a, n - 1, n) == 1 for a in (2, 3, 5, 7, 11, 13))
k = 2
while not primo(k * Q + 1):
    k += 1
P = k * Q + 1
G = pow(2, k, P)

def h(*x):
    return int.from_bytes(hashlib.sha256(repr(x).encode()).digest()) % Q

class Telefono:
    def __init__(self):
        self.chiavi = {}

    def registra(self, sito):
        self.chiavi[sito] = secrets.randbelow(Q - 1) + 1
        return pow(G, self.chiavi[sito], P)             # esce solo la pubblica

    def accedi(self, sito_nel_browser, sfida):
        x = self.chiavi.get(sito_nel_browser)
        if x is None:
            return None                                 # niente chiave, niente firma
        dati = json.dumps({"origin": sito_nel_browser, "challenge": sfida})
        r = secrets.randbelow(Q - 1) + 1
        R = pow(G, r, P)
        return dati, R, (r + x * h(R, dati)) % Q

def verifica(pubblica, sito, sfida, risposta):
    if risposta is None:
        return "nessuna risposta: il telefono non ha chiavi per quel sito"
    dati, R, s = risposta
    if pow(G, s, P) != R * pow(pubblica, h(R, dati), P) % P:
        return "firma falsa"
    d = json.loads(dati)
    if d["origin"] != sito:
        return "firmata per un altro sito"
    if d["challenge"] != sfida:
        return "sfida vecchia: risposta riciclata"
    return "dentro"

t = Telefono()
pubblica = t.registra("banca.example")
s1, s2 = secrets.token_hex(8), secrets.token_hex(8)
buona = t.accedi("banca.example", s1)
print("accesso normale:   ", verifica(pubblica, "banca.example", s1, buona))
print("risposta riusata:  ", verifica(pubblica, "banca.example", s2, buona))
print("sito sosia:        ", verifica(pubblica, "banca.example", s2,
                                      t.accedi("bnaca.example", s2)))
print("il server conserva:", hex(pubblica)[:20] + "...  (non e' un segreto)")
```

Eseguitelo con `python3 passkey.py`:

```text
accesso normale:    dentro
risposta riusata:   sfida vecchia: risposta riciclata
sito sosia:         nessuna risposta: il telefono non ha chiavi per quel sito
il server conserva: 0x302f1bd0f925fb3d3f...  (non e' un segreto)
```

Tre righe, tre proprietà:

- la risposta di prima, riusata, viene respinta: la **sfida** è cambiata;
- sul sito sosia **non parte nemmeno**: manca la chiave;
- quello che il server conserva è pubblico. Se glielo rubano, non serve per entrare.

## Le domande pratiche

- **Se perdo il telefono?** Di solito le passkey sono sincronizzate dal gestore di password o dall'account del telefono. Quindi quell'account diventa importantissimo, e va protetto bene. Chi vuole di più usa due chiavette
  fisiche.
- **L'impronta digitale va al sito?** No. Sblocca la chiave sul telefono, e resta lì.
- **È già tutto risolto?** No. Finché un sito offre "password dimenticata, ti mando un SMS", l'attaccante passerà da quella porta.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> È la stessa cosa del codice a sei cifre?</summary>
<p>No. Il codice lo leggete e lo scrivete, quindi un sito sosia può chiedervelo e usarlo subito. È molto meglio della sola password, ma si può ancora raccontare. Una passkey no.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Per anni si è chiesto alle persone di diventare esperte di indirizzi web. Le passkey tolgono la domanda, ed è il tipo di sicurezza migliore: quella che non richiede attenzione.

Lì la rete serve. Nel [prossimo capitolo]({{< relref "post/moda-local-first" >}}) facciamo il contrario: due telefoni in metropolitana, senza campo, che modificano la stessa lista della spesa.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
