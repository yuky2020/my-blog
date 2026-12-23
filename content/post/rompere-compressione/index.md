---
title: "La lunghezza che tradisce il segreto"
description: "Comprimere prima di cifrare lascia uscire informazioni dalla lunghezza. Il laboratorio ricostruisce un token CSRF guardando solo quanti byte passano, come CRIME e BREACH."
slug: "rompere-compressione"
date: 2026-12-23T18:40:00+01:00
lastmod: 2026-12-23T18:40:00+01:00
categories:
    - Security
tags:
    - Python
    - TLS
    - Web Security
keywords:
    - BREACH
    - CRIME
    - compressione HTTP
    - token CSRF
image: "cover.png"
toc: true
links:
  - title: "BREACH"
    description: "Il sito degli autori dell'attacco."
    website: https://www.breachattack.com/
  - title: "RFC 7457"
    description: "Riassunto degli attacchi noti a TLS."
    website: https://www.rfc-editor.org/rfc/rfc7457
---

## Il problema: due buone idee insieme

Comprimere una pagina prima di inviarla è una buona idea: arriva prima. Cifrarla è un'ottima idea. Farle tutte
e due, nell'ordine più naturale, può rivelare un segreto contenuto nella pagina.

Nel 2012 l'attacco CRIME sfruttò la compressione di TLS per rubare i cookie. Nel 2013 BREACH fece lo stesso con
la compressione di HTTP, che usiamo ancora oggi.

## La cifratura non nasconde la lunghezza

Chi osserva una connessione cifrata non legge il contenuto, ma vede quanti byte passano. Di solito non importa.

La compressione però lega la lunghezza al **contenuto**. Gli algoritmi come DEFLATE sostituiscono le ripetizioni
con un rimando: "copia i 12 caratteri che hai già visto 80 posizioni fa". Più un testo si ripete, più si
accorcia.

Ora immaginate una pagina che contiene un token segreto e che ripete il testo cercato dall'utente. Se il testo
cercato somiglia al token, la pagina si accorcia.

```mermaid
flowchart LR
    A["ico:attaccante Cerca<br/>token=a, token=b..."] --> P["ico:server Pagina con<br/>token=7f3c"]
    P --> Z["ico:ingranaggi Comprime"]
    Z --> C["ico:lucchetto Cifra"]
    C --> O["ico:lente Quanti byte?"]
    O -. "più corta: indovinato" .-> A
    style O fill:#fde2e4,stroke:#e63946
```

## Un carattere alla volta

L'attaccante cerca `token=0`, poi `token=1`, e così via. Quando indovina, il rimando copre un carattere in più
e la risposta pesa meno. Fissa quel carattere e passa al successivo.

Un token di 16 cifre esadecimali ha 16¹⁶ combinazioni. Indovinandolo a pezzi, i candidati sono 16
per 16: 256.

C'è un ostacolo pratico. La differenza è di pochi **bit**, mentre sul filo si contano **byte**. Il trucco è
ripetere ogni prova aggiungendo da zero a sette caratteri di disturbo, che spostano il punto in cui si passa al
byte successivo. Sommando le otto lunghezze, la differenza emerge.

## Lab

Salvate come `lunghezza.py`:

```python
import secrets
import zlib

ALFABETO = "0123456789abcdef"
SEGRETO = secrets.token_hex(8)


def risposta(cercato):
    """Una pagina che contiene il token e ripete il testo cercato."""
    return (f"<html><form><input name=csrf value=token={SEGRETO}></form>"
            f"<p>Nessun risultato per: {cercato}</p></html>").encode()


def lunghezza_sul_filo(cercato):
    """Comprimere e poi cifrare: chi ascolta vede solo quanti byte passano."""
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9, zlib.Z_FIXED)
    return len(c.compress(risposta(cercato)) + c.flush())


richieste = 0


def punteggio(ipotesi):
    """Somma su otto allineamenti: un bit risparmiato diventa un byte, prima o poi."""
    global richieste
    richieste += 8
    return sum(lunghezza_sul_filo("~" * i + ipotesi) for i in range(8))


noto = "token="
while len(noto) < len("token=") + 16:
    punti = {c: punteggio(noto + c) for c in ALFABETO}
    noto += min(punti, key=punti.get)
print("vero:     ", "token=" + SEGRETO)
print("trovato:  ", noto)
print("richieste:", richieste)
```

Eseguitelo con `python3 lunghezza.py`:

```text
vero:      token=4a9341c749680c93
trovato:   token=4a9341c749680c93
richieste: 2048
```

Sono 256 ipotesi per 8 allineamenti. La funzione `punteggio` riceve soltanto un numero: la lunghezza. Nel
programma la cifratura non c'è, perché un cifrario a flusso o AES-GCM aggiunge una quantità fissa di byte e il
confronto resta identico.

## La correzione

La compressione di TLS è stata tolta: TLS 1.3 non la prevede. Quella di HTTP è troppo utile per rinunciarci, e
quindi si interviene sulla pagina:

- **Mascherare il token.** A ogni risposta si genera una maschera casuale e si invia `maschera + (token XOR
  maschera)`. Il server sa ricomporlo, ma nella pagina il testo cambia sempre e non c'è nulla da avvicinare un
  carattere alla volta. Django fa così con i token CSRF.
- **Non comprimere le pagine** che contengono segreti e insieme ripetono testo scelto da altri.
- **Cookie con `SameSite`.** Se la richiesta parte da un altro sito, arriva senza sessione e la risposta non
  contiene il segreto.

Aggiungere una lunghezza casuale rallenta l'attacco, ma non lo ferma: ripetendo le misure, la media torna a
parlare.

## Che cosa è semplificato

- **La codifica è fissa.** L'opzione `Z_FIXED` assegna a ogni carattere un codice di lunghezza nota. I server
  normali la adattano al testo, e questo aggiunge rumore: servono più richieste e qualche correzione.
- **La pagina è minuscola e sempre uguale.** Data, pubblicità e contenuti variabili disturbano la misura.
- **L'attaccante fa partire le richieste da solo.** In BREACH le fa fare al browser della vittima, da una pagina
  ostile, mentre osserva la rete.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> se cifro prima e comprimo dopo, risolvo?</summary>
<p>Il problema sparisce, ma sparisce anche la compressione. Un testo cifrato bene è indistinguibile da byte
casuali, e nei byte casuali non ci sono ripetizioni da sfruttare. Il file risulterebbe grande quanto prima, o
qualche byte in più.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Nessuno dei due meccanismi ha un difetto. Il difetto è nella combinazione: uno trasforma il contenuto in
lunghezza, l'altro lascia la lunghezza in vista.

Nel [prossimo capitolo]({{< relref "post/rompere-cronometro" >}}) nemmeno la lunghezza cambia. A parlare è il
tempo.
