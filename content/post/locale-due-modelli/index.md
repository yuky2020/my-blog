---
title: "Due modelli vanno più veloci di uno"
description: "Quello piccolo tira a indovinare quattro parole, quello grande le controlla in un colpo solo. Stesso testo, fino a quattro volte prima."
slug: "locale-due-modelli"
date: 2026-12-24T08:31:00+01:00
lastmod: 2026-12-24T08:31:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Prestazioni"
    - "Python"
keywords:
    - "speculative decoding"
    - "decodifica speculativa"
    - "draft model"
    - "inferenza"
image: "cover.png"
toc: true
links:
  - title: "Speculative Decoding"
    description: "L'articolo che ha descritto il metodo."
    website: https://arxiv.org/abs/2211.17192
---

## Il problema: metà delle parole sono facili

"Il gatto dorme sul..." Per completare con "divano" non serve un genio. Eppure il modello grande spende per quella parola lo
stesso tempo che spende per un passaggio difficile: porta tutti i suoi pesi dalla memoria e ne ricava un token.

E se le parole facili le scrivesse un altro?

## La bozza e la firma

La scoperta è che **controllare costa meno che scrivere**. Se date al modello grande quattro parole già scritte, può
verificarle tutte in un passaggio solo: i pesi viaggiano una volta e servono per quattro.

```mermaid
flowchart LR
    P["ico:telefono Modello piccolo<br/>scrive 4 parole"] --> G["ico:server Modello grande<br/>le controlla insieme"]
    G -- "giuste" --> T["ico:ok Entrano nel testo"]
    G -- "prima sbagliata" --> C["Corregge<br/>e butta il resto"]
    C --> P
    T --> P
```

È uno studio con un praticante. Il praticante prepara la bozza, il titolare legge e firma. Al primo errore corregge, e la
bozza ricomincia da lì.

Il punto fondamentale: **il testo finale è quello che avrebbe scritto il titolare da solo**. Un praticante scarso fa perdere
tempo, non peggiora la qualità.

## Lab

Tempi inventati ma realistici nelle proporzioni: 30 millisecondi per il grande, 3 per il piccolo. Salvate come `bozza.py`:

```python
import random

FRASE = "il gatto dorme sul divano e il cane dorme sul tappeto vicino al fuoco".split()
GRANDE, PICCOLO, VERIFICA = 30.0, 3.0, 32.0        # millisecondi per giro

def piccolo(i, rng, bravura):
    """Il modello piccolo indovina la parola giusta con una certa bravura."""
    return FRASE[i % len(FRASE)] if rng.random() < bravura else "???"

def genera(n, k, bravura, rng):
    testo, ms = [], 0.0
    while len(testo) < n:
        bozza = [piccolo(len(testo) + j, rng, bravura) for j in range(k)]
        ms += k * PICCOLO + VERIFICA               # un solo giro del grande
        for p in bozza:
            giusta = FRASE[len(testo) % len(FRASE)]
            testo.append(giusta)                   # vale sempre la parola del grande
            if p != giusta:
                break                              # il resto della bozza si butta
        else:
            testo.append(FRASE[len(testo) % len(FRASE)])   # una in omaggio
    return testo[:n], ms

N = 3000
base = [FRASE[i % len(FRASE)] for i in range(N)]
print("bravura del piccolo   bozza da 2   da 4   da 8")
for b in (0.3, 0.6, 0.8, 0.95):
    riga = []
    for k in (2, 4, 8):
        testo, ms = genera(N, k, b, random.Random(3))
        assert testo == base                       # il testo non cambia mai
        riga.append(N * GRANDE / ms)
    print(f"{b:19.0%}   {riga[0]:9.1f}x  {riga[1]:4.1f}x  {riga[2]:4.1f}x")
```

Eseguitelo con `python3 bozza.py`:

```text
bravura del piccolo   bozza da 2   da 4   da 8
                30%         1.1x   1.0x   0.8x
                60%         1.6x   1.6x   1.3x
                80%         1.9x   2.3x   2.3x
                95%         2.3x   3.1x   4.0x
```

La riga `assert` controlla ogni volta che il testo non cambi. Cambia solo il tempo:

- con un piccolo bravo al 95% e bozze da otto parole si va **quattro volte** più veloci;
- con uno che azzecca tre parole su dieci, le bozze lunghe **rallentano**: 0,8. Si butta quasi tutto.

La lunghezza giusta della bozza dipende quindi da quanto i due modelli si somigliano.

## Quando conviene

- **Su testi prevedibili.** Codice, tabelle, traduzioni, documenti da ricopiare con poche modifiche. Molto meno su testi
  creativi.
- **Con modelli della stessa famiglia.** Devono usare gli stessi pezzi di parola, altrimenti il confronto non è diretto.
- **Se c'è memoria per tutti e due.** Se il piccolo sfratta un pezzo del grande dalla scheda, il guadagno sparisce.

Esiste anche una versione senza praticante: si cercano nel testo già scritto parole uguali alle ultime, e si propone quello
che veniva dopo. Per riscrivere un file con due modifiche è sorprendente quanto funzioni.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E se il modello sceglie le parole un po' a caso, come si fa a dire "giusta"?</summary>
<p>C'è una regola di accettazione che confronta le probabilità dei due modelli, e a volte accetta, a volte rifiuta. È
costruita in modo che il risultato abbia la stessa distribuzione del modello grande da solo. Il lab usa il caso più semplice,
in cui si prende sempre la parola più probabile.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando verificare costa meno che produrre, conviene tirare a indovinare. Vale per i modelli, e vale per parecchi uffici.

C'è un altro modo di non scomodare tutto il modello per ogni parola: progettarlo perché se ne svegli solo un pezzo. È il
tema del [prossimo capitolo]({{< relref "post/locale-esperti" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
