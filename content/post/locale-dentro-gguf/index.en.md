---
title: "What is inside a GGUF file"
description: "The file you download to run a model at home is not magic: a header, a few labels, lots of numbers. We write one of 236 bytes."
slug: "locale-dentro-gguf"
date: 2026-12-24T08:26:00+01:00
lastmod: 2026-12-24T08:26:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Formats"
    - "Python"
keywords:
    - "GGUF"
    - "llama.cpp"
    - "formato modelli"
    - "safetensors"
image: "cover-en.jpg"
toc: true
links:
  - title: "GGUF specification"
    description: "The official document of the format."
    website: https://github.com/ggml-org/ggml/blob/master/docs/gguf.md
---

## The problem: a five-gig file and no idea

You download a `.gguf`, feed it to a program, and it talks. What does it contain? Code? Is it dangerous?

The question is serious. For years many models circulated in Python's `pickle` format, which on opening can **execute
instructions**. A downloaded model could be any program at all.

GGUF was born differently: data only. Nothing to execute.

## The structure

```mermaid
flowchart TB
    A["ico:certificato GGUF, version 3<br/>how many metadata, how many tensors"] --> B["ico:documento Metadata<br/>architecture, name, context"]
    B --> C["ico:regole Index<br/>name, shape and position"]
    C --> D["Padding<br/>up to a multiple of 32"]
    D --> E["ico:disco The numbers"]
```

The first four letters are literally `GGUF`. Then the metadata, which is enough to start the model with no other files. Then
the index of the **tensors**, that is, the tables of numbers. Finally the tables.

That padding is not nitpicking. Starting from an address that is a multiple of 32, the file can be mapped straight into memory,
without copying it. It is why a model already used once restarts almost immediately: it is still in the system's
memory.

## Lab

We write a GGUF with three metadata entries and three numbers, then read it back. At the end we break one on purpose. Save it as
`gguf_mini.py`:

```python
import struct
from pathlib import Path
from tempfile import mkdtemp

U32, STRINGA = 4, 8            # type codes in the format
F32 = 0                        # tensor type code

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
    b += b"\0" * (-len(b) % 32)          # the data starts aligned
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
rotto[24:32] = struct.pack("<Q", 2**60)       # the first length lies
try:
    apri(bytes(rotto))
except ValueError as e:
    print("file manomesso:", e)
```

Run it with `python3 gguf_mini.py`:

```text
GGUF v3: 3 metadati, 1 tensore
  general.architecture = 'llama'
  general.name = 'Minuscolo'
  llama.context_length = 8192
  token_embd.weight: 3 numeri dal byte 224 -> (0.5, -1.0, 0.25)
GGUF v3: 3 metadati, 1 tensore
file manomesso: stringa da 1152921504606846976 byte in un file da 236
```

The reader only understands the two types needed here. The real one handles a dozen.

## Data only doesn't mean harmless

Look at the last line. The tampered file (`file manomesso`) declares a string **a billion billion bytes** long. Our reader
compares that number with the size of the file and stops.

A careless reader, written in C, trusts it and tries to reserve the memory or to read past the edge. Bugs of this kind
have been found in model readers too. So:

- keep the program that opens the files up to date;
- download from people you know, and compare the hash when there is one;
- remember that the file can contain a **chat template**, that is, the text used to package the messages.
  That too is written by whoever prepared the file.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> And safetensors?</summary>
<p>It is another data-only format, widely used for models not yet compressed. The header is JSON. The family resemblance is
strong: there too you read names and positions first, then the numbers.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A format is well made when you can read it with a short, suspicious program. Ours fits on one page, and the best
part is the line that says no.

The file is open, the model talks, but you would like it to talk faster. In the [next chapter]({{< relref "post/locale-due-modelli" >}}) we give it a hasty assistant.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
