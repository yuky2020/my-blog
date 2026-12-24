---
title: "La modifica giusta nella funzione sbagliata"
description: "\"Cambia la riga 5\" funziona finché nessuno aggiunge una riga sopra. Perché gli agenti che programmano citano il testo da cambiare, e pretendono che sia unico."
slug: "agente-modificare-file"
date: 2026-12-24T08:45:00+01:00
lastmod: 2026-12-24T08:45:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "Programmazione"
    - "Python"
keywords:
    - "agenti di programmazione"
    - "modifica file"
    - "search and replace"
    - "patch"
image: "cover.png"
toc: true
links:
  - title: "diff"
    description: "Come si descrive una modifica con il suo contesto."
    website: https://en.wikipedia.org/wiki/Diff
---

## Il problema: la riga 5 si è spostata

L'agente legge un file e decide di cambiare la riga 5. Intanto un altro strumento, o voi, aggiunge un `import` in
cima. La riga 5 adesso è un'altra. La modifica va a segno, nel posto sbagliato, e il programma **compila lo stesso**.

È l'errore peggiore: quello che non si lamenta.

## Tre modi di dire "qui"

- **Riscrivere tutto il file.** Semplice, ma su mille righe costa tempo, e il modello può perdere un pezzo per strada.
- **Indicare il numero di riga.** Breve, ma fragile. In più i modelli contano male.
- **Citare il testo da sostituire.** Un po' più lungo, ma si controlla da solo.

```mermaid
flowchart LR
    M["ico:ingranaggi Vecchio testo<br/>e nuovo testo"] --> Q{"Quante volte<br/>compare?"}
    Q -- "una" --> S["ico:ok Sostituisci"]
    Q -- "zero" --> R["ico:stop Rileggi il file"]
    Q -- "due o più" --> A["ico:stop Cita più contesto"]
```

La regola è severa: il testo deve comparire **esattamente una volta**. Zero vuol dire che il file è cambiato, o che il
modello lo ricorda male. Due vuol dire che la richiesta è ambigua. In entrambi i casi si rifiuta e si spiega perché.

## Lab

Due funzioni quasi uguali e un file che si sposta sotto i piedi. Salvate come `modifica.py`:

```python
FILE = """def saluta(nome):
    print("Ciao", nome)

def congeda(nome):
    print("Ciao", nome)
"""

def per_riga(testo, numero, nuovo):
    righe = testo.split("\n")
    righe[numero - 1] = nuovo
    return "\n".join(righe)

def per_testo(testo, vecchio, nuovo):
    n = testo.count(vecchio)
    if n != 1:
        raise ValueError(f"il testo da cambiare compare {n} volte, non una")
    return testo.replace(vecchio, nuovo)

def compila(testo):
    try:
        compile(testo, "app.py", "exec")
        return "compila"
    except SyntaxError as e:
        return f"rotto: {e.msg}"

# L'agente ha letto il file. Intanto qualcuno aggiunge due righe in cima.
adesso = "import sys\n\n" + FILE
print("per riga:  ", compila(per_riga(adesso, 5, '    print("Addio", nome)')))
print("   ora congeda() dice:", adesso.split("\n")[6].strip(), "(non e' cambiata)")

for vecchio in ('print("Ciao", nome)',
                'def congeda(nome):\n    print("Ciao", nome)',
                'def congeda(nome):\n  print("Ciao", nome)'):
    try:
        nuovo = per_testo(adesso, vecchio, vecchio.replace("Ciao", "Addio"))
        print("per testo: ", compila(nuovo), "-", nuovo.strip().split("\n")[-1].strip())
    except ValueError as e:
        print("per testo:  rifiutato,", e)
```

Eseguitelo con `python3 modifica.py`:

```text
per riga:   compila
   ora congeda() dice: print("Ciao", nome) (non e' cambiata)
per testo:  rifiutato, il testo da cambiare compare 2 volte, non una
per testo:  compila - print("Addio", nome)
per testo:  rifiutato, il testo da cambiare compare 0 volte, non una
```

La modifica per numero compila e finisce dentro `saluta`, che ora saluta due volte. La funzione da correggere è
intatta. Nessun errore, da nessuna parte.

La modifica per testo rifiuta la prima richiesta, perché quella riga c'è due volte. Accetta la seconda, che cita anche
il nome della funzione. E rifiuta la terza, per due spazi mancanti. Sembra pignoleria, ma è il punto: se il modello
non ricorda gli spazi, forse non ricorda nemmeno il resto.

## I dettagli che salvano

- **Dire che cosa non va.** "Compare due volte" permette di rimediare al giro dopo. "Errore" no.
- **Leggere prima di scrivere.** Molti strumenti rifiutano di modificare un file che l'agente non ha letto da poco.
- **Controllare subito.** Dopo ogni modifica, un compilatore o un test. È lo stesso controllo del capitolo sui venti
  passi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non cercare il testo più simile, invece di rifiutare?</summary>
<p>Qualche strumento lo fa, ed è comodo con i modelli piccoli. Il prezzo è che ogni tanto sceglie il punto sbagliato, in
silenzio. Se lo si usa, conviene almeno mostrare che cosa è stato cambiato davvero.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un buon strumento per agenti non cerca di indovinare che cosa volevano dire. Fallisce presto, in modo chiaro, e lascia
al modello la possibilità di riprovare.

Adesso l'agente ha tutto. Resta la domanda più scomoda: funziona? Nel [prossimo capitolo]({{< relref "post/agente-voto" >}}) gli diamo un voto, e scopriamo quanto è
facile sbagliarlo.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
