---
title: "A 44-byte program that runs everywhere"
description: "WebAssembly has left the browser and now lives in servers, plugins and at the edge of the network. Let's write one by hand, byte by byte."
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
image: "cover-en.jpg"
toc: true
links:
  - title: "WebAssembly Specification"
    description: "The official document."
    website: https://webassembly.github.io/spec/core/
---

## The problem: running someone else's code

You have a program and you want to let others extend it. If you load their code as it is, it can do everything you can: read files, open connections. If you put it in a container, every little function drags
half an operating system along with it.

You need something small, fast and **deaf by design**: something that can't touch anything unless you hand it over yourself.

## An imaginary machine

WebAssembly, or Wasm, is a machine language for a processor that doesn't exist. You compile to it from C, Rust, Go and many others. Then every computer translates it into its own.

The imaginary processor works with a **stack of plates**. You put a number on, put another one on, and "add" takes the two on top and puts the result back.

```mermaid
flowchart LR
    A["20 · 1"] -- "i32.add" --> B["21"]
    B -- "i32.const 2" --> C["21 · 2"]
    C -- "i32.mul" --> D["ico:ok 42"]
```

## Lab

We build the file by hand: header, type, function, name, code. Then we run it twice: with a twenty-line interpreter and, if you have Node.js, with a real engine. Save it as `wasm.py`:

```python
import subprocess
from pathlib import Path
from tempfile import mkdtemp

def sezione(numero, corpo):
    return bytes([numero, len(corpo)]) + corpo

I32, FUNZIONE = 0x7F, 0x60
codice = bytes([
    0x00,                    # no local variables
    0x20, 0x00,              # local.get 0    push a onto the stack
    0x20, 0x01,              # local.get 1    push b onto the stack
    0x6A,                    # i32.add        pop two, push the sum
    0x41, 0x02,              # i32.const 2
    0x6C,                    # i32.mul
    0x0B,                    # end
])
modulo = (b"\0asm" + bytes([1, 0, 0, 0])
          + sezione(1, bytes([1, FUNZIONE, 2, I32, I32, 1, I32]))  # the type
          + sezione(3, bytes([1, 0]))                              # one function
          + sezione(7, bytes([1, 3]) + b"fai" + bytes([0, 0]))     # the name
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

Run it with `python3 wasm.py`:

```text
44 byte: 00 61 73 6d 01 00 00 00 01 07 01 60 02 7f 7f 01 7f 03 02 01 00 07 07 01 03 66 61 69 00 00 0a 0c 01 0a 00 20 00 20 01 6a 41 02 6c 0b
interprete in Python: 42
motore vero, Node.js: 42
```

**Forty-four bytes**, and the real engine agrees with ours: 42. The first four are `00 61 73 6d`, that is `asm` preceded by a zero. In the middle you can spot `66 61 69`: it is the function name, `fai`.

Our interpreter is very incomplete. It reads single-byte numbers only, and skips the most important step of the real ones: **validation**. Before running, an engine checks that the stack always balances and that types match. A wrong
module is rejected before it starts.

## Why it is in fashion now

- **It can't do anything on its own.** In our module there is no way to open a file: the instruction doesn't exist. If needed, the host passes it a function, and decides which.
- **It starts right away.** Usually in milliseconds or less, where a container needs many more. Handy for functions that live for an instant.
- **It is one and the same.** The same file goes on a laptop, on an ARM server and in a browser.

It is also a good home for agent tools: code written by a model, handed only what it needs.

## What it isn't

It doesn't replace JavaScript, and it doesn't make everything faster by magic. Outside the browser the interfaces for files, network and clock are still moving. And the isolation is only as good as the engine: engines have had bugs too.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> It looks like Java, doesn't it?</summary>
<p>The idea of an imaginary machine is the same. The differences are of size and trust: Wasm is smaller, isn't tied to one language, and starts from the assumption that the code comes from a stranger.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A good cage isn't one that checks every move. It is one in which the dangerous moves have no name.

Another word you hear everywhere is "vector". In the [next chapter]({{< relref "post/moda-database-vettoriali" >}}) we look for ten points among twenty thousand, looking at fewer than one in ten.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
