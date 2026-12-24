---
title: "Reading an encrypted cookie by asking only yes or no"
description: "A server that distinguishes valid padding from wrong padding lets you decrypt a CBC message without the key. The lab reads a whole cookie."
slug: "rompere-padding-oracle"
date: 2026-12-23T18:30:00+01:00
lastmod: 2026-12-23T18:30:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
    - TLS
keywords:
    - padding oracle
    - CBC
    - POODLE
    - authenticated encryption
image: "cover-en.jpg"
toc: true
links:
  - title: "This POODLE Bites"
    description: "The 2014 attack on SSL 3.0."
    website: https://www.openssl.org/~bodo/ssl-poodle.pdf
  - title: "RFC 7366"
    description: "Encrypt then authenticate, in TLS."
    website: https://www.rfc-editor.org/rfc/rfc7366
---

## The problem: an error message that is too honest

A site keeps session data in an encrypted cookie. The key is 256 bits long and lives only on the server. If
the cookie is damaged, the server answers "invalid padding". Otherwise it carries on.

That difference is enough to read the whole cookie, without the key. The attack is called a **padding oracle**,
it was described by Serge Vaudenay in 2002, and it came back in 2014 under the name POODLE.

## Two details of CBC mode

**Padding.** A block cipher works on 16 bytes at a time. If the text ends early, it's filled up with bytes that
say how many are missing: `01`, or `02 02`, or `03 03 03`. After decryption the server checks that the tail
looks like that.

**The XOR.** In CBC every decrypted block is XORed with the *previous* ciphertext block:

```text
plaintext = decrypt(block) XOR previous_block
```

The previous block travels in the cookie, so the attacker can change it. If they flip one bit, exactly the same
bit of the plaintext changes. They don't know what it says, but they can move it around.

## The game of 256 questions

The attacker takes a block and puts a made-up block in front of it. They try all 256 values of the last byte.
For one of them the plaintext will end in `01`, and the server will say the padding is correct.

```mermaid
sequenceDiagram
    participant A as Attacker
    participant S as Server
    A->>S: last byte = 00
    S-->>A: invalid padding
    A->>S: last byte = 01
    S-->>A: invalid padding
    Note over A,S: ...more attempts...
    A->>S: last byte = 9c
    S-->>A: valid
    Note over A: 9c XOR 01 = byte before the XOR
```

At that point they know that `decifra(blocco) XOR 9c` gives `01`, and get the decrypted value. XORing with the
*real* previous block yields the plaintext. Then they aim for `02 02` for the second-to-last byte, and work
their way back to the first.

Without this handle, a block would have 2¹²⁸ possibilities. This way at most 256 per byte are enough.

## Lab

Save as `padding.py`:

```python
import hashlib
import hmac
import secrets

B = 16
CHIAVE = secrets.token_bytes(32)


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def giro(i, meta):
    return hmac.digest(CHIAVE, bytes([i]) + meta, "sha256")[:8]


def cifra_blocco(b):
    s, d = b[:8], b[8:]
    for i in range(8):
        s, d = d, xor(s, giro(i, d))
    return s + d


def decifra_blocco(b):
    s, d = b[:8], b[8:]
    for i in reversed(range(8)):
        s, d = xor(d, giro(i, s)), s
    return s + d


def cifra(testo):
    n = B - len(testo) % B
    testo += bytes([n]) * n
    out = [secrets.token_bytes(B)]
    for i in range(0, len(testo), B):
        out.append(cifra_blocco(xor(testo[i:i + B], out[-1])))
    return b"".join(out)


domande = 0


def server(cookie):
    """Dice solo se il riempimento è corretto. Non mostra mai il testo."""
    global domande
    domande += 1
    blocchi = [cookie[i:i + B] for i in range(0, len(cookie), B)]
    ultimo = xor(decifra_blocco(blocchi[-1]), blocchi[-2])
    n = ultimo[-1]
    return 1 <= n <= B and ultimo.endswith(bytes([n]) * n)


def attacca_blocco(precedente, blocco):
    interno = bytearray(B)  # the decrypted block, before the XOR
    for pos in reversed(range(B)):
        n = B - pos  # the padding we want to get
        falso = bytearray(secrets.token_bytes(B))
        for j in range(pos + 1, B):
            falso[j] = interno[j] ^ n
        for prova in range(256):
            falso[pos] = prova
            if not server(bytes(falso) + blocco):
                continue
            if pos:  # is it really n, or a lucky case?
                falso[pos - 1] ^= 1
                if not server(bytes(falso) + blocco):
                    continue
            interno[pos] = prova ^ n
            break
    return xor(interno, precedente)


cookie = cifra("utente=giulia; ruolo=ospite; pin=4417".encode())
pezzi = [cookie[i:i + B] for i in range(0, len(cookie), B)]
chiaro = b"".join(attacca_blocco(a, b) for a, b in zip(pezzi, pezzi[1:]))
print("cookie:  ", cookie.hex()[:48] + "...")
print("trovato: ", chiaro[:-chiaro[-1]].decode())
print("domande: ", domande, f"({domande / len(chiaro):.0f} per byte)")
```

Run it with `python3 padding.py`:

```text
cookie:   a699eb0e90a2d8e78afa842c4bf6b895019913aad3c6ff06...
trovato:  utente=giulia; ruolo=ospite; pin=4417
domande:  6583 (137 per byte)
```

On average 128 attempts per byte, plus a few checks. The whole cookie costs a few thousand requests, a number
a web server receives in a few minutes without noticing.

The `attacca_blocco` function never uses `CHIAVE` and knows nothing about the cipher. With AES in its place not
a line would change.

## The fix

Hiding the error message isn't enough. If the server takes a different time in the two cases, the yes or no
answer is still there.

The solution is to **never decrypt data that someone has modified**. Authenticated encryption, such as AES-GCM
or ChaCha20-Poly1305, checks an integrity code first. The made-up block is rejected immediately, and always in
the same way. TLS 1.3 only allows ciphers of this kind. How it works is in
[Symmetric encryption and AEAD]({{< relref "post/cifratura-simmetrica-e-aead" >}}).

If you're forced to use CBC, order matters: encrypt first, then compute the code over the ciphertext, and
verify it before anything else.

## What is simplified

- **The cipher is home-made**, a small Feistel network built with HMAC. It avoids installing libraries. Don't
  use it anywhere else.
- **The server always answers, explicitly.** In reality the yes or no is deduced from an HTTP code, a redirect
  or the response time.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why does the program do a second check when the server answers "valid"?</summary>
<p>Looking for <code>01</code> you can end up by chance on <code>02 02</code>, which is valid too. The program
changes the second-to-last byte and asks again. If the tail really was <code>01</code>, the second-to-last byte
doesn't matter and the answer stays "valid". If it was <code>02 02</code>, the padding breaks and the attempt
is discarded.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

The cipher held. What gave the text away was a courtesy check, made before knowing whether the data was
authentic.

In the [next chapter]({{< relref "post/rompere-compressione" >}}) the server doesn't even answer yes or no.
The attacker only looks at how many bytes go by.
