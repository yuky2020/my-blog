---
title: "Download a file and run it as administrator"
description: "It describes both an attack and an automatic update. The three checks that tell them apart, and why you need three."
slug: "opensase-aggiornamento"
date: 2026-12-23T20:19:00+01:00
lastmod: 2026-12-23T20:19:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Supply chain
    - Sigstore
    - Python
keywords:
    - "aggiornamento sicuro"
    - "Sigstore"
    - "cosign keyless"
    - "downgrade attack"
image: "cover-en.jpg"
toc: true
links:
  - title: "ADR-0043 di OpenSASE"
    description: "Client updates."
    website: https://yuky2020.github.io/opensase/adr/0043-client-updates/
---

## The problem: the most dangerous command there is

"Download a file from the Internet and run it with the highest privileges." Put like that, it describes an attack. It is
also, word for word, what an automatic update does.

On Windows the OpenSASE service runs with elevated privileges and can update itself. If someone manages to
make it install the wrong file, they don't take over one computer: they take over **every one in the company**, using the
tool that was supposed to protect them.

The alternative, not updating, is worse. Fixed flaws that are never installed are still flaws.

## First check: is the file intact?

Next to every version there is a list of digests. You download the file, compute the digest, compare.

It protects against broken downloads. Against an attacker it's of little use: whoever can replace the file can replace
the list too, which lives in the same place.

## Second check: who says so?

So the list has to be **signed**. Usually that means a private key kept by someone, which sooner or later
ends up on a laptop, in a backup, in a chat.

OpenSASE takes another route, *keyless*: no key to keep. The signature proves that the list was
produced by **that release process**, in **that repository**, for **that version**. The platform that ran
the build certifies it, and the signature ends up in a public log that anyone can
check.

```mermaid
flowchart LR
    G["ico:ingranaggi Release process"] -- "signs with its identity" --> S["ico:documento Digest list"]
    S --> W{"Windows service"}
    M["ico:pacchetto Program"] --> W
    W -- "right signature, digest<br/>and version" --> I["ico:ok Install"]
    W -- "something doesn't add up" --> N["ico:stop Reject"]
    style W fill:#fde2e4,stroke:#e63946
```

The detail that matters is *that version*. The expected identity contains the number: to install 1.2.0 you need
the signature of release 1.2.0, not just any signature from the project.

## Third check: is it really newer?

One elegant trick remains. The attacker forges nothing: they offer an **old, authentic** version, with
a known flaw. The signature is valid, so is the digest.

It's called a *downgrade*. The defence is one line: if the offered version isn't newer than the installed one, you
reject it. And anyone trying to pass off 1.0.0 as 1.2.0 runs into the previous check, because the signed identity
carries the real number.

## When to do it

An update restarts the service. Doing it during a meeting is the best way to get yourself disabled. By
default it's off: the user sees a non-blocking notice, once per version. The administrator can set a
night window.

During installation the [kill switch]({{< relref "post/opensase-kill-switch" >}}) stays active. The computer
never goes out unprotected, not even for that minute.

On Linux and Android the program just warns and that's it. On Linux updates are the package manager's job, and
bypassing it would create more problems than it solves.

## What it doesn't cover

- **A compromised repository.** If someone manages to publish a version from the real process, the signature is
  authentic. The public log lets you notice, not prevent it.
- **The Windows signature.** The installer doesn't yet have the commercial signature Windows expects, so on the
  first manual install a warning may appear.
- **The first download.** All this applies to updates. The first time it's up to you to
  [verify the file](https://yuky2020.github.io/opensase/kb/verify-a-download/).

## Lab

The three checks and four attacks. The signer's identity is a plain string: the real cryptographic verification
is done by a library. Save it as `aggiorna.py`:

```python
import hashlib

RADICE = "https://github.com/yuky2020/opensase/.github/workflows/release.yml@refs/tags/v"


def numeri(v):
    return tuple(int(p) for p in v.split("."))


def aggiorna(attuale, nuova, rilascio):
    """rilascio: file, elenco di impronte, identità che ha firmato l'elenco."""
    if numeri(nuova) <= numeri(attuale):
        return "rifiutato: non è più recente"
    if rilascio["firmato_da"] != RADICE + nuova:
        return "rifiutato: firma di qualcun altro"
    attesa = rilascio["impronte"].get(f"opensase-{nuova}-x64.msi")
    if hashlib.sha256(rilascio["file"]).hexdigest() != attesa:
        return "rifiutato: il file non corrisponde"
    return "installato"


def rilascio(v, contenuto, firmato_da=None):
    impronta = hashlib.sha256(contenuto).hexdigest()
    return {"file": contenuto, "impronte": {f"opensase-{v}-x64.msi": impronta},
            "firmato_da": firmato_da or RADICE + v}


buono = rilascio("1.2.0", b"programma vero")
print("aggiornamento onesto:   ", aggiorna("1.1.0", "1.2.0", buono))

scambiato = dict(buono, file=b"programma del ladro")
print("solo il file cambiato:  ", aggiorna("1.1.0", "1.2.0", scambiato))

altro = "https://github.com/ladro/copia/.github/workflows/release.yml@refs/tags/v1.2.0"
rifatto = rilascio("1.2.0", b"programma del ladro", altro)
print("file e impronte rifatti:", aggiorna("1.1.0", "1.2.0", rifatto))

vecchio = rilascio("1.0.0", b"programma vero, con un difetto noto")
print("vecchia versione vera:  ", aggiorna("1.1.0", "1.0.0", vecchio))
finta = dict(vecchio, impronte={"opensase-1.2.0-x64.msi":
                                hashlib.sha256(vecchio["file"]).hexdigest()})
print("vecchia, detta 1.2.0:   ", aggiorna("1.1.0", "1.2.0", finta))
```

Run it with `python3 aggiorna.py`:

```text
aggiornamento onesto:    installato
solo il file cambiato:   rifiutato: il file non corrisponde
file e impronte rifatti: rifiutato: firma di qualcun altro
vecchia versione vera:   rifiutato: non è più recente
vecchia, detta 1.2.0:    rifiutato: firma di qualcun altro
```

Each attack is stopped by a different check. Try removing one: there is always another that is *not*
enough to replace it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not just rely on HTTPS?</summary>
<p>HTTPS guarantees you're talking to the right server. It says nothing about what that server holds. If
someone replaces the file on the server, or if the company uses an internal mirror, HTTPS delivers the wrong file
flawlessly. The signature follows the file wherever it is.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Three questions, one for each way of cheating: is it intact, does it come from who it says, is it newer. None is hard.
The hard part is remembering that you need all three.

That closes the second round of *Inside OpenSASE*. We started from a misspelled word and ended up
with a program that replaces itself. The thread is always the same: who decides, with what
information, and what happens when it's missing.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
