---
title: "Cancellato non vuol dire sparito"
description: "Svuotate il cestino e il contenuto del file resta dov'era. Si strappa solo una riga dell'indice, e il resto rimane lì ad aspettare."
slug: "succede-cancelli-un-file"
date: 2026-12-24T11:30:00+01:00
lastmod: 2026-12-24T11:30:00+01:00
categories:
    - Security
tags:
    - "Dischi"
    - "Privacy"
    - "Python"
keywords:
    - "recupero file cancellati"
    - "TRIM"
    - "cancellazione sicura"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "PhotoRec"
    description: "Il programma libero che recupera i file cercandoli direttamente sul disco."
    website: https://www.cgsecurity.org/wiki/PhotoRec
---

## Il problema: troppo veloce per essere vero

Copiare un film da dieci gigabyte richiede qualche minuto. Cancellarlo, un istante. Se cancellare volesse dire togliere i dati, i due tempi si somiglierebbero.

Infatti non vuol dire quello.

## Un libro e il suo indice

Un disco è un libro con un indice. L'indice dice: *diario.txt* sta nelle pagine 2, 3 e 4. Quando cancellate, il sistema **toglie la riga dall'indice** e segna le tre pagine come riutilizzabili. Le pagine restano scritte.

```mermaid
flowchart LR
    C["ico:utente Cancella"] --> I["ico:regole Indice<br/>riga tolta"]
    C -. "non le tocca" .-> P["ico:disco Pagine<br/>ancora scritte"]
    P --> R["ico:lente Recuperabili"]
    P --> S["ico:documento Coperte, prima o poi,<br/>da un altro file"]
```

È una scelta sensata: riscrivere tutto costerebbe tempo e consumerebbe il disco. Ma le conseguenze sono due, una comoda e una no.

## Lab

Un disco da cinque blocchi, con dentro una lista della spesa e un segreto. I punti sono spazio vuoto. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `cestino.py`:

```python
BLOCCO = 16

class Disco:
    def __init__(self, blocchi):
        self.byte = bytearray(b"." * BLOCCO * blocchi)
        self.libero = [True] * blocchi
        self.indice = {}                           # nome -> (blocchi, lunghezza)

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
        for i in self.indice.pop(nome)[0]:         # i byte non li tocca nessuno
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

Il risultato, uguale a quello di `python3 cestino.py`:

```text
due file                 indice=['lista.txt', 'diario.txt']
   pane, uova, sale|Il codice della |cassaforte e' 73|19..............|................
diario cancellato        indice=['lista.txt']
   pane, uova, sale|Il codice della |cassaforte e' 73|19..............|................
   recupero: (b'cassaforte', b" e' 7319..............................")
un file nuovo sopra      indice=['lista.txt', 'foto.jpg']
   pane, uova, sale|nuova foto delle| vacanzete e' 73|19..............|................
```

Dopo la cancellazione i blocchi sono **identici**. Per trovare il codice non serve l'indice: basta cercare la parola nei byte, ed è quello che fanno i programmi di recupero.

Guardate l'ultima riga. La foto nuova ha coperto metà del diario, ma `e' 73` e `19` sono ancora lì. Un file coperto a metà è cancellato a metà.

## Dipende dal disco

- **Disco magnetico o vecchia chiavetta:** funziona proprio così. Se avete cancellato qualcosa per sbaglio, smettete subito di usarlo.
- **SSD:** il sistema avvisa il disco che quei blocchi non servono più, con un comando chiamato TRIM. Il disco li pulisce quando gli fa comodo, spesso presto. Il recupero di solito fallisce, ma nessuno vi garantisce quando.
- **Telefono:** i dati sono già cifrati. Il ripristino di fabbrica **butta la chiave**, e quello che resta è rumore. È il metodo migliore dei tre.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Devo regalare il vecchio computer. Che cosa faccio?</summary>
<p>Se il disco era cifrato fin dall'inizio, ripristinate il sistema eliminando le chiavi. Se non lo era, usate la cancellazione sicura del produttore per un SSD, o una riscrittura completa per un disco magnetico. E prima fate una copia di quello che vi serve.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Cancellare davvero è difficile, e per questo conviene pensarci prima: un disco cifrato si cancella buttando una chiave.

Dieci gesti, dieci meccanismi. Nessuno è magia, e quasi tutti stanno in cinquanta righe.

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
