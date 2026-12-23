---
title: "Due nomi identici che non sono uguali"
description: "Lettere cirilliche che sembrano latine e caratteri invisibili nel codice: come Unicode inganna gli occhi, quali controlli lo scoprono e quali no."
slug: "rompere-unicode-sosia"
date: 2026-12-23T19:00:00+01:00
lastmod: 2026-12-23T19:00:00+01:00
categories:
    - Security
tags:
    - Python
    - Phishing
    - Web Security
keywords:
    - omografi
    - Punycode
    - Trojan Source
    - Unicode
image: "cover.png"
toc: true
links:
  - title: "UTS #39"
    description: "I meccanismi di sicurezza di Unicode."
    website: https://www.unicode.org/reports/tr39/
  - title: "Trojan Source"
    description: "L'articolo e gli esempi."
    website: https://trojansource.codes/
  - title: "Phishing with Unicode Domains"
    description: "Il falso apple.com del 2017."
    website: https://www.xudongz.com/blog/2017/idn-phishing/
---

## Il problema: li avete letti tutti e due

Ecco due nomi: `paypal.com` e `pаypаl.com`. Il primo è scritto con lettere latine. Nel secondo, le due "a" sono
lettere **cirilliche**.

Con molti caratteri tipografici il disegno è identico. Per un computer sono due testi diversi, che portano a due
siti diversi. Nessuna attenzione da parte vostra può distinguerli, perché sullo schermo la differenza non c'è.

## Un disegno, molti numeri

Unicode assegna un numero a ogni carattere di quasi tutte le scritture del mondo. La "a" latina è `U+0061`,
quella cirillica `U+0430`. Sono lettere diverse, di alfabeti diversi, che per ragioni storiche si disegnano allo
stesso modo. Si chiamano **omografi**.

Il DNS è nato per l'ASCII, quindi i nomi con altri caratteri vengono tradotti in una forma che comincia con
`xn--`, detta **Punycode**. Un browser può mostrare l'una o l'altra. Nel 2017 Xudong Zheng registrò un dominio
composto solo da lettere cirilliche che sembrava "apple.com", e alcuni browser diffusi lo mostravano proprio
così.

```mermaid
flowchart LR
    M["ico:posta Link<br/>nella mail"] --> O["ico:utente Occhio:<br/>paypal.com"]
    M --> D["ico:globo DNS:<br/>xn--pypl-53dc.com"]
    D --> S["ico:attaccante Sito<br/>del truffatore"]
    style S fill:#fde2e4,stroke:#e63946
```

## Lo stesso trucco nel codice

Nel 2021 due ricercatori di Cambridge pubblicarono **Trojan Source**. Unicode contiene caratteri invisibili che
cambiano la direzione del testo, necessari per mescolare arabo o ebraico con l'italiano. Messi in un commento o
in una stringa, riordinano ciò che si vede.

Chi rivede il codice legge un controllo seguito da un commento. Il compilatore legge una stringa più lunga, che
contiene anche il finto commento. La revisione approva una cosa e ne viene eseguita un'altra.

## Lab

Salvate come `sosia.py`. I caratteri ingannevoli sono scritti con il loro codice, così il file resta leggibile:

```python
import unicodedata

vero = "paypal.com"
falso = "p\u0430yp\u0430l.com"

print(vero, falso, "uguali?", vero == falso)
print("nel DNS:", falso.encode("idna").decode())
for c in falso[:3]:
    print(f"  U+{ord(c):04X} {unicodedata.name(c)}")

# La normalizzazione unisce le varianti, non i sosia
print("legatura:", unicodedata.normalize("NFKC", "\ufb01le") == "file")
print("sosia:   ", unicodedata.normalize("NFKC", falso) == vero)


def alfabeti(testo):
    return {unicodedata.name(c).split()[0] for c in testo if c.isalpha()}


for nome in (vero, falso, "caffè.it", "\u0430\u0440\u0440\u04cf\u0435.com"):
    print(f"{nome:12} {sorted(alfabeti(nome.rsplit('.', 1)[0]))}")

# Trojan Source: caratteri invisibili che cambiano l'ordine sullo schermo
INVISIBILI = set("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u200b\u200e\u200f")
riga = 'if ruolo != "utente\u202e \u2066# solo amministratori\u2069 \u2066":'
print("sospetti:", [f"col {i} U+{ord(c):04X}" for i, c in enumerate(riga) if c in INVISIBILI])
print("svelata: ", ascii(riga))
```

Eseguitelo con `python3 sosia.py`:

```text
paypal.com pаypаl.com uguali? False
nel DNS: xn--pypl-53dc.com
  U+0070 LATIN SMALL LETTER P
  U+0430 CYRILLIC SMALL LETTER A
  U+0079 LATIN SMALL LETTER Y
legatura: True
sosia:    False
paypal.com   ['LATIN']
pаypаl.com   ['CYRILLIC', 'LATIN']
caffè.it     ['LATIN']
аррӏе.com    ['CYRILLIC']
sospetti: ['col 19 U+202E', 'col 21 U+2066', 'col 43 U+2069', 'col 45 U+2066']
svelata:  'if ruolo != "utente\u202e \u2066# solo amministratori\u2069 \u2066":'
```

Tre osservazioni:

- **La normalizzazione non basta.** `NFKC` unisce le varianti di una lettera, come la legatura "ﬁ". La "a"
  cirillica non è una variante di quella latina, e resta dov'è.
- **Cercare alfabeti mescolati funziona a metà.** Trova il falso PayPal, e lascia in pace "caffè". Ma il finto
  "apple" è tutto cirillico, quindi il controllo non ha nulla da segnalare.
- **La funzione `ascii()` svela tutto.** Quando un testo si comporta in modo strano, è il primo comando da
  provare.

## La correzione

**Per i nomi utente e gli identificatori**, la via più semplice è accettare un solo alfabeto. Se servono più
lingue, il documento Unicode UTS #39 definisce lo *skeleton*: ogni carattere viene sostituito con il suo
rappresentante visivo, e due nomi con lo stesso risultato sono considerati sosia.

**Per i link**, la difesa migliore è non affidarsi agli occhi. Un gestore di password e una chiave FIDO2
confrontano il dominio vero, e sul sito sosia semplicemente non propongono nulla. È il tema di
[MFA resistente al phishing]({{< relref "post/mfa-resistente-al-phishing" >}}).

**Per il codice**, basta un controllo nella pipeline che rifiuti i caratteri di direzione. Questo comando li
cerca nei file di un repository Git:

```bash
git grep -nP '[\x{202A}-\x{202E}\x{2066}-\x{2069}]'
```

## Che cosa è semplificato

- **L'alfabeto si ricava dal nome del carattere**, perché Python non espone la proprietà *Script* di Unicode. Per
  un controllo serio servono le tabelle ufficiali.
- **Il giapponese mescola legittimamente più scritture.** Una regola rigida "un solo alfabeto" lo bloccherebbe.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non vietare i caratteri non ASCII e basta?</summary>
<p>In un identificatore interno è una scelta ragionevole. In un nome di persona o in un dominio significa dire a
gran parte del mondo che la sua lingua non è ammessa. E non risolve tutto: anche in ASCII, <code>rn</code>
somiglia a <code>m</code> e la <code>l</code> minuscola alla <code>I</code> maiuscola.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Tutti i controlli della serie funzionavano, e tutti guardavano la cosa sbagliata: la distribuzione invece della
prevedibilità, la firma valida invece del numero ripetuto, il disegno invece del carattere.

La domanda utile da portarsi via è una sola: **che cosa sta vedendo chi attacca, che io non considero
un'informazione?** L'elenco completo è nella
[pagina della serie]({{< relref "post/rompere-per-capire-la-serie" >}}).
