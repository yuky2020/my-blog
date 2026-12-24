---
title: "Il compilatore che fa il bibliotecario"
description: "Rust rifiuta programmi che altrove compilerebbero. Le sue regole sui prestiti si spiegano con un libro, e si scrivono in quaranta righe di Python."
slug: "moda-rust-prestiti"
date: 2026-12-24T08:29:00+01:00
lastmod: 2026-12-24T08:29:00+01:00
categories:
    - Software
tags:
    - "Rust"
    - "Linguaggi"
    - "Python"
keywords:
    - "Rust"
    - "borrow checker"
    - "ownership"
    - "memory safety"
image: "cover.png"
toc: true
links:
  - title: "References and Borrowing"
    description: "Il capitolo del libro ufficiale di Rust."
    website: https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html
---

## Il problema: qualcuno ha spostato il libro

State leggendo una lista, un elemento alla volta. Intanto un'altra parte del programma ci aggiunge qualcosa. La lista non ci sta più, viene copiata altrove, e il vecchio posto liberato. Voi continuate a leggere **lì**, dove ora c'è altro.

In C e C++ questo programma compila. A volte funziona per anni. Poi legge dati di un altro, o apre la porta a un attacco. Google e Microsoft hanno dichiarato più volte che circa il 70% delle loro vulnerabilità gravi nasceva da errori di
memoria di questo tipo.

I linguaggi come Python e Java lo evitano con un sorvegliante che lavora mentre il programma gira. Rust lo evita **prima**, senza sorvegliante.

## Le regole della biblioteca

```mermaid
flowchart LR
    L["ico:documento Un valore<br/>un solo proprietario"] --> R["ico:utente Tanti lettori<br/>nessuno scrive"]
    L --> W["ico:terminale Uno che scrive<br/>nessun lettore"]
    L --> S["ico:pacchetto Ceduto<br/>non è più vostro"]
```

1. Ogni valore ha **un proprietario**. Se lo cedete, non l'avete più.
2. Si può prestare **in lettura** a quanti si vuole, oppure **in scrittura** a uno solo. Mai le due cose insieme.
3. Finché è in prestito, non si può cedere.

Sono le regole di un documento condiviso ben gestito: tutti leggono, oppure uno corregge.

## Lab

Un controllore in miniatura, che segue le tre regole su cinque programmini. Salvate come `prestiti.py`:

```python
class Errore(Exception):
    pass

class Controllore:
    """Le tre regole del prestito, in miniatura."""
    def __init__(self):
        self.proprietari, self.prestiti = {}, {}

    def crea(self, v):
        self.proprietari[v] = "vivo"

    def sposta(self, da, a):
        self.usa(da)
        if any(p[0] == da for p in self.prestiti.values()):
            raise Errore(f"{da!r} e' in prestito, non si puo' spostare")
        self.proprietari[da] = f"spostato in {a!r}"
        self.proprietari[a] = "vivo"

    def usa(self, v):
        if self.proprietari.get(v) != "vivo":
            raise Errore(f"{v!r} non c'e' piu': {self.proprietari.get(v)}")

    def presta(self, v, nome, scrive=False):
        self.usa(v)
        altri = [p for p in self.prestiti.values() if p[0] == v]
        if scrive and altri:
            raise Errore(f"{nome!r} vuole scrivere, ma {v!r} ha gia' {len(altri)} lettori")
        if any(p[1] for p in altri):
            raise Errore(f"qualcuno sta gia' scrivendo su {v!r}")
        self.prestiti[nome] = (v, scrive)

    def restituisci(self, nome):
        del self.prestiti[nome]

PROGRAMMI = {
    "due lettori": "crea lista|presta lista r1|presta lista r2",
    "leggo e intanto scrivo": "crea lista|presta lista r1|presta lista w scrive",
    "prima leggo, poi scrivo":
        "crea lista|presta lista r1|restituisci r1|presta lista w scrive",
    "uso dopo lo spostamento": "crea a|sposta a b|usa a",
    "sposto una cosa prestata": "crea a|presta a r1|sposta a b",
}
for nome, testo in PROGRAMMI.items():
    c = Controllore()
    try:
        for riga in testo.split("|"):
            comando, *arg = riga.split()
            if arg[-1] == "scrive":
                arg[-1] = True
            getattr(c, comando)(*arg)
        print(f"{nome:26} compila")
    except Errore as e:
        print(f"{nome:26} ERRORE: {e}")
```

Eseguitelo con `python3 prestiti.py`:

```text
due lettori                compila
leggo e intanto scrivo     ERRORE: 'w' vuole scrivere, ma 'lista' ha gia' 1 lettori
prima leggo, poi scrivo    compila
uso dopo lo spostamento    ERRORE: 'a' non c'e' piu': spostato in 'b'
sposto una cosa prestata   ERRORE: 'a' e' in prestito, non si puo' spostare
```

La terza riga è quella che insegna di più. Stesse operazioni della seconda, in un altro ordine: prima si finisce di leggere, poi si scrive. E va bene. Molti litigi con Rust si risolvono così, **spostando una riga**.

Ed ecco quello vero, davanti alla nostra lista:

```rust
let mut lista = vec![1, 2, 3];
let primo = &lista[0];
lista.push(4);
println!("{primo}");
```

```text
error[E0502]: cannot borrow `lista` as mutable because it is also borrowed as immutable
```

`primo` indica un posto dentro la lista. `push` potrebbe spostarla tutta. Il compilatore non aspetta di scoprirlo.

La differenza con il nostro giocattolo è grande. Noi controlliamo mentre il programma scorre. Rust lo dimostra leggendo il codice, per tutte le strade possibili, prima di eseguirlo.

## Il conto

- **All'inizio è faticoso.** Certe strutture, come una lista con collegamenti in due direzioni, diventano un esercizio.
- **La compilazione è lenta**, su progetti grandi.
- **Non ferma gli errori di logica.** Un programma sicuro nella memoria può comunque dare i soldi alla persona sbagliata.
- **C'è un'uscita di emergenza**, `unsafe`, per i casi in cui il compilatore non può sapere. Lì la responsabilità torna a voi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Devo riscrivere tutto in Rust?</summary>
<p>No. Il codice vecchio e collaudato ha già perso molti dei suoi bug. La strategia che sembra rendere di più è usarlo per le parti <strong>nuove</strong>, soprattutto quelle che leggono dati da fuori: formati di file, messaggi di rete.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un compilatore severo è un collega che trova il bug prima della riunione invece che la notte dopo. È antipatico in entrambi i casi, ma nel primo si dorme.

Dalla moda più severa alla più rilassata: nel [prossimo capitolo]({{< relref "post/moda-sqlite" >}}) si torna a un database che è un solo file.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
