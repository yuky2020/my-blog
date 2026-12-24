---
title: "Maggiorenne sì, data di nascita no"
description: "I portafogli digitali europei promettono di mostrare un solo dato alla volta. Il meccanismo sono buste chiuse e impronte, e un pizzico di sale."
slug: "moda-wallet"
date: 2026-12-24T08:49:00+01:00
lastmod: 2026-12-24T08:49:00+01:00
categories:
    - Security
tags:
    - "Identità digitale"
    - "SD-JWT"
    - "Python"
keywords:
    - "EUDI wallet"
    - "IT-Wallet"
    - "SD-JWT"
    - "selective disclosure"
    - "eIDAS 2"
image: "cover.png"
toc: true
links:
  - title: "RFC 9901"
    description: "Selective Disclosure for JSON Web Tokens."
    website: https://www.rfc-editor.org/rfc/rfc9901.html
---

## Il problema: il documento dice troppo

Per entrare in un locale vi chiedono se siete maggiorenni. Voi mostrate un documento con nome, cognome, data e luogo di nascita, indirizzo, numero e foto. La domanda era **sì o no**.

Nel mondo di carta non si può fare altrimenti. In quello digitale sì, ed è una delle promesse del portafoglio europeo di identità, che gli Stati dell'Unione devono mettere a disposizione entro la fine del 2026. L'Italia ha il suo IT-Wallet, dentro
l'app IO.

## La difficoltà

Se il Comune firma un documento con cinque dati e voi ne cancellate quattro, **la firma non torna più**. Una firma copre tutto o niente.

Il rimedio è non firmare i dati, ma le loro **impronte**.

```mermaid
flowchart LR
    C["ico:certificato Comune"] -- "firma 4 impronte" --> D["ico:documento Documento"]
    C -- "4 buste chiuse" --> U["ico:utente Voi"]
    U -- "documento + una busta" --> B["ico:lente Chi controlla"]
    D --> U
    B --> R["ico:ok Impronta presente,<br/>firma valida"]
```

Immaginate quattro buste sigillate, ciascuna con un dato. Il documento firmato contiene solo le impronte delle buste. Al bar consegnate il documento e **una** busta. Chi controlla la apre, calcola l'impronta e la trova nell'elenco. Delle altre sa solo che
esistono.

Lo standard si chiama **SD-JWT**, ed è diventato la RFC 9901.

## Lab

Un documento, due situazioni e un tentativo di imbroglio. La firma del lab usa una chiave condivisa finta: quella vera è a chiave pubblica, così tutti possono verificare e solo il Comune può firmare. Salvate come `buste.py`:

```python
import base64
import hashlib
import hmac
import json
import secrets

CHIAVE = b"chiave-del-comune"       # finta; nel vero c'e' una firma a chiave pubblica

def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def firma(testo):
    return b64(hmac.new(CHIAVE, testo.encode(), hashlib.sha256).digest())

def busta(nome, valore):
    """Un dato chiuso: sale casuale, nome, valore."""
    return b64(json.dumps([secrets.token_urlsafe(16), nome, valore]).encode())

def impronta(b):
    return b64(hashlib.sha256(b.encode()).digest())

def emetti(dati):
    buste = {k: busta(k, v) for k, v in dati.items()}
    corpo = json.dumps({"iss": "comune.example",
                        "_sd": sorted(impronta(b) for b in buste.values())})
    return (corpo, firma(corpo)), buste

def verifica(documento, mostrate):
    corpo, f = documento
    if not hmac.compare_digest(f, firma(corpo)):
        return "documento falso"
    ammesse = json.loads(corpo)["_sd"]
    r = {}
    for b in mostrate:
        if impronta(b) not in ammesse:
            return "dato non firmato dal comune"
        _, nome, valore = json.loads(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)))
        r[nome] = valore
    return r

documento, buste = emetti({"nome": "Anna Rossi", "nascita": "1990-04-02",
                           "indirizzo": "via Roma 1", "maggiorenne": True})
print("il documento contiene:", len(json.loads(documento[0])["_sd"]), "impronte, tipo",
      json.loads(documento[0])["_sd"][0][:16] + "...")
print("al bar mostro:  ", verifica(documento, [buste["maggiorenne"]]))
print("in posta mostro:", verifica(documento, [buste["nome"], buste["indirizzo"]]))
print("dato inventato: ", verifica(documento, [busta("maggiorenne", True)]))

senza_sale = {hashlib.sha256(f"1990-{m:02}-{g:02}".encode()).hexdigest(): (g, m)
              for m in range(1, 13) for g in range(1, 32)}
vista = hashlib.sha256(b"1990-04-02").hexdigest()
print("senza sale, la data si indovina:", senza_sale[vista], f"su {len(senza_sale)} prove")
```

Eseguitelo con `python3 buste.py`:

```text
il documento contiene: 4 impronte, tipo 2T5GMpud1bCsW2IC...
al bar mostro:   {'maggiorenne': True}
in posta mostro: {'nome': 'Anna Rossi', 'indirizzo': 'via Roma 1'}
dato inventato:  dato non firmato dal comune
senza sale, la data si indovina: (2, 4) su 372 prove
```

Al bar passa solo `maggiorenne`. In posta, nome e indirizzo. Una busta fabbricata in casa viene respinta, perché la sua impronta non è nell'elenco.

## A che serve il sale

L'ultima riga spiega il dettaglio più importante. Un'impronta non si può invertire, ma **si può indovinare**. Le date di nascita in un anno sono 366. Si calcola l'impronta di tutte e si confronta.

Per questo in ogni busta c'è un numero casuale lungo, il **sale**. Senza conoscerlo, provare le date non serve a niente.

## Che cosa resta aperto

- **Riconoscibili lo stesso.** Se mostrate sempre lo stesso documento firmato, due negozi possono confrontare le firme e capire che siete la stessa persona. Un rimedio pratico è avere tante copie usa e getta.
- **Prestare il telefono.** Il documento va legato a una chiave del dispositivo, altrimenti un maggiorenne può servire tutta la classe.
- **Chiedere troppo.** La tecnica permette di mostrare poco. Se un sito pretende tutto, e voi accettate, non è servita. Qui decidono le regole, non la crittografia.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Il Comune sa dove uso il documento?</summary>
<p>Con questo meccanismo chi controlla può verificare la firma senza chiamare nessuno, quindi non deve per forza saperlo. Dipende però da come viene fatto il controllo delle revoche. È una delle domande giuste da porre a ogni sistema di questo tipo.</p>
</details>
{{< /rawhtml >}}

## Conclusione

La privacy migliore non è promettere di non guardare. È non dover mostrare.

Si può andare ancora oltre: convincere qualcuno di sapere un segreto senza mostrargli proprio niente. Sembra un gioco di prestigio, ed è l'ultimo capitolo: il [prossimo capitolo]({{< relref "post/moda-conoscenza-zero" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
