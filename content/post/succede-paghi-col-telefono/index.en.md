---
title: "Tap your phone and the coffee is paid"
description: "The shop doesn't get your card number, and what it does get is useless a second later. The trick is a throwaway signature."
slug: "succede-paghi-col-telefono"
date: 2026-12-24T11:21:00+01:00
lastmod: 2026-12-24T11:21:00+01:00
categories:
    - Security
tags:
    - "Payments"
    - "HMAC"
    - "Python"
keywords:
    - "contactless payment"
    - "tokenisation"
    - "EMV"
    - "NFC"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "EMV Payment Tokenisation"
    description: "EMVCo's page on the tokens that replace the card number."
    website: https://www.emvco.com/emv-technologies/payment-tokenisation/
---

## The problem: one number that opens everything

On the plastic card there is a number. Whoever knows it, with the expiry date and the code on the back, can buy something with it. It is like a password written on the door, and you showed it at every till.

With a phone something different happens. It lasts half a second, and in the end the shop **doesn't know which card you have**.

## A token and a signature

When you add the card to your phone, the bank or the card network assigns it a **token**: a number that looks like the card's but is only valid on that device. Along with it comes a secret key, kept in a protected area.

At the till the reader sends the amount and a random number, the *challenge*. The phone replies with a signature computed over everything.

```mermaid
sequenceDiagram
    participant T as Phone
    participant P as Payment terminal
    participant B as Bank server
    P->>T: 1.20 euros, challenge 9f3a
    T->>P: token + counter + signature
    P->>B: forwards
    Note over B: recomputes the signature,<br/>checks the counter
    B->>P: approved
```

## Lab

A phone, a bank and a thief who recorded everything. The signature is an HMAC; real card networks use formats of their own, but this is the idea. Press **Run** below: it runs in your browser. Or save it as `cassa.py`:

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

The result, the same as `python3 cassa.py`:

```text
il negozio vede:   4000-GETTONE-77|120|9f3a|1 9825a27ce832acce
caffe':            approvato, 1.20 euro dalla carta vera di Anna
stesso messaggio:  rifiutato: contatore gia' visto
altro negozio:     rifiutato: firma di un altro pagamento
importo cambiato:  rifiutato: firma falsa
```

The output is in Italian. The first line is what the shop sees, then the coffee is approved from Anna's real card, and the same message again, another shop and a changed amount are all refused. The thief holds the complete message, and can do nothing with it. Replaying it doesn't work, because the **counter** has already gone past. Using it in another shop doesn't either, because the **challenge** is different. Changing the amount breaks the **signature**.

## What stays exposed

- **The unlocked phone.** The signature says the phone agreed, not that it was you. That's why it first asks for your face, finger or code.
- **Distance.** Two accomplices can act as a radio bridge between your phone and a far-off till. It's called a *relay*: the signature is genuine, it's the place that is wrong.
- **The plastic card does half the job.** Its chip also signs every payment, so replaying the message doesn't work. But it gives the reader the real number, not a token.
- **The purchase is still visible.** The shop doesn't know your card number, but the bank knows where, when and how much.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> If I lose my phone, do I have to block the card?</summary>
<p>Usually it's enough to disable the token, and the plastic card keeps working. Do it right away anyway, from the "find my device" service or by calling your bank.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A secret that gets shown is sooner or later lost. A secret that **signs** can stay locked away for years.

The phone talks to the till by radio. With signs, instead, it talks through the camera, even when they are stained: we'll see that in the [next chapter]({{< relref "post/succede-inquadri-un-qr" >}}).

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
