---
title: "Che cosa c'è dentro un file GGUF"
description: "Il file che scaricate per far girare un modello in casa non è magia: un'intestazione, qualche etichetta, tanti numeri. Ne scriviamo uno da 236 byte."
slug: "locale-dentro-gguf"
date: 2026-12-24T08:26:00+01:00
lastmod: 2026-12-24T08:26:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Formati"
    - "Python"
keywords:
    - "GGUF"
    - "llama.cpp"
    - "formato modelli"
    - "safetensors"
image: "cover.png"
toc: true
links:
  - title: "Specifica GGUF"
    description: "Il documento ufficiale del formato."
    website: https://github.com/ggml-org/ggml/blob/master/docs/gguf.md
---

## Il problema: un file da cinque giga e nessuna idea

Scaricate un `.gguf`, lo date in pasto a un programma, e quello parla. Che cosa contiene? Del codice? È pericoloso?

La domanda è seria. Per anni molti modelli sono circolati nel formato `pickle` di Python, che aprendosi può **eseguire
istruzioni**. Un modello scaricato poteva essere un programma qualunque.

GGUF è nato in un altro modo: solo dati. Niente da eseguire.

## La struttura

```mermaid
flowchart TB
    A["ico:certificato GGUF, versione 3<br/>quanti metadati, quanti tensori"] --> B["ico:documento Metadati<br/>architettura, nome, contesto"]
    B --> C["ico:regole Indice<br/>nome, forma e posizione"]
    C --> D["Riempimento<br/>fino a un multiplo di 32"]
    D --> E["ico:disco I numeri"]
```

Le prime quattro lettere sono proprio `GGUF`. Poi i metadati, che bastano a far partire il modello senza altri file. Poi
l'indice dei **tensori**, cioè delle tabelle di numeri. Infine le tabelle.

Quel riempimento non è pignoleria. Partendo da un indirizzo multiplo di 32, il file si può mappare direttamente in memoria,
senza copiarlo. È il motivo per cui un modello già usato una volta riparte quasi subito: è ancora nella memoria del
sistema.

## Lab

Scriviamo un GGUF con tre metadati e tre numeri, poi lo rileggiamo. Alla fine ne rompiamo uno apposta. Salvate come
`gguf_mini.py`:

```python
import struct
from pathlib import Path
from tempfile import mkdtemp

U32, STRINGA = 4, 8            # codici dei tipi nel formato
F32 = 0                        # codice del tipo di tensore

def s(t):
    b = t.encode()
    return struct.pack("<Q", len(b)) + b

def scrivi(file, meta, nome, valori):
    b = b"GGUF" + struct.pack("<IQQ", 3, 1, len(meta))
    for k, v in meta.items():
        b += s(k)
        b += struct.pack("<II", U32, v) if isinstance(v, int) else \
            struct.pack("<I", STRINGA) + s(v)
    b += s(nome) + struct.pack("<IQIQ", 1, len(valori), F32, 0)
    b += b"\0" * (-len(b) % 32)          # i dati partono allineati
    file.write_bytes(b + struct.pack(f"<{len(valori)}f", *valori))

class Lettore:
    def __init__(self, b):
        self.b, self.p = b, 0

    def leggi(self, f):
        v = struct.unpack_from("<" + f, self.b, self.p)
        self.p += struct.calcsize("<" + f)
        return v if len(v) > 1 else v[0]

    def testo(self):
        n = self.leggi("Q")
        if n > len(self.b) - self.p:
            raise ValueError(f"stringa da {n} byte in un file da {len(self.b)}")
        self.p += n
        return self.b[self.p - n:self.p].decode()

def apri(b):
    r = Lettore(b)
    if r.leggi("4s") != b"GGUF":
        raise ValueError("non e' un GGUF")
    versione, tensori, voci = r.leggi("IQQ")
    print(f"GGUF v{versione}: {voci} metadati, {tensori} tensore")
    for _ in range(voci):
        k, tipo = r.testo(), r.leggi("I")
        print(f"  {k} = {r.leggi('I') if tipo == U32 else r.testo()!r}")
    nome, (_, n, _, off) = r.testo(), r.leggi("IQIQ")
    inizio = r.p + (-r.p % 32) + off
    print(f"  {nome}: {n} numeri dal byte {inizio} ->",
          struct.unpack_from(f"<{n}f", b, inizio))

f = Path(mkdtemp()) / "mini.gguf"
scrivi(f, {"general.architecture": "llama", "general.name": "Minuscolo",
           "llama.context_length": 8192}, "token_embd.weight", [0.5, -1.0, 0.25])
apri(f.read_bytes())

rotto = bytearray(f.read_bytes())
rotto[24:32] = struct.pack("<Q", 2**60)       # la prima lunghezza mente
try:
    apri(bytes(rotto))
except ValueError as e:
    print("file manomesso:", e)
```

Eseguitelo con `python3 gguf_mini.py`:

```text
GGUF v3: 3 metadati, 1 tensore
  general.architecture = 'llama'
  general.name = 'Minuscolo'
  llama.context_length = 8192
  token_embd.weight: 3 numeri dal byte 224 -> (0.5, -1.0, 0.25)
GGUF v3: 3 metadati, 1 tensore
file manomesso: stringa da 1152921504606846976 byte in un file da 236
```

Il lettore capisce solo i due tipi che servono qui. Quello vero ne gestisce una dozzina.

## Solo dati non vuol dire innocuo

Guardate l'ultima riga. Il file manomesso dichiara una stringa lunga **un miliardo di miliardi di byte**. Il nostro lettore
confronta quel numero con la dimensione del file e si ferma.

Un lettore distratto, scritto in C, si fida e prova a riservare la memoria o a leggere oltre il bordo. Bug di questo tipo
sono stati trovati anche nei lettori di modelli. Quindi:

- tenete aggiornato il programma che apre i file;
- scaricate da chi conoscete, e confrontate l'impronta quando c'è;
- ricordate che il file può contenere un **modello di conversazione**, cioè il testo con cui si impacchettano i messaggi.
  Anche quello è scritto da chi ha preparato il file.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E safetensors?</summary>
<p>È un altro formato di soli dati, molto usato per i modelli non ancora compressi. L'intestazione è un JSON. La parentela è
stretta: anche lì, prima si leggono nomi e posizioni, poi i numeri.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un formato è fatto bene quando si può leggere con un programma corto e diffidente. Il nostro sta in una pagina, e la parte
migliore è la riga che dice di no.

Il file è aperto, il modello parla, ma vorreste che parlasse più in fretta. Nel [prossimo capitolo]({{< relref "post/locale-due-modelli" >}}) gli affianchiamo un assistente frettoloso.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
