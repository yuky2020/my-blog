---
title: "Two identical names that are not equal"
description: "Cyrillic letters that look Latin and invisible characters in code: how Unicode fools the eyes, which checks catch it and which don't."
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
    - homographs
    - Punycode
    - Trojan Source
    - Unicode
image: "cover-en.jpg"
toc: true
links:
  - title: "UTS #39"
    description: "Unicode security mechanisms."
    website: https://www.unicode.org/reports/tr39/
  - title: "Trojan Source"
    description: "The paper and the examples."
    website: https://trojansource.codes/
  - title: "Phishing with Unicode Domains"
    description: "The fake apple.com of 2017."
    website: https://www.xudongz.com/blog/2017/idn-phishing/
---

## The problem: you read both of them

Here are two names: `paypal.com` and `pаypаl.com`. The first is written in Latin letters. In the second, the two
"a"s are **Cyrillic** letters.

With many typefaces the drawing is identical. To a computer they're two different texts, leading to two
different sites. No amount of attention on your part can tell them apart, because on screen there's no
difference.

## One drawing, many numbers

Unicode assigns a number to every character of almost all the world's scripts. The Latin "a" is `U+0061`, the
Cyrillic one `U+0430`. They are different letters, from different alphabets, which for historical reasons are
drawn the same way. They're called **homographs**.

DNS was born for ASCII, so names with other characters are translated into a form that starts with `xn--`,
called **Punycode**. A browser can show either one. In 2017 Xudong Zheng registered a domain made only of
Cyrillic letters that looked like "apple.com", and some popular browsers showed it exactly like that.

```mermaid
flowchart LR
    M["ico:posta Link<br/>in the email"] --> O["ico:utente Eye:<br/>paypal.com"]
    M --> D["ico:globo DNS:<br/>xn--pypl-53dc.com"]
    D --> S["ico:attaccante Scammer's<br/>site"]
    style S fill:#fde2e4,stroke:#e63946
```

## The same trick in code

In 2021 two Cambridge researchers published **Trojan Source**. Unicode contains invisible characters that change
the direction of text, needed to mix Arabic or Hebrew with English. Put in a comment or a string, they reorder
what you see.

The reviewer reads a check followed by a comment. The compiler reads a longer string, which also contains the
fake comment. The review approves one thing and another one gets executed.

## Lab

Save as `sosia.py`. The deceptive characters are written with their code, so the file stays readable:

```python
import unicodedata

vero = "paypal.com"
falso = "p\u0430yp\u0430l.com"

print(vero, falso, "uguali?", vero == falso)
print("nel DNS:", falso.encode("idna").decode())
for c in falso[:3]:
    print(f"  U+{ord(c):04X} {unicodedata.name(c)}")

# Normalisation merges variants, not lookalikes
print("legatura:", unicodedata.normalize("NFKC", "\ufb01le") == "file")
print("sosia:   ", unicodedata.normalize("NFKC", falso) == vero)


def alfabeti(testo):
    return {unicodedata.name(c).split()[0] for c in testo if c.isalpha()}


for nome in (vero, falso, "caffè.it", "\u0430\u0440\u0440\u04cf\u0435.com"):
    print(f"{nome:12} {sorted(alfabeti(nome.rsplit('.', 1)[0]))}")

# Trojan Source: invisible characters that change the order on screen
INVISIBILI = set("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u200b\u200e\u200f")
riga = 'if ruolo != "utente\u202e \u2066# solo amministratori\u2069 \u2066":'
print("sospetti:", [f"col {i} U+{ord(c):04X}" for i, c in enumerate(riga) if c in INVISIBILI])
print("svelata: ", ascii(riga))
```

Run it with `python3 sosia.py`:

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

Three observations:

- **Normalisation isn't enough.** `NFKC` merges the variants of a letter, such as the "ﬁ" ligature. The
  Cyrillic "a" isn't a variant of the Latin one, and stays where it is.
- **Looking for mixed alphabets half works.** It finds the fake PayPal, and leaves "caffè" alone. But the fake
  "apple" is entirely Cyrillic, so the check has nothing to report.
- **The `ascii()` function reveals everything.** When a piece of text behaves strangely, it's the first command
  to try.

## The fix

**For usernames and identifiers**, the simplest way is to accept a single alphabet. If you need several
languages, the Unicode document UTS #39 defines the *skeleton*: every character is replaced by its visual
representative, and two names with the same result are considered lookalikes.

**For links**, the best defence is not to rely on your eyes. A password manager and a FIDO2 key compare the
real domain, and on the lookalike site they simply offer nothing. That's the subject of
[phishing-resistant MFA]({{< relref "post/mfa-resistente-al-phishing" >}}).

**For code**, a check in the pipeline that rejects direction characters is enough. This command looks for them
in the files of a Git repository:

```bash
git grep -nP '[\x{202A}-\x{202E}\x{2066}-\x{2069}]'
```

## What is simplified

- **The alphabet is derived from the character name**, because Python doesn't expose Unicode's *Script*
  property. A serious check needs the official tables.
- **Japanese legitimately mixes several scripts.** A strict "one alphabet only" rule would block it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why not just ban non-ASCII characters?</summary>
<p>In an internal identifier it's a reasonable choice. In a person's name or in a domain it means telling much
of the world that their language isn't allowed. And it doesn't solve everything: even in ASCII,
<code>rn</code> looks like <code>m</code> and the lowercase <code>l</code> looks like the uppercase
<code>I</code>.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

All the checks in the series worked, and all of them were looking at the wrong thing: the distribution instead
of the predictability, the valid signature instead of the repeated number, the drawing instead of the
character.

The useful question to take away is just one: **what is the attacker seeing that I don't consider
information?** The full list is on the
[series page]({{< relref "post/rompere-per-capire-la-serie" >}}).
