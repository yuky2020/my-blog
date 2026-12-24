---
title: "Perché un modello non sa contare le lettere"
description: "Per lui \"fragola\" non è fatta di sette lettere ma di due pezzi. Costruiamo il tagliatore di parole che sta all'ingresso di ogni modello."
slug: "llm-tokenizer"
date: 2026-12-24T08:07:00+01:00
lastmod: 2026-12-24T08:07:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Tokenizer"
    - "Python"
keywords:
    - "tokenizer"
    - "BPE"
    - "token"
    - "byte pair encoding"
image: "cover.png"
toc: true
links:
  - title: "Subword Units"
    description: "L'articolo che ha portato la BPE nei modelli linguistici."
    website: https://arxiv.org/abs/1508.07909
---

## Il problema: quante erre in "strawberry"

È una presa in giro classica. Un sistema che scrive poesie e corregge programmi inciampa su quante volte compare una lettera in
una parola. Come può essere così bravo e così sciocco?

La risposta sta prima del modello. **Le lettere non le vede.**

## Tagliare a pezzi

Un modello lavora con numeri, quindi il testo va spezzato e ogni pezzo diventa un codice. Come spezzare?

- **A lettere**: pochi codici, ma testi lunghissimi.
- **A parole**: testi corti, ma troppe parole. E quelle nuove?
- **A pezzi frequenti**: una via di mezzo. Le parole comuni restano intere, quelle rare si dividono.

La terza strada si chiama **BPE**, *byte pair encoding*. L'algoritmo sta in una frase: trova la coppia vicina più frequente,
incollala, ripeti.

```mermaid
flowchart LR
    A["g a t t o"] --> B["Coppia più frequente<br/>a + t"]
    B --> C["g at t o"]
    C --> D["Coppia più frequente<br/>at + t"]
    D --> E["g att o"]
    E -. "migliaia di volte" .-> F["ico:documento Vocabolario"]
```

## Lab

Un tagliatore allenato su poche parole italiane. Il segno `_` indica la fine della parola. Salvate come `taglia.py`:

```python
from collections import Counter

TESTO = ("gatto gatti gattino gattini gatta matto matti mattino mattini "
         "fragola fragole fragolina strada strade stradina ") * 5

def coppie(parole):
    c = Counter()
    for p, n in parole.items():
        for a, b in zip(p, p[1:]):
            c[a, b] += n
    return c

def unisci(p, coppia):
    r, i = [], 0
    while i < len(p):
        if p[i:i + 2] == coppia:
            r.append(p[i] + p[i + 1])
            i += 2
        else:
            r.append(p[i])
            i += 1
    return tuple(r)

parole = Counter(tuple(p + "_") for p in TESTO.split())
regole = []
for _ in range(22):
    coppia, _n = coppie(parole).most_common(1)[0]
    regole.append(coppia)
    parole = Counter({unisci(p, coppia): n for p, n in parole.items()})
print("prime fusioni:", " ".join(a + b for a, b in regole[:8]))

def spezza(parola):
    p = tuple(parola + "_")
    for r in regole:
        p = unisci(p, r)
    return p

for parola in ("gattini", "mattina", "fragola", "strawberry"):
    t = spezza(parola)
    print(f"{parola:11} {len(t):2} token  {' | '.join(t)}")

vocabolario = sorted(set(TESTO) - {" "}) + ["_"] + [a + b for a, b in regole]
print("\nQuello che il modello riceve per 'fragola':",
      [vocabolario.index(x) for x in spezza("fragola")])
```

Eseguitelo con `python3 taglia.py`:

```text
prime fusioni: at att atti ra a_ o_ attin fra
gattini      2 token  gattin | i_
mattina      2 token  mattin | a_
fragola      2 token  fragol | a_
strawberry   8 token  stra | w | b | e | r | r | y | _

Quello che il modello riceve per 'fragola': [24, 18]
```

Tre cose da notare:

- `fragola` sono **due pezzi**. Il modello riceve `[24, 18]`. In quei due numeri non c'è scritto quante "a" contengono: può solo
  averlo imparato a memoria.
- `mattina` non c'era nel testo, c'era `mattino`. Eppure si taglia bene, perché `mattin` era frequente.
- `strawberry` finisce in **otto pezzi**. Il nostro vocabolario è italiano, e per lui l'inglese è un codice strano. Quelli
  veri conoscono molti più pezzi e la tagliano in pochi blocchi, ma il problema resta: le singole "r" non si vedono.

## L'ultimo punto costa soldi

I vocabolari veri sono costruiti su testi in cui l'inglese abbonda. Quindi una frase italiana diventa spesso più token della sua
traduzione inglese. Più token vuol dire più tempo, più memoria e, sui servizi a pagamento, una spesa maggiore. A parità di
contenuto.

Anche i numeri soffrono. Se `1234` viene tagliato in `123` e `4`, le colonne delle unità e delle decine si perdono, e le somme
diventano difficili.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora perché alcuni modelli adesso contano bene le lettere?</summary>
<p>Perché hanno visto molti esempi, o perché scrivono la parola lettera per lettera prima di contare. In quel modo ogni lettera
diventa un pezzo a sé. Altri usano uno strumento: una riga di Python conta senza sbagliare.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando un modello fa un errore bizzarro, prima di dargli dello stupido conviene chiedersi che cosa ha visto davvero. Spesso il
problema è negli occhiali.

Ora il testo è una fila di numeri. Il passo dopo è indovinare il prossimo. Nel [prossimo capitolo]({{< relref "post/llm-indovinare" >}}) lo facciamo con un modello di dieci righe che
conta e basta.

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
