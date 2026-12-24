---
title: "Un programma di 44 byte che gira ovunque"
description: "WebAssembly è uscito dal browser e adesso sta nei server, nei plugin e ai bordi della rete. Scriviamone uno a mano, byte per byte."
slug: "moda-webassembly"
date: 2026-12-24T08:19:00+01:00
lastmod: 2026-12-24T08:19:00+01:00
categories:
    - Software
tags:
    - "WebAssembly"
    - "Bytecode"
    - "Python"
keywords:
    - "WebAssembly"
    - "Wasm"
    - "bytecode"
    - "sandbox"
    - "plugin"
image: "cover.png"
toc: true
links:
  - title: "Specifica WebAssembly"
    description: "Il documento ufficiale."
    website: https://webassembly.github.io/spec/core/
---

## Il problema: far girare il codice di un altro

Avete un programma e volete permettere agli altri di estenderlo. Se caricate il loro codice così com'è, può fare tutto quello che fate voi: leggere file, aprire connessioni. Se lo mettete in un contenitore, ogni piccola funzione si porta
dietro mezzo sistema operativo.

Serve qualcosa di piccolo, veloce e **sordo per costruzione**: che non possa toccare nulla, a meno che non glielo passiate voi.

## Una macchina immaginaria

WebAssembly, o Wasm, è un linguaggio macchina per un processore che non esiste. Si compila da C, Rust, Go e molti altri. Poi ogni computer lo traduce nel proprio.

Il processore immaginario lavora con una **pila di piatti**. Si appoggia un numero, se ne appoggia un altro, e "somma" prende i due in cima e rimette il risultato.

```mermaid
flowchart LR
    A["20 · 1"] -- "i32.add" --> B["21"]
    B -- "i32.const 2" --> C["21 · 2"]
    C -- "i32.mul" --> D["ico:ok 42"]
```

## Lab

Costruiamo il file a mano: intestazione, tipo, funzione, nome, codice. Poi lo eseguiamo due volte: con un interprete di venti righe e, se avete Node.js, con un motore vero. Salvate come `wasm.py`:

```python
import subprocess
from pathlib import Path
from tempfile import mkdtemp

def sezione(numero, corpo):
    return bytes([numero, len(corpo)]) + corpo

I32, FUNZIONE = 0x7F, 0x60
codice = bytes([
    0x00,                    # nessuna variabile locale
    0x20, 0x00,              # local.get 0    metti a sulla pila
    0x20, 0x01,              # local.get 1    metti b sulla pila
    0x6A,                    # i32.add        togline due, metti la somma
    0x41, 0x02,              # i32.const 2
    0x6C,                    # i32.mul
    0x0B,                    # fine
])
modulo = (b"\0asm" + bytes([1, 0, 0, 0])
          + sezione(1, bytes([1, FUNZIONE, 2, I32, I32, 1, I32]))  # il tipo
          + sezione(3, bytes([1, 0]))                              # una funzione
          + sezione(7, bytes([1, 3]) + b"fai" + bytes([0, 0]))     # il nome
          + sezione(10, bytes([1, len(codice)]) + codice))
print(len(modulo), "byte:", modulo.hex(" "))

def esegui(codice, *arg):
    """Un interprete in miniatura: una pila e cinque istruzioni."""
    pila, i = [], 1
    while True:
        op = codice[i]
        if op == 0x20:
            pila.append(arg[codice[i + 1]])
            i += 2
        elif op == 0x41:
            pila.append(codice[i + 1])
            i += 2
        elif op in (0x6A, 0x6C):
            b, a = pila.pop(), pila.pop()
            pila.append((a + b if op == 0x6A else a * b) % 2**32)
            i += 1
        elif op == 0x0B:
            return pila.pop()

print("interprete in Python:", esegui(codice, 20, 1))

f = Path(mkdtemp()) / "somma.wasm"
f.write_bytes(modulo)
JS = """const b = require('fs').readFileSync(process.argv[1]);
WebAssembly.instantiate(b).then(m => console.log(m.instance.exports.fai(20, 1)))"""
r = subprocess.run(["node", "-e", JS, str(f)], capture_output=True, text=True)
print("motore vero, Node.js:", r.stdout.strip() or r.stderr[:200])
```

Eseguitelo con `python3 wasm.py`:

```text
44 byte: 00 61 73 6d 01 00 00 00 01 07 01 60 02 7f 7f 01 7f 03 02 01 00 07 07 01 03 66 61 69 00 00 0a 0c 01 0a 00 20 00 20 01 6a 41 02 6c 0b
interprete in Python: 42
motore vero, Node.js: 42
```

**Quarantaquattro byte**, e il motore vero è d'accordo con il nostro: 42. I primi quattro sono `00 61 73 6d`, cioè `asm` preceduto da uno zero. In mezzo si riconosce `66 61 69`: è il nome della funzione, `fai`.

Il nostro interprete è molto incompleto. Legge numeri di un solo byte, e salta il passaggio più importante di quelli veri: la **verifica**. Prima di eseguire, un motore controlla che la pila torni sempre e che i tipi combacino. Un modulo
sbagliato viene rifiutato prima di partire.

## Perché è di moda adesso

- **Non può fare niente, da solo.** Nel nostro modulo non c'è modo di aprire un file: non esiste l'istruzione. Se serve, chi lo ospita gli passa una funzione, e decide quale.
- **Parte subito.** Di solito in millisecondi o meno, dove un contenitore ne chiede molti di più. Comodo per funzioni che vivono un istante.
- **È uno solo.** Lo stesso file va su un portatile, su un server ARM e in un browser.

È una buona casa anche per gli strumenti degli agenti: codice scritto da un modello, a cui si consegna solo ciò che serve.

## Che cosa non è

Non sostituisce JavaScript, e non rende tutto più veloce per magia. Fuori dal browser le interfacce per file, rete e orologio sono ancora in movimento. E l'isolamento vale quanto il motore: anche i motori hanno avuto bug.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Assomiglia a Java, no?</summary>
<p>L'idea di una macchina immaginaria è la stessa. Le differenze sono di taglia e di fiducia: Wasm è più piccolo, non è legato a un linguaggio, e parte dal presupposto che il codice sia di uno sconosciuto.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Una buona gabbia non è quella che controlla ogni mossa. È quella in cui le mosse pericolose non hanno un nome.

Un'altra parola che si sente ovunque è "vettoriale". Nel [prossimo capitolo]({{< relref "post/moda-database-vettoriali" >}}) cerchiamo dieci punti in mezzo a ventimila, guardandone meno di uno su dieci.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
