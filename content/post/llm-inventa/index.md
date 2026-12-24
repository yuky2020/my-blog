---
title: "Perché un modello inventa invece di dire \"non lo so\""
description: "Come uno studente davanti a un test a crocette: se il foglio bianco vale zero, conviene tirare a caso. Il problema è anche nel modo in cui diamo i voti."
slug: "llm-inventa"
date: 2026-12-24T08:52:00+01:00
lastmod: 2026-12-24T08:52:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Affidabilità"
    - "Python"
keywords:
    - "allucinazioni"
    - "calibrazione"
    - "astensione"
    - "benchmark LLM"
image: "cover.png"
toc: true
links:
  - title: "Why Language Models Hallucinate"
    description: "Lo studio da cui nasce il ragionamento sui voti."
    website: https://arxiv.org/abs/2509.04664
---

## Il problema: la stessa faccia

Chiedete a un modello la data di nascita di un poeta minore. Risponde "12 marzo 1874", senza esitare. È inventata. Con la stessa identica sicurezza vi avrebbe dato
quella giusta di Dante.

Si dice "allucinazione", ma il nome confonde. Non vede cose che non ci sono. Fa il suo mestiere: scrivere il seguito più plausibile. E una data plausibile somiglia
molto a una data vera.

## Il test a crocette

Perché però non impara a dire "non lo so"? Uno studio del 2025 punta il dito anche su di noi. Molte prove con cui si confrontano i modelli danno un punto alla risposta
giusta e **zero sia all'errore sia al silenzio**.

```mermaid
flowchart LR
    D["Domanda di cui<br/>non sa la risposta"] --> I["Inventa"]
    D --> N["Dice: non lo so"]
    I -- "a volte ci prende" --> P1["ico:ok Un punto ogni tanto"]
    N -- "sempre" --> P0["ico:stop Zero punti"]
```

Ogni studente sa che cosa fare con un esame così: rispondere a tutto. Se si premia chi tira a indovinare, si selezionano bravissimi tiratori.

## Lab

Un modello finto che conosce il 60% delle risposte e ha un'impressione, imprecisa, di quanto è sicuro. Gli chiediamo di tacere sotto una certa soglia, e gli diamo due
voti. Salvate come `nonloso.py`:

```python
import random

rng = random.Random(6)

class Modello:
    """Sa alcune risposte, delle altre ha solo un'idea vaga.
    Ha anche un'impressione, imperfetta, di quanto e' sicuro."""
    def risponde(self):
        sa = rng.random() < 0.6
        giusta = sa or rng.random() < 0.25          # 1 su 4 tirando a caso
        sicurezza = min(1, max(0, rng.gauss(0.85 if sa else 0.45, 0.15)))
        return giusta, sicurezza

m = Modello()
ESAME = [m.risponde() for _ in range(20000)]

def voto(soglia, penalita):
    giuste = sum(g for g, s in ESAME if s >= soglia)
    sbagliate = sum(not g for g, s in ESAME if s >= soglia)
    n = len(ESAME)
    return giuste / n, sbagliate / n, 1 - (giuste + sbagliate) / n, \
        (giuste - penalita * sbagliate) / n

print("risponde se      giuste   inventate   'non lo so'   voto A   voto B")
for s in (0.0, 0.5, 0.65, 0.8):
    g, e, z, a = voto(s, 0)
    b = voto(s, 1)[3]
    print(f"sicuro > {s:4.0%}   {g:7.0%}   {e:9.0%}   {z:11.0%}   {a:6.2f}   {b:6.2f}")
print("\nvoto A: conta solo le risposte giuste")
print("voto B: una risposta inventata toglie un punto")
```

Eseguitelo con `python3 nonloso.py`:

```text
risponde se      giuste   inventate   'non lo so'   voto A   voto B
sicuro >   0%       70%         30%            0%     0.70     0.40
sicuro >  50%       63%         11%           26%     0.63     0.52
sicuro >  65%       56%          3%           41%     0.56     0.53
sicuro >  80%       38%          0%           62%     0.38     0.38

voto A: conta solo le risposte giuste
voto B: una risposta inventata toglie un punto
```

Guardate il **voto A**, quello comune. Il migliore è il modello che risponde sempre, con tre risposte inventate su dieci. Ogni volta che diventa più prudente, il voto
scende.

Con il **voto B**, dove un errore toglie un punto, la classifica si ribalta: vince chi risponde solo quando è abbastanza sicuro, con il 3% di invenzioni. Il modello non
è cambiato. È cambiato il metro.

E l'ultima riga avverte che si può esagerare: uno che tace sei volte su dieci non inventa quasi mai, ma non serve a molto.

## Che cosa potete fare voi

- **Dare il permesso.** "Se non lo sai, scrivi che non lo sai" nel prompt aiuta davvero, anche se non sempre.
- **Dargli la fonte.** Con il documento davanti, il modello copia invece di ricordare.
- **Chiedere due volte.** Se in conversazioni separate cambia risposta, probabilmente stava inventando. La verità tende a ripetersi.
- **Controllare ciò che si verifica in fretta**: citazioni, numeri di legge, nomi di librerie. Sono i posti dove un'invenzione è più credibile.

E alzate la guardia sui dettagli precisi riguardo ad argomenti rari. È lì che il modello ha letto poco e deve scrivere molto.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Un giorno smetteranno?</summary>
<p>Probabilmente caleranno ancora, come sono già calate. Ma un sistema che risponde a domande nuove deve generalizzare, e chi generalizza a volte sbaglia. L'obiettivo
ragionevole è che sappia dire quanto è sicuro.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Si ottiene quello che si misura. Se vogliamo macchine che ammettono un dubbio, dobbiamo smettere di dare zero a chi lo ammette. Vale anche per le scuole e per le riunioni.

La serie finisce qui: pezzi di parole, conteggi, errori che scendono, mappe, sguardi, lancette e voti. Nessun passaggio, da solo, è misterioso. Che tutti insieme funzionino
così bene, un po' sì.

Un modello che si lascia convincere facilmente, però, è anche un problema di sicurezza. Ne parla la serie [Agenti sotto attacco]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
