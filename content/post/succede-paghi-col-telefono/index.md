---
title: "Avvicinate il telefono e il caffè è pagato"
description: "Il negozio non riceve il numero della carta, e quello che riceve non serve a niente un secondo dopo. Il trucco è una firma usa e getta."
slug: "succede-paghi-col-telefono"
date: 2026-12-24T11:21:00+01:00
lastmod: 2026-12-24T11:21:00+01:00
categories:
    - Security
tags:
    - "Pagamenti"
    - "HMAC"
    - "Python"
keywords:
    - "pagamento contactless"
    - "tokenizzazione"
    - "EMV"
    - "NFC"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "EMV Payment Tokenisation"
    description: "La pagina di EMVCo sui gettoni che sostituiscono il numero della carta."
    website: https://www.emvco.com/emv-technologies/payment-tokenisation/
---

## Il problema: un numero che apre tutto

Sulla carta di plastica c'è un numero. Chi lo conosce, con la scadenza e il codice dietro, può comprarci qualcosa. È come una password scritta sulla porta, e la mostravate a ogni cassa.

Con il telefono succede una cosa diversa. Dura mezzo secondo, e il negozio alla fine **non sa quale carta avete**.

## Un gettone e una firma

Quando aggiungete la carta al telefono, la banca o il circuito le assegnano un **gettone**: un numero che somiglia a quello della carta ma vale solo su quel dispositivo. Insieme arriva una chiave segreta, custodita in una zona protetta.

Alla cassa il lettore manda l'importo e un numero a caso, la *sfida*. Il telefono risponde con una firma calcolata su tutto.

```mermaid
sequenceDiagram
    participant T as Telefono
    participant P as Terminale di cassa
    participant B as Server della banca
    P->>T: 1,20 euro, sfida 9f3a
    T->>P: gettone + contatore + firma
    P->>B: inoltra
    Note over B: ricalcola la firma,<br/>controlla il contatore
    B->>P: approvato
```

## Lab

Un telefono, una banca e un ladro che ha registrato tutto. La firma è un HMAC; i circuiti veri usano formati loro, ma l'idea è questa. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `cassa.py`:

```python
import hashlib
import hmac

class Telefono:
    def __init__(self, gettone, chiave):
        self.gettone, self.chiave, self.contatore = gettone, chiave, 0

    def paga(self, centesimi, sfida):
        """Il chip firma importo, sfida del POS e contatore. La chiave non esce."""
        self.contatore += 1
        dati = f"{self.gettone}|{centesimi}|{sfida}|{self.contatore}"
        firma = hmac.new(self.chiave, dati.encode(), hashlib.sha256).hexdigest()[:16]
        return {"dati": dati, "firma": firma}

class Banca:
    def __init__(self):
        self.carte = {"4000-GETTONE-77": (b"chiave-nel-chip", "carta vera di Anna")}
        self.ultimo = {}

    def autorizza(self, p, centesimi, sfida):
        gettone, importo, s, contatore = p["dati"].split("|")
        if gettone not in self.carte:
            return "rifiutato: carta sconosciuta"
        chiave, conto = self.carte[gettone]
        giusta = hmac.new(chiave, p["dati"].encode(), hashlib.sha256).hexdigest()[:16]
        if not hmac.compare_digest(giusta, p["firma"]):
            return "rifiutato: firma falsa"
        if (int(importo), s) != (centesimi, sfida):
            return "rifiutato: firma di un altro pagamento"
        if int(contatore) <= self.ultimo.get(gettone, 0):
            return "rifiutato: contatore gia' visto"
        self.ultimo[gettone] = int(contatore)
        return f"approvato, {centesimi / 100:.2f} euro dalla {conto}"

telefono, banca = Telefono("4000-GETTONE-77", b"chiave-nel-chip"), Banca()
caffe = telefono.paga(120, "9f3a")
print("il negozio vede:  ", caffe["dati"], caffe["firma"])
print("caffe':           ", banca.autorizza(caffe, 120, "9f3a"))
print("stesso messaggio: ", banca.autorizza(caffe, 120, "9f3a"))
print("altro negozio:    ", banca.autorizza(caffe, 120, "51c0"))
caro = {"dati": caffe["dati"].replace("|120|", "|90000|"), "firma": caffe["firma"]}
print("importo cambiato: ", banca.autorizza(caro, 90000, "9f3a"))
```

Il risultato, uguale a quello di `python3 cassa.py`:

```text
il negozio vede:   4000-GETTONE-77|120|9f3a|1 9825a27ce832acce
caffe':            approvato, 1.20 euro dalla carta vera di Anna
stesso messaggio:  rifiutato: contatore gia' visto
altro negozio:     rifiutato: firma di un altro pagamento
importo cambiato:  rifiutato: firma falsa
```

Il ladro ha in mano il messaggio completo, e non ci fa niente. Ripeterlo non funziona, perché il **contatore** è già passato. Usarlo in un altro negozio nemmeno, perché la **sfida** è diversa. Cambiare l'importo rompe la **firma**.

## Che cosa resta scoperto

- **Il telefono sbloccato.** La firma dice che il telefono ha accettato, non che siete stati voi. Per questo prima chiede il volto, il dito o il codice.
- **La distanza.** Due complici possono fare da ponte radio tra il vostro telefono e una cassa lontana. Si chiama *relay*: la firma è vera, è il posto a essere sbagliato.
- **La carta di plastica fa metà del lavoro.** Anche il suo chip firma ogni pagamento, quindi ripetere il messaggio non funziona. Al lettore però comunica il numero vero, non un gettone.
- **La spesa si vede lo stesso.** Il negozio non sa il numero della carta, ma la banca sa dove, quando e quanto.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Se perdo il telefono devo bloccare la carta?</summary>
<p>Di solito basta disattivare il gettone, e la carta di plastica continua a funzionare. Fatelo comunque subito, dal servizio "trova dispositivo" o chiamando la banca.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un segreto che si mostra prima o poi si perde. Un segreto che **firma** può restare chiuso a chiave per anni.

Il telefono parla con la cassa via radio. Con i cartelli invece parla con la fotocamera, anche se sono macchiati: lo vediamo nel [prossimo capitolo]({{< relref "post/succede-inquadri-un-qr" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
