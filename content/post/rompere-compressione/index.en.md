---
title: "The length that gives away the secret"
description: "Compressing before encrypting leaks information through the length. The lab rebuilds a CSRF token just by looking at how many bytes go by, like CRIME and BREACH."
slug: "rompere-compressione"
date: 2026-12-23T18:40:00+01:00
lastmod: 2026-12-23T18:40:00+01:00
categories:
    - Security
tags:
    - Python
    - TLS
    - Web Security
keywords:
    - BREACH
    - CRIME
    - HTTP compression
    - CSRF token
image: "cover-en.jpg"
toc: true
links:
  - title: "BREACH"
    description: "The attack authors' site."
    website: https://www.breachattack.com/
  - title: "RFC 7457"
    description: "Summary of known attacks on TLS."
    website: https://www.rfc-editor.org/rfc/rfc7457
---

## The problem: two good ideas together

Compressing a page before sending it is a good idea: it arrives sooner. Encrypting it is a great idea. Doing
both, in the most natural order, can reveal a secret contained in the page.

In 2012 the CRIME attack exploited TLS compression to steal cookies. In 2013 BREACH did the same with HTTP
compression, which we still use today.

## Encryption doesn't hide the length

Someone watching an encrypted connection can't read the content, but sees how many bytes go by. Usually that
doesn't matter.

Compression, however, ties the length to the **content**. Algorithms like DEFLATE replace repetitions with a
back-reference: "copy the 12 characters you saw 80 positions ago". The more a text repeats itself, the
shorter it gets.

Now imagine a page that contains a secret token and echoes the text the user searched for. If the searched
text looks like the token, the page gets shorter.

```mermaid
flowchart LR
    A["ico:attaccante Search<br/>token=a, token=b..."] --> P["ico:server Page with<br/>token=7f3c"]
    P --> Z["ico:ingranaggi Compress"]
    Z --> C["ico:lucchetto Encrypt"]
    C --> O["ico:lente How many bytes?"]
    O -. "shorter: guessed" .-> A
    style O fill:#fde2e4,stroke:#e63946
```

## One character at a time

The attacker searches for `token=0`, then `token=1`, and so on. When the guess is right, the back-reference
covers one more character and the response weighs less. Lock in that character and move to the next.

A token of 16 hex digits has 16¹⁶ combinations. Guessing it piece by piece, the candidates are 16 times 16:
256.

There's a practical obstacle. The difference is a few **bits**, while on the wire you count **bytes**. The
trick is to repeat each attempt adding zero to seven junk characters, which move the point where you spill into
the next byte. Summing the eight lengths, the difference shows up.

## Lab

Save as `lunghezza.py`:

```python
import secrets
import zlib

ALFABETO = "0123456789abcdef"
SEGRETO = secrets.token_hex(8)


def risposta(cercato):
    """Una pagina che contiene il token e ripete il testo cercato."""
    return (f"<html><form><input name=csrf value=token={SEGRETO}></form>"
            f"<p>Nessun risultato per: {cercato}</p></html>").encode()


def lunghezza_sul_filo(cercato):
    """Comprimere e poi cifrare: chi ascolta vede solo quanti byte passano."""
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9, zlib.Z_FIXED)
    return len(c.compress(risposta(cercato)) + c.flush())


richieste = 0


def punteggio(ipotesi):
    """Somma su otto allineamenti: un bit risparmiato diventa un byte, prima o poi."""
    global richieste
    richieste += 8
    return sum(lunghezza_sul_filo("~" * i + ipotesi) for i in range(8))


noto = "token="
while len(noto) < len("token=") + 16:
    punti = {c: punteggio(noto + c) for c in ALFABETO}
    noto += min(punti, key=punti.get)
print("vero:     ", "token=" + SEGRETO)
print("trovato:  ", noto)
print("richieste:", richieste)
```

Run it with `python3 lunghezza.py`:

```text
vero:      token=4a9341c749680c93
trovato:   token=4a9341c749680c93
richieste: 2048
```

That's 256 guesses times 8 alignments. The `punteggio` function receives only a number: the length. There's no
encryption in the program, because a stream cipher or AES-GCM adds a fixed number of bytes and the comparison
stays the same.

## The fix

TLS compression was removed: TLS 1.3 doesn't have it. HTTP compression is too useful to give up, so you act on
the page instead:

- **Mask the token.** For every response generate a random mask and send `maschera + (token XOR
  maschera)`. The server can put it back together, but the text in the page changes every time and there's
  nothing to approach one character at a time. Django does this with CSRF tokens.
- **Don't compress pages** that contain secrets and also echo text chosen by others.
- **Cookies with `SameSite`.** If the request comes from another site, it arrives without a session and the
  response doesn't contain the secret.

Adding a random length slows the attack down but doesn't stop it: repeat the measurements and the average
starts talking again.

## What is simplified

- **The encoding is fixed.** The `Z_FIXED` option gives every character a code of known length. Normal servers
  adapt it to the text, and that adds noise: you need more requests and some correction.
- **The page is tiny and always the same.** Dates, ads and changing content disturb the measurement.
- **The attacker fires the requests directly.** In BREACH they have the victim's browser make them, from a
  hostile page, while watching the network.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I encrypt first and compress afterwards, is it solved?</summary>
<p>The problem goes away, but so does compression. Well-encrypted text is indistinguishable from random bytes,
and random bytes have no repetitions to exploit. The file would come out as big as before, or a few bytes
bigger.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Neither mechanism has a flaw. The flaw is in the combination: one turns content into length, the other leaves
the length in plain sight.

In the [next chapter]({{< relref "post/rompere-cronometro" >}}) not even the length changes. Time does the
talking.
