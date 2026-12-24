---
title: "The antivirus that said \"clean\""
description: "The most recognisable test file in the world went straight through. The engine worked: it was looking at the envelope instead of the letter."
slug: "opensase-antivirus-busta"
date: 2026-12-23T20:04:00+01:00
lastmod: 2026-12-23T20:04:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Malware
    - ClamAV
    - Python
keywords:
    - "scansione antivirus"
    - "multipart form-data"
    - "ClamAV"
    - "EICAR"
image: "cover-en.jpg"
toc: true
links:
  - title: "ADR-0020 di OpenSASE"
    description: "Antivirus scanning on the Edge."
    website: https://yuky2020.github.io/opensase/adr/0020-malware-scanning/
---

## The problem: the easiest test in the world, failed

To test an antivirus there is a purpose-made file: it's called EICAR, it's harmless, and every engine recognises it.
If they don't find it, something is wrong.

In OpenSASE's security test that file was uploaded to a website through the Edge, with scanning
on. The engine was ClamAV, running and up to date. Answer: **clean**.

The same file, sent on its own and not inside a form, was recognised.

## What actually travels

When a web form uploads a file, it doesn't send the file. It sends an **envelope** that can hold many of them,
along with the form fields:

```text
------modulo42
Content-Disposition: form-data; name="nota"

fattura di dicembre
------modulo42
Content-Disposition: form-data; name="f"; filename="fattura.pdf"

...qui comincia il file vero...
------modulo42--
```

Many antivirus signatures say: "the file **starts** with these bytes". It makes sense, because it makes the search fast
and precise. But the Edge was handing the engine the whole envelope, and the envelope starts with dashes. The signature was
right, the file was there, and the comparison started from the wrong place.

```mermaid
flowchart LR
    U["ico:portatile Web form"] --> B["ico:posta Multipart envelope"]
    B -- "whole envelope" --> S1["ico:lente Engine"]
    B -- "each file on its own" --> S2["ico:lente Engine"]
    S1 --> P["ico:ok clean"]
    S2 --> T["ico:allarme found"]
    style T fill:#fde2e4,stroke:#e63946
```

The fix is to open the envelope and scan **each part on its own**. The whole envelope is still
checked too, because a file can be deliberately crafted to look like a broken envelope.

## What to scan, and what not to

To scan a download you need all of it. Until the last byte has arrived, the user waits. With
a web page that would be unbearable, with a video impossible.

So you choose. Archives, programs and documents are held and checked. Pages, images, audio and
video pass without stopping. And there's a limit: up to 20 MiB it scans, beyond that it doesn't.

That leaves the question that comes back throughout the series: what to do with what you *couldn't* check? File
too big, engine off, download arriving in pieces. The administrator chooses with `blockUnscanned`. If it's
off, the file passes. If it's on, an engine failure stops all transfers. Neither is
free, and it's right that the choice is written down.

## The engine stays outside

An antivirus is a program that opens hostile files all day long, in hundreds of formats. It's the most
likely place to find a serious bug.

That's why it doesn't run inside the Edge. It is a separate process, in a separate container, and it receives the bytes over a
network connection. If a file manages to take control of it, it finds itself in an almost empty room, without
other people's traffic.

And caution applies on the way back too. The engine replies with the name of the threat, and that name ends up in the
log and on the block page. If the engine were compromised, it could reply with HTML code.
The Edge keeps only letters, digits and a few symbols, up to 128 characters.

## What it doesn't cover

- **New threats.** Signatures recognise what has already been seen. A program written yesterday to hit
  a single company gets through.
- **Password-protected archives.** The engine can't open them, and by default considers them clean. You can
  ask ClamAV to flag them.
- **Encrypted traffic that isn't inspected.** Without opening TLS there is no file to look at.

## Lab

A fake engine, with a made-up signature, and a real form. Save it as `busta.py`:

```python
import re
from email.parser import BytesParser

# A made-up signature: recognises the file only if it starts like this
FIRMA = b"FINTO-MALWARE-1"


def scansiona(dati):
    return "TROVATO" if dati.startswith(FIRMA) else "pulito"


def parti(tipo, corpo):
    """Divide un invio multipart nei file che contiene."""
    testa = b"Content-Type: " + tipo.encode() + b"\r\n\r\n"
    messaggio = BytesParser().parsebytes(testa + corpo)
    return [p.get_payload(decode=True) for p in messaggio.walk()
            if not p.is_multipart()]


file = FIRMA + b" ...il resto del programma..."
confine = "----modulo42"
corpo = (f"--{confine}\r\n"
         'Content-Disposition: form-data; name="nota"\r\n\r\n'
         "fattura di dicembre\r\n"
         f"--{confine}\r\n"
         'Content-Disposition: form-data; name="f"; filename="fattura.pdf"\r\n'
         "Content-Type: application/pdf\r\n\r\n").encode()
corpo += file + f"\r\n--{confine}--\r\n".encode()
tipo = f'multipart/form-data; boundary="{confine}"'

print("file inviato da solo:   ", scansiona(file))
print("corpo del modulo intero:", scansiona(corpo))
print("   inizia con:", corpo[:24])
for i, parte in enumerate(parti(tipo, corpo), 1):
    print(f"parte {i} da sola:        ", scansiona(parte))


# The scanner's answer ends up on a page: it is input too
def nome_pulito(risposta):
    return re.sub(r"[^A-Za-z0-9._:-]", "", risposta)[:128]


print("nome ripulito:", nome_pulito("Finto.Virus<script>alert(1)</script>"))
```

Run it with `python3 busta.py`:

```text
file inviato da solo:    TROVATO
corpo del modulo intero: pulito
   inizia con: b'------modulo42\r\nContent-'
parte 1 da sola:         pulito
parte 2 da sola:         TROVATO
nome ripulito: Finto.Virusscriptalert1script
```

"Clean" is the exact answer to the wrong question. The engine didn't make a mistake: nobody showed it the
file.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why use a made-up signature and not the EICAR file?</summary>
<p>Because many antivirus products would block this page, or the script you just saved. EICAR is made to set off
alarms, and it would do so on the reader's computer too. To understand the bug any string
will do, as long as it is searched for at the start.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A component can work perfectly and the system still be blind, because the mistake is at the point where
the two hand data to each other. You only find it by testing from start to finish, with a file that *must* be
blocked.

But not everything dangerous is a file. An attack can fit in a few bytes of any connection.
In the [next chapter]({{< relref "post/opensase-ips-coda" >}}) we try to recognise it on the fly, and discover that the plan on paper can't be built.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
