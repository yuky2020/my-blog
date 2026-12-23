---
title: "L'antivirus che diceva \"pulito\""
description: "Il file di prova più riconoscibile del mondo passava indisturbato. Il motore funzionava: guardava la busta invece della lettera."
slug: "opensase-antivirus-busta"
date: 2026-12-23T20:04:00+01:00
lastmod: 2026-12-23T20:04:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Malware
    - ClamAV
    - Python
keywords:
    - "scansione antivirus"
    - "multipart form-data"
    - "ClamAV"
    - "EICAR"
image: "cover.png"
toc: true
links:
  - title: "ADR-0020 di OpenSASE"
    description: "La scansione antivirus sull'Edge."
    website: https://yuky2020.github.io/opensase/adr/0020-malware-scanning/
---

## Il problema: il test più facile del mondo, fallito

Per provare un antivirus esiste un file apposta: si chiama EICAR, è innocuo, e tutti i motori lo riconoscono.
Se non lo trovano, qualcosa non va.

Nella prova di sicurezza di OpenSASE quel file veniva caricato su un sito attraverso l'Edge, con la scansione
accesa. Il motore era ClamAV, in funzione e aggiornato. Risposta: **pulito**.

Lo stesso file, spedito da solo e non dentro un modulo, veniva riconosciuto.

## Che cosa viaggia davvero

Quando un modulo web carica un file, non spedisce il file. Spedisce una **busta** che può contenerne tanti,
insieme ai campi del modulo:

```text
------modulo42
Content-Disposition: form-data; name="nota"

fattura di dicembre
------modulo42
Content-Disposition: form-data; name="f"; filename="fattura.pdf"

...qui comincia il file vero...
------modulo42--
```

Molte firme antivirus dicono: "il file **inizia** con questi byte". Ha senso, perché rende la ricerca veloce
e precisa. Ma l'Edge passava al motore la busta intera, e la busta inizia con dei trattini. La firma era
giusta, il file era lì, e il confronto partiva dal punto sbagliato.

```mermaid
flowchart LR
    U["ico:portatile Modulo web"] --> B["ico:posta Busta multipart"]
    B -- "busta intera" --> S1["ico:lente Motore"]
    B -- "ogni file da solo" --> S2["ico:lente Motore"]
    S1 --> P["ico:ok pulito"]
    S2 --> T["ico:allarme trovato"]
    style T fill:#fde2e4,stroke:#e63946
```

La correzione è aprire la busta e scansionare **ogni parte da sola**. Anche la busta intera continua a essere
controllata, perché un file può essere disegnato apposta per sembrare una busta rotta.

## Che cosa scansionare, e che cosa no

Per scansionare un download bisogna averlo tutto. Finché non è arrivato l'ultimo byte, l'utente aspetta. Con
una pagina web sarebbe insopportabile, con un video impossibile.

Quindi si sceglie. Archivi, programmi e documenti si trattengono e si controllano. Pagine, immagini, audio e
video passano senza fermarsi. E c'è un limite: fino a 20 MiB si scansiona, oltre no.

Rimane la domanda che torna in tutta la serie: che cosa fare di ciò che *non* si è potuto controllare? File
troppo grande, motore spento, download arrivato a pezzi. L'amministratore sceglie con `blockUnscanned`. Se è
spento, il file passa. Se è acceso, un guasto del motore ferma tutti i trasferimenti. Nessuna delle due è
gratis, ed è giusto che la scelta sia scritta.

## Il motore sta fuori

Un antivirus è un programma che apre file ostili tutto il giorno, in centinaia di formati. È il posto più
probabile in cui trovare un bug grave.

Per questo non gira dentro l'Edge. È un processo separato, in un contenitore separato, e riceve i byte da una
connessione di rete. Se un file riesce a prenderne il controllo, si ritrova in una stanza quasi vuota, senza
il traffico degli altri.

E la prudenza vale anche al ritorno. Il motore risponde con il nome della minaccia, e quel nome finisce nel
registro e nella pagina di blocco. Se il motore fosse compromesso, potrebbe rispondere con del codice HTML.
L'Edge tiene solo lettere, cifre e pochi segni, fino a 128 caratteri.

## Che cosa non copre

- **Le minacce nuove.** Le firme riconoscono ciò che è già stato visto. Un programma scritto ieri per colpire
  un'azienda sola passa.
- **Gli archivi con password.** Il motore non li può aprire, e in partenza li considera puliti. Si può
  chiedere a ClamAV di segnalarli.
- **Il traffico cifrato non ispezionato.** Senza aprire TLS non c'è nessun file da guardare.

## Lab

Un motore finto, con una firma inventata, e un modulo vero. Salvate come `busta.py`:

```python
import re
from email.parser import BytesParser

# Una firma inventata: riconosce il file solo se inizia così
FIRMA = b"FINTO-MALWARE-1"


def scansiona(dati):
    return "TROVATO" if dati.startswith(FIRMA) else "pulito"


def parti(tipo, corpo):
    """Divide un invio multipart nei file che contiene."""
    testa = b"Content-Type: " + tipo.encode() + b"\r\n\r\n"
    messaggio = BytesParser().parsebytes(testa + corpo)
    return [p.get_payload(decode=True) for p in messaggio.walk()
            if not p.is_multipart()]


file = FIRMA + b" ...il resto del programma..."
confine = "----modulo42"
corpo = (f"--{confine}\r\n"
         'Content-Disposition: form-data; name="nota"\r\n\r\n'
         "fattura di dicembre\r\n"
         f"--{confine}\r\n"
         'Content-Disposition: form-data; name="f"; filename="fattura.pdf"\r\n'
         "Content-Type: application/pdf\r\n\r\n").encode()
corpo += file + f"\r\n--{confine}--\r\n".encode()
tipo = f'multipart/form-data; boundary="{confine}"'

print("file inviato da solo:   ", scansiona(file))
print("corpo del modulo intero:", scansiona(corpo))
print("   inizia con:", corpo[:24])
for i, parte in enumerate(parti(tipo, corpo), 1):
    print(f"parte {i} da sola:        ", scansiona(parte))


# La risposta dello scanner finisce in una pagina: è un input anche quella
def nome_pulito(risposta):
    return re.sub(r"[^A-Za-z0-9._:-]", "", risposta)[:128]


print("nome ripulito:", nome_pulito("Finto.Virus<script>alert(1)</script>"))
```

Eseguitelo con `python3 busta.py`:

```text
file inviato da solo:    TROVATO
corpo del modulo intero: pulito
   inizia con: b'------modulo42\r\nContent-'
parte 1 da sola:         pulito
parte 2 da sola:         TROVATO
nome ripulito: Finto.Virusscriptalert1script
```

"Pulito" è la risposta esatta alla domanda sbagliata. Il motore non ha sbagliato: nessuno gli ha mostrato il
file.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché usare una firma inventata e non il file EICAR?</summary>
<p>Perché molti antivirus bloccherebbero questa pagina, o lo script appena salvato. EICAR è fatto apposta per far
scattare gli allarmi, e lo farebbe anche sul computer di chi legge. Per capire il bug basta una stringa
qualunque, purché cercata all'inizio.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un componente può funzionare benissimo e il sistema essere cieco lo stesso, perché l'errore sta nel punto in
cui i due si passano i dati. Si scopre solo provando dall'inizio alla fine, con un file che *deve* essere
bloccato.

Ma non tutto ciò che è pericoloso è un file. Un attacco può stare in pochi byte di una connessione qualunque.
Nel [prossimo capitolo]({{< relref "post/opensase-ips-coda" >}}) proviamo a riconoscerlo al volo, e scopriamo che il piano su carta non si può costruire.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
