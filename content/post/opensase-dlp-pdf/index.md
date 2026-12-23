---
title: "Cercare un IBAN dentro un PDF"
description: "Il testo di un PDF non è testo: è compresso, spezzato e a volte scritto in un alfabeto tutto suo. Come il DLP di OpenSASE lo ricompone, e come evita di farsi esplodere in mano un file."
slug: "opensase-dlp-pdf"
date: 2026-12-23T13:15:00+01:00
lastmod: 2026-12-23T13:15:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - DLP
    - Data Protection
    - Python
keywords:
    - DLP PDF
    - data loss prevention
    - IBAN mod 97
    - zip bomb
    - exact data match
image: "cover.png"
toc: true
links:
  - title: "ADR-0021 di OpenSASE"
    description: "Leggere dentro documenti e archivi."
    website: https://yuky2020.github.io/opensase/adr/0021-dlp-documents-downloads/
  - title: "ADR-0026 di OpenSASE"
    description: "La struttura dei PDF: font e immagini."
    website: https://yuky2020.github.io/opensase/adr/0026-pdf-structure-cid-images/
  - title: "ADR-0029 di OpenSASE"
    description: "Riconoscere dati precisi senza conservarli."
    website: https://yuky2020.github.io/opensase/adr/0029-dlp-exact-data-match/
---

## Il problema: grep non trova niente

Un'azienda vuole impedire che elenchi di IBAN finiscano su un sito di condivisione. Il compito si chiama
**DLP**, *data loss prevention*. Quando l'ispezione è attiva, l'Edge vede il file che sta uscendo. Basta
cercare gli IBAN.

Il primo tentativo cercava nei byte inviati, e funzionava con un modulo web o un file di testo. Poi qualcuno
allega un PDF, si vede benissimo l'IBAN sullo schermo, e la ricerca non trova nulla.

Un PDF non contiene il testo che mostra. Contiene le **istruzioni per disegnarlo**.

## Primo strato: è compresso

Il contenuto di una pagina è quasi sempre compresso con lo stesso algoritmo dei file ZIP. Lo stesso vale per
i documenti Office, che *sono* archivi ZIP pieni di XML.

Quindi si apre. Ma che tipo di file è? Il nome e il tipo dichiarato li sceglie chi invia, e cambiare
`.docx` in `.txt` è il trucco più vecchio del mondo. OpenSASE guarda i primi byte del contenuto, che non
mentono altrettanto facilmente.

## Secondo strato: è spezzato

Decompressa la pagina, si legge qualcosa di simile:

```text
BT /F1 12 Tf [(IT60X0542)-20(81110100)15(0000123456)] TJ ET
```

L'IBAN c'è, ma è in tre pezzi. I numeri nel mezzo spostano leggermente le lettere, per regolare lo spazio.
Sullo schermo è una riga continua, nel file no. Bisogna ricomporre le stringhe dello stesso blocco.

Con i fogli di calcolo vale il contrario: se si tolgono i tag XML senza mettere nulla al loro posto, due
celle vicine si incollano e nasce un numero di carta che non esiste. Lì serve uno spazio.

## Terzo strato: è un altro alfabeto

Molti programmi incorporano solo i caratteri usati e li rinumerano. Nel file non c'è scritto "IT60", ma
qualcosa come `<0012001F000A0004>`: il disegno numero 18, poi il 31, e così via.

La traduzione, per fortuna, spesso è allegata. Serve a far funzionare il copia e incolla, e si chiama
`ToUnicode`. OpenSASE segue le istruzioni della pagina, tiene traccia del font in uso e traduce con la sua
tabella.

Se la tabella manca, il testo non è ricostruibile. E una scansione è un'immagine: per quella serve l'OCR.

## Il file che si difende

Finora il file era innocente. Ma un componente che apre qualunque cosa gli arrivi è un bersaglio. Bastano
48 kilobyte compressi per ottenere 50 milioni di zeri, e un archivio può contenerne un altro, che ne
contiene un altro.

Perciò tutto ha un limite: 32 MiB estratti in totale, tre livelli di annidamento, mille elementi per
archivio. La dimensione *dichiarata* dall'archivio non viene creduta, perché la scrive l'attaccante. Si
smette di leggere quando il conto è esaurito.

Poi viene la decisione vera: **che cosa fare di un file che non si è riusciti a leggere tutto?** Un archivio
con password, un formato sconosciuto, un limite raggiunto. Lasciarlo passare vuol dire che basta uno ZIP con
password per aggirare il controllo. Bloccarlo ferma anche file legittimi.

Non c'è una risposta giusta per tutti. L'estrazione segna il contenuto come *incompleto*, e
l'amministratore sceglie con `blockUnscanned`. L'importante è che il caso abbia un nome, invece di sparire
tra i "non ho trovato niente".

## Meno falsi allarmi

Una sequenza che *assomiglia* a un IBAN non basta. Codici prodotto e numeri d'ordine gli somigliano spesso.

Gli IBAN hanno però un codice di controllo. Si spostano i primi quattro caratteri in fondo, si trasformano
le lettere in numeri, e il resto della divisione per 97 deve essere 1. Una sola cifra sbagliata fa fallire
il conto, e una sequenza a caso passa circa una volta su cento. Per le carte di credito esiste un controllo
simile.

## Cercare i propri dati senza custodirli

C'è una richiesta più difficile: "blocca *i nostri* clienti, non un IBAN qualunque". Per riconoscerli
bisogna conoscerli, e copiare l'elenco clienti su ogni Edge sarebbe un ottimo modo per perderlo.

OpenSASE conserva solo impronte. Ogni valore passa in un HMAC con una chiave casuale, e il contenuto
originale viene scartato. L'Edge calcola le stesse impronte sul testo in uscita e confronta. Per i documenti
le impronte sono di gruppi di otto parole consecutive: riconoscono un paragrafo incollato altrove, anche con
un'altra impaginazione.

Non è magia. Chi ottiene impronte *e* chiave può provare valori a caso, e un numero breve si indovina in
fretta.

## Che cosa non copre

- **Chi vuole davvero far uscire un dato.** Una foto allo schermo, un testo riscritto con altre parole, un
  file cifrato con un nome innocuo. Il DLP ferma gli errori e la leggerezza, che sono la maggioranza. Non
  ferma una spia.
- **I PDF senza tabella dei caratteri**, e le scansioni se l'OCR non è configurato.
- **Un difetto noto.** I nomi dei font sono cercati in tutto il documento e non pagina per pagina: se due
  pagine usano lo stesso nome per font diversi, il testo di una può risultare illeggibile.
- **Il traffico non ispezionato.** Senza decifrare TLS, l'Edge non vede il file.

## Lab

Il laboratorio costruisce un frammento di PDF con un IBAN d'esempio e prova i tre modi di cercarlo. Salvate
come `iban.py`:

```python
import re
import zlib


def iban_valido(s):
    """Mod 97: sposta i primi 4 caratteri in fondo, A=10 ... Z=35."""
    giro = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in giro)) % 97 == 1


def cerca(testo):
    trovati = re.findall(r"\bIT\d{2}[A-Z]\d{10}[0-9A-Z]{12}\b", testo.replace(" ", ""))
    return [t for t in trovati if iban_valido(t)]


# Il testo di una pagina: l'IBAN è spezzato per regolare lo spazio tra le lettere
pagina = b"BT /F1 12 Tf [(IT60X0542)-20(81110100)15(0000123456)] TJ ET"
pdf = b"%PDF-1.7\n1 0 obj << /Filter /FlateDecode >>\nstream\n" + zlib.compress(pagina) + b"\nendstream endobj"

# 1. Cercare nei byte del file
print("nei byte:        ", cerca(pdf.decode("latin-1")))

# 2. Decomprimere e cercare
flusso = re.search(rb"stream\n(.*)\nendstream", pdf, re.S)[1]
testo = zlib.decompress(flusso).decode("latin-1")
print("decompresso:     ", cerca(testo))

# 3. Ricomporre le stringhe dello stesso blocco TJ
ricomposto = " ".join("".join(re.findall(r"\((.*?)\)", blocco))
                      for blocco in re.findall(r"\[(.*?)\]\s*TJ", testo))
print("ricomposto:      ", cerca(ricomposto))

# 4. Il codice di controllo evita i falsi allarmi
print("una cifra diversa:", cerca(ricomposto.replace("3456", "3457")))

# 5. Un file piccolo può diventare enorme
bomba = zlib.compress(b"0" * 50_000_000)
d = zlib.decompressobj()
letti = len(d.decompress(bomba, 4 * 1024 * 1024))
print(f"bomba: {len(bomba)} byte, letti {letti} e poi stop")
```

Eseguitelo con `python3 iban.py`:

```text
nei byte:         []
decompresso:      []
ricomposto:       ['IT60X0542811101000000123456']
una cifra diversa: []
bomba: 48615 byte, letti 4194304 e poi stop
```

I primi due tentativi non trovano niente, eppure l'IBAN è lì. Non danno nemmeno un errore: un DLP che non
sa leggere un formato, visto da fuori, è identico a un DLP che non ha trovato nulla.

L'ultima riga mostra la difesa dalle bombe. Il secondo argomento di `decompress` è il numero massimo di byte
da produrre. Senza, il programma si fiderebbe del file.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non usare una libreria PDF già pronta?</summary>
<p>Le librerie complete fanno molto di più: disegnano, eseguono moduli, gestiscono decine di formati di
immagine. Ognuna di queste funzioni è codice che riceve byte da sconosciuti, dentro il componente che vede
il traffico di tutti. Qui serve solo il testo. Un lettore piccolo sbaglia qualche PDF strano, ma si può
leggere per intero e sottoporre a fuzzing. È un compromesso, e il prezzo è nell'elenco qui sopra.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il riconoscimento dell'IBAN è una riga di codice. Il lavoro è arrivarci: riconoscere il formato, aprirlo
senza farsi male, ricomporre il testo e ammettere quando non ci si è riusciti.

Alcune pagine, però, è meglio non farle arrivare affatto sul dispositivo. Nel [prossimo capitolo]({{< relref "post/opensase-browser-isolato" >}}) il browser
gira altrove, e all'utente arriva solo un video. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
