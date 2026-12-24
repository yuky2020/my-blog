---
title: "Ci sta nella mia scheda video?"
description: "Due moltiplicazioni bastano per sapere se un modello entra nel vostro computer, prima di scaricare venti gigabyte per niente."
slug: "locale-quanta-memoria"
date: 2026-12-24T08:06:00+01:00
lastmod: 2026-12-24T08:06:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Hardware"
    - "Python"
keywords:
    - "VRAM"
    - "quantità memoria LLM"
    - "contesto"
    - "modelli in locale"
image: "cover.png"
toc: true
links:
  - title: "PagedAttention"
    description: "Perché la cache occupa così tanto, e come gestirla."
    website: https://arxiv.org/abs/2309.06180
---

## Il problema: venti gigabyte scaricati per niente

Il nome del modello finisce con "8B". La vostra scheda ha 8 GB. Sembra fatta apposta, e invece il programma si chiude
con "out of memory".

Quel "B" sta per *billion*, **miliardi di parametri**, non per byte. Quanto pesa un parametro dipende da come è scritto.

## Il conto dei pesi

- a 16 bit, il formato più comune con cui un modello viene pubblicato: 2 byte ciascuno, quindi 8 miliardi fanno circa
  15 GiB;
- a 8 bit: la metà;
- a circa 4,5 bit, cioè la quantizzazione "a 4 bit" con il suo contorno: poco più di 4 GiB.

La regola a mente: **a 4 bit, i miliardi di parametri diviso due, più un pochino, sono i gigabyte**.

## Il conto che si dimentica

Durante la conversazione il modello tiene da parte degli appunti su ogni parola già letta, per non rileggerla. Si chiama
**cache KV** e cresce con la lunghezza del testo.

```mermaid
flowchart LR
    V["ico:disco Memoria della scheda"] --> P["Pesi<br/>fissi"]
    V --> K["Cache<br/>cresce con il testo"]
    V --> L["Lavoro<br/>quasi 1 GB"]
    K -. "contesto lungo" .-> X["ico:bug Non ci sta più"]
    style X fill:#fde2e4,stroke:#e63946
```

## Lab

La forma è quella tipica di un modello da 8 miliardi: 32 strati, 8 teste per la cache, 128 numeri per testa. Salvate come
`memoria_gpu.py`:

```python
def pesi(miliardi, bit):
    return miliardi * 1e9 * bit / 8 / 2**30

def cache(strati, teste_kv, dim_testa, contesto, byte=2):
    # due tabelle (chiavi e valori) per ogni strato
    return 2 * strati * teste_kv * dim_testa * contesto * byte / 2**30

# Una forma tipica da 8 miliardi di parametri
STRATI, TESTE_KV, DIM = 32, 8, 128
SCHEDA = 8.0
MARGINE = 0.8          # quello che si prendono driver e calcoli

print(f"Scheda da {SCHEDA:.0f} GiB, modello da 8 miliardi di parametri\n")
print("bit   contesto    pesi   cache  totale")
for bit in (16, 8, 4.5):
    for ctx in (8192, 32768, 131072):
        p, c = pesi(8, bit), cache(STRATI, TESTE_KV, DIM, ctx)
        t = p + c + MARGINE
        print(f"{bit:4}  {ctx:8}  {p:6.1f}  {c:6.1f}  {t:6.1f}  "
              f"{'ci sta' if t <= SCHEDA else 'no'}")
```

Eseguitelo con `python3 memoria_gpu.py`:

```text
Scheda da 8 GiB, modello da 8 miliardi di parametri

bit   contesto    pesi   cache  totale
  16      8192    14.9     1.0    16.7  no
  16     32768    14.9     4.0    19.7  no
  16    131072    14.9    16.0    31.7  no
   8      8192     7.5     1.0     9.3  no
   8     32768     7.5     4.0    12.3  no
   8    131072     7.5    16.0    24.3  no
 4.5      8192     4.2     1.0     6.0  ci sta
 4.5     32768     4.2     4.0     9.0  no
 4.5    131072     4.2    16.0    21.0  no
```

Su nove combinazioni ne entra **una**. Colpisce l'ultima colonna: a 131 mila token la cache pesa 16 GiB, **quattro volte
il modello**. Il numero sulla pagina del modello, "contesto 128k", è quello che sa leggere, non quello che la vostra
scheda può tenere.

Per il vostro modello servono tre numeri, che di solito stanno nel suo file di configurazione. I nomi cambiano, ma sono il
numero di strati, le teste per chiavi e valori, e la dimensione di ogni testa.

## Se non ci sta

- **Ridurre il contesto.** Il rimedio più rapido, e spesso quello giusto: molti programmi lo riservano tutto all'avvio.
- **Comprimere anche la cache.** A 8 bit si dimezza, di solito con poco danno.
- **Lasciare qualche strato alla CPU.** Funziona, ma va molto più piano: il perché è tra due capitoli.
- **Un modello più piccolo.** Uno da 4 miliardi che risponde subito batte uno da 8 che striscia.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E sui computer con memoria unificata?</summary>
<p>Lì processore e grafica usano la stessa RAM, quindi il limite è molto più alto. Bisogna però lasciarne al sistema e agli
altri programmi, e la velocità dipende da quanto è larga quella memoria.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Prima si fa il conto, poi si scarica. Pesi più cache più un margine: se la somma supera la scheda, non c'è opzione magica
che tenga.

Il salto da 15 a 4 GiB sembra un regalo. Nel [prossimo capitolo]({{< relref "post/locale-quattro-bit" >}}) andiamo a vedere che cosa si è perso per strada.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
