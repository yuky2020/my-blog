---
title: "The compiler that acts as a librarian"
description: "Rust rejects programs that would compile elsewhere. Its borrowing rules can be explained with a book, and written in forty lines of Python."
slug: "moda-rust-prestiti"
date: 2026-12-24T08:29:00+01:00
lastmod: 2026-12-24T08:29:00+01:00
categories:
    - Software
tags:
    - "Rust"
    - "Languages"
    - "Python"
keywords:
    - "Rust"
    - "borrow checker"
    - "ownership"
    - "memory safety"
image: "cover-en.jpg"
toc: true
links:
  - title: "References and Borrowing"
    description: "The chapter of the official Rust book."
    website: https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html
---

## The problem: someone moved the book

You are reading a list, one element at a time. Meanwhile another part of the program adds something to it. The list no longer fits, gets copied somewhere else, and the old spot is freed. You keep reading **there**, where something else now lives.

In C and C++ this program compiles. Sometimes it works for years. Then it reads someone else's data, or opens the door to an attack. Google and Microsoft have stated more than once that about 70% of their serious vulnerabilities came from memory errors
of this kind.

Languages like Python and Java avoid it with a watchman who works while the program runs. Rust avoids it **before**, with no watchman.

## The library rules

```mermaid
flowchart LR
    L["ico:documento A value<br/>a single owner"] --> R["ico:utente Many readers<br/>nobody writes"]
    L --> W["ico:terminale One who writes<br/>no readers"]
    L --> S["ico:pacchetto Given away<br/>no longer yours"]
```

1. Every value has **one owner**. If you hand it over, you no longer have it.
2. You can lend it **for reading** to as many as you like, or **for writing** to just one. Never both at once.
3. While it is on loan, it can't be handed over.

These are the rules of a well-run shared document: everyone reads, or one person edits.

## Lab

A miniature checker that follows the three rules on five little programs. Save it as `prestiti.py`:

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

Run it with `python3 prestiti.py`:

```text
due lettori                compila
leggo e intanto scrivo     ERRORE: 'w' vuole scrivere, ma 'lista' ha gia' 1 lettori
prima leggo, poi scrivo    compila
uso dopo lo spostamento    ERRORE: 'a' non c'e' piu': spostato in 'b'
sposto una cosa prestata   ERRORE: 'a' e' in prestito, non si puo' spostare
```

The third row teaches the most. Same operations as the second, in a different order: first you finish reading, then you write. And that is fine. Many fights with Rust are solved this way, **by moving a line**.

And here is the real thing, facing our list:

```rust
let mut lista = vec![1, 2, 3];
let primo = &lista[0];
lista.push(4);
println!("{primo}");
```

```text
error[E0502]: cannot borrow `lista` as mutable because it is also borrowed as immutable
```

`primo` points to a spot inside the list. `push` could move the whole list. The compiler doesn't wait to find out.

The difference from our toy is big. We check while the program runs through. Rust proves it by reading the code, along every possible path, before running it.

## The bill

- **At the start it is hard work.** Some structures, such as a list linked in both directions, become an exercise.
- **Compilation is slow** on large projects.
- **It doesn't stop logic errors.** A memory-safe program can still give the money to the wrong person.
- **There is an emergency exit**, `unsafe`, for cases where the compiler can't know. There the responsibility comes back to you.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Do I have to rewrite everything in Rust?</summary>
<p>No. Old, battle-tested code has already lost many of its bugs. The strategy that seems to pay off most is using it for the <strong>new</strong> parts, especially those that read data from outside: file formats, network messages.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A strict compiler is a colleague who finds the bug before the meeting instead of the night after. It is annoying either way, but in the first case you sleep.

From the strictest fashion to the most relaxed: in the [next chapter]({{< relref "post/moda-sqlite" >}}) we go back to a database that is a single file.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
