---
title: "Looking for an IBAN inside a PDF"
description: "The text in a PDF is not text: it is compressed, split and sometimes written in an alphabet of its own. How OpenSASE DLP puts it back together, and avoids having a file blow up in its hands."
slug: "opensase-dlp-pdf"
date: 2026-12-23T13:13:00+01:00
lastmod: 2026-12-23T13:13:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - DLP
    - Data Protection
    - Python
keywords:
    - DLP PDF
    - data loss prevention
    - IBAN mod 97
    - zip bomb
    - exact data match
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0021"
    description: "Reading inside documents and archives."
    website: https://yuky2020.github.io/opensase/adr/0021-dlp-documents-downloads/
  - title: "OpenSASE ADR-0026"
    description: "PDF structure: fonts and images."
    website: https://yuky2020.github.io/opensase/adr/0026-pdf-structure-cid-images/
  - title: "OpenSASE ADR-0029"
    description: "Recognising specific data without keeping it."
    website: https://yuky2020.github.io/opensase/adr/0029-dlp-exact-data-match/
---

## The problem: grep finds nothing

A company wants to stop lists of IBANs ending up on a file-sharing site. The job is called **DLP**, *data
loss prevention*. When inspection is on, the Edge sees the file on its way out. Just look for the IBANs.

The first attempt searched the bytes sent, and it worked with a web form or a text file. Then someone attaches
a PDF, the IBAN is perfectly visible on screen, and the search finds nothing.

A PDF does not contain the text it shows. It contains the **instructions for drawing it**.

## First layer: it is compressed

The content of a page is almost always compressed with the same algorithm as ZIP files. The same goes for
Office documents, which *are* ZIP archives full of XML.

So you open it. But what kind of file is it? The sender picks the name and the declared type, and renaming
`.docx` to `.txt` is the oldest trick in the world. OpenSASE looks at the first bytes of the content, which
do not lie as easily.

## Second layer: it is split

With the page decompressed, you read something like this:

```text
BT /F1 12 Tf [(IT60X0542)-20(81110100)15(0000123456)] TJ ET
```

The IBAN is there, but in three pieces. The numbers in between nudge the letters slightly, to adjust the
spacing. On screen it is one continuous line, in the file it is not. You have to reassemble the strings of
the same block.

With spreadsheets the opposite holds: if you strip the XML tags without putting anything in their place, two
neighbouring cells get glued together and a card number that does not exist is born. There you need a space.

## Third layer: it is another alphabet

Many programs embed only the characters used and renumber them. The file does not say "IT60", but something
like `<0012001F000A0004>`: drawing number 18, then 31, and so on.

Luckily, the translation is often attached. It is there to make copy and paste work, and it is called
`ToUnicode`. OpenSASE follows the page instructions, keeps track of the font in use and translates with its
table.

If the table is missing, the text cannot be reconstructed. And a scan is an image: for that you need OCR.

## The file that fights back

So far the file was innocent. But a component that opens anything it is sent is a target. 48 compressed
kilobytes are enough to get 50 million zeros, and an archive can contain another one, which contains another.

So everything has a limit: 32 MiB extracted in total, three levels of nesting, a thousand entries per
archive. The size *declared* by the archive is not believed, because the attacker writes it. Reading stops
when the budget is used up.

Then comes the real decision: **what to do with a file that could not be read completely?** A password-protected
archive, an unknown format, a limit reached. Letting it through means a password-protected ZIP is enough to
get around the control. Blocking it also stops legitimate files.

There is no right answer for everyone. Extraction marks the content as *incomplete*, and the administrator
chooses with `blockUnscanned`. What matters is that the case has a name, instead of vanishing among the "I
found nothing".

## Fewer false alarms

A sequence that *looks like* an IBAN is not enough. Product codes and order numbers often look like one.

IBANs, however, have a check code. You move the first four characters to the end, turn letters into numbers,
and the remainder of the division by 97 must be 1. A single wrong digit breaks the sum, and a random sequence
gets through about once in a hundred. There is a similar check for credit cards.

## Looking for your own data without keeping it

There is a harder request: "block *our* customers, not any IBAN". To recognise them you have to know them,
and copying the customer list onto every Edge would be an excellent way to lose it.

OpenSASE keeps only fingerprints. Each value goes through an HMAC with a random key, and the original content
is thrown away. The Edge computes the same fingerprints on outgoing text and compares. For documents, the
fingerprints are of groups of eight consecutive words: they recognise a paragraph pasted elsewhere, even with
a different layout.

It is not magic. Whoever gets the fingerprints *and* the key can try values at random, and a short number is
guessed quickly.

## What it does not cover

- **Someone who really wants to get data out.** A photo of the screen, text rewritten in other words, an
  encrypted file with a harmless name. DLP stops mistakes and carelessness, which are the majority. It does
  not stop a spy.
- **PDFs without a character table**, and scans if OCR is not configured.
- **A known defect.** Font names are looked up across the whole document and not page by page: if two pages
  use the same name for different fonts, the text of one can come out unreadable.
- **Uninspected traffic.** Without decrypting TLS, the Edge does not see the file.

## Lab

The lab builds a PDF fragment with an example IBAN and tries the three ways of searching for it. Save it as
`iban.py`:

```python
import re
import zlib


def iban_valido(s):
    """Mod 97: sposta i primi 4 caratteri in fondo, A=10 ... Z=35."""
    giro = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in giro)) % 97 == 1


def cerca(testo):
    trovati = re.findall(r"\bIT\d{2}[A-Z]\d{10}[0-9A-Z]{12}\b", testo.replace(" ", ""))
    return [t for t in trovati if iban_valido(t)]


# The text of a page: the IBAN is split to adjust the spacing between letters
pagina = b"BT /F1 12 Tf [(IT60X0542)-20(81110100)15(0000123456)] TJ ET"
pdf = b"%PDF-1.7\n1 0 obj << /Filter /FlateDecode >>\nstream\n" + zlib.compress(pagina) + b"\nendstream endobj"

# 1. Search the bytes of the file
print("nei byte:        ", cerca(pdf.decode("latin-1")))

# 2. Decompress and search
flusso = re.search(rb"stream\n(.*)\nendstream", pdf, re.S)[1]
testo = zlib.decompress(flusso).decode("latin-1")
print("decompresso:     ", cerca(testo))

# 3. Reassemble the strings of the same TJ block
ricomposto = " ".join("".join(re.findall(r"\((.*?)\)", blocco))
                      for blocco in re.findall(r"\[(.*?)\]\s*TJ", testo))
print("ricomposto:      ", cerca(ricomposto))

# 4. The check code avoids false alarms
print("una cifra diversa:", cerca(ricomposto.replace("3456", "3457")))

# 5. A small file can become huge
bomba = zlib.compress(b"0" * 50_000_000)
d = zlib.decompressobj()
letti = len(d.decompress(bomba, 4 * 1024 * 1024))
print(f"bomba: {len(bomba)} byte, letti {letti} e poi stop")
```

Run it with `python3 iban.py`:

```text
nei byte:         []
decompresso:      []
ricomposto:       ['IT60X0542811101000000123456']
una cifra diversa: []
bomba: 48615 byte, letti 4194304 e poi stop
```

Searching the raw bytes (`nei byte`) and the decompressed text (`decompresso`) finds nothing. The reassembled
text (`ricomposto`) finds the IBAN, one different digit (`una cifra diversa`) finds nothing, and the bomb is
read only up to 4194304 bytes.

The first two attempts find nothing, and yet the IBAN is there. They do not even give an error: a DLP that
cannot read a format looks, from outside, identical to a DLP that found nothing.

The last line shows the defence against bombs. The second argument of `decompress` is the maximum number of
bytes to produce. Without it, the program would trust the file.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why not use a ready-made PDF library?</summary>
<p>Full libraries do much more: they render, run forms, handle dozens of image formats. Each of these features
is code that receives bytes from strangers, inside the component that sees everyone's traffic. Here only the
text is needed. A small reader gets some odd PDFs wrong, but it can be read in full and fuzzed. It is a
trade-off, and the price is in the list above.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Recognising the IBAN is one line of code. The work is getting there: recognising the format, opening it
without getting hurt, reassembling the text and admitting when you did not manage it.

Some pages, though, are better never delivered to the device at all. In the [next chapter]({{< relref "post/opensase-browser-isolato" >}}) the browser runs
somewhere else, and the user only gets a video. The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
