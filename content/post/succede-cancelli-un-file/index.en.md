---
title: "Deleted doesn't mean gone"
description: "Empty the bin and the file's contents stay where they were. Only a line in the index gets torn out, and the rest sits there waiting."
slug: "succede-cancelli-un-file"
date: 2026-12-24T11:30:00+01:00
lastmod: 2026-12-24T11:30:00+01:00
categories:
    - Security
tags:
    - "Disks"
    - "Privacy"
    - "Python"
keywords:
    - "deleted file recovery"
    - "TRIM"
    - "secure erase"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "PhotoRec"
    description: "The free program that recovers files by looking for them directly on the disk."
    website: https://www.cgsecurity.org/wiki/PhotoRec
---

## The problem: too fast to be true

Copying a ten gigabyte film takes a few minutes. Deleting it, an instant. If deleting meant removing the data, the two times would be similar.

So it doesn't mean that.

## A book and its index

A disk is a book with an index. The index says: *diario.txt* is on pages 2, 3 and 4. When you delete, the system **removes the line from the index** and marks the three pages as reusable. The pages stay written.

```mermaid
flowchart LR
    C["ico:utente Delete"] --> I["ico:regole Index<br/>line removed"]
    C -. "doesn't touch them" .-> P["ico:disco Pages<br/>still written"]
    P --> R["ico:lente Recoverable"]
    P --> S["ico:documento Overwritten, sooner or later,<br/>by another file"]
```

It is a sensible choice: rewriting everything would take time and wear out the disk. But there are two consequences, one convenient and one not.

## Lab

A disk of five blocks, holding a shopping list and a secret. The dots are empty space. Press **Run** below: it runs in your browser. Or save it as `cestino.py`:

```python
BLOCCO = 16

class Disco:
    def __init__(self, blocchi):
        self.byte = bytearray(b"." * BLOCCO * blocchi)
        self.libero = [True] * blocchi
        self.indice = {}                           # name -> (blocks, length)

    def scrivi(self, nome, testo):
        dati = testo.encode()
        servono = -(-len(dati) // BLOCCO)
        presi = [i for i, l in enumerate(self.libero) if l][:servono]
        for n, i in enumerate(presi):
            pezzo = dati[n * BLOCCO:(n + 1) * BLOCCO]
            self.byte[i * BLOCCO:i * BLOCCO + len(pezzo)] = pezzo
            self.libero[i] = False
        self.indice[nome] = (presi, len(dati))

    def cancella(self, nome):
        for i in self.indice.pop(nome)[0]:         # nobody touches the bytes
            self.libero[i] = True

    def mostra(self, titolo):
        print(f"{titolo:24} indice={list(self.indice)}")
        print("   " + "|".join(self.byte[i:i + BLOCCO].decode("ascii", "replace")
                               for i in range(0, len(self.byte), BLOCCO)))

d = Disco(5)
d.scrivi("lista.txt", "pane, uova, sale")
d.scrivi("diario.txt", "Il codice della cassaforte e' 7319")
d.mostra("due file")
d.cancella("diario.txt")
d.mostra("diario cancellato")
print("   recupero:", bytes(d.byte).partition(b"cassaforte")[1:])
d.scrivi("foto.jpg", "nuova foto delle vacanze")
d.mostra("un file nuovo sopra")
```

The result, the same as `python3 cestino.py`:

```text
due file                 indice=['lista.txt', 'diario.txt']
   pane, uova, sale|Il codice della |cassaforte e' 73|19..............|................
diario cancellato        indice=['lista.txt']
   pane, uova, sale|Il codice della |cassaforte e' 73|19..............|................
   recupero: (b'cassaforte', b" e' 7319..............................")
un file nuovo sopra      indice=['lista.txt', 'foto.jpg']
   pane, uova, sale|nuova foto delle| vacanzete e' 73|19..............|................
```

The program speaks Italian: the secret is a safe code, and the labels read "two files", "diary deleted" and "a new file on top". After the deletion the blocks are **identical**. To find the code you don't need the index: just search for the word in the bytes, and that is what recovery programs do.

Look at the last line. The new photo has covered half the diary, but `e' 73` and `19` are still there. A file that is half overwritten is half deleted.

## It depends on the disk

- **Magnetic disk or old USB stick:** it works exactly like this. If you deleted something by mistake, stop using it at once.
- **SSD:** the system tells the disk that those blocks are no longer needed, with a command called TRIM. The disk cleans them when it suits it, often soon. Recovery usually fails, but nobody guarantees you when.
- **Phone:** the data is already encrypted. A factory reset **throws away the key**, and what's left is noise. It's the best method of the three.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> I have to give away my old computer. What do I do?</summary>
<p>If the disk was encrypted from the start, reset the system and delete the keys. If it wasn't, use the manufacturer's secure erase for an SSD, or a full overwrite for a magnetic disk. And first, copy off what you need.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Really deleting is hard, so it pays to think about it beforehand: an encrypted disk is erased by throwing away a key.

Ten gestures, ten mechanisms. None is magic, and almost all of them fit in fifty lines.

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
