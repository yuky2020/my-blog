---
title: "Password hashing: slowness as a virtue"
description: "Passwords are not encrypted and not hashed with SHA-256: they are protected with algorithms built to be slow and memory-hungry. Salt against rainbow tables, adjustable cost against hardware, and why Argon2 is today's choice. The mistakes that empty a database in an afternoon."
slug: "password-hashing-argon2"
date: 2026-09-01T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - Password
    - Argon2
keywords:
    - password hashing
    - Argon2
    - bcrypt
    - salt
    - rainbow table
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP Password Storage Cheat Sheet"
    description: "Practical recommendations for storing passwords."
    website: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
  - title: "Argon2 — RFC 9106"
    description: "The standard for the password hashing algorithm that won the PHC."
    website: https://www.rfc-editor.org/rfc/rfc9106
---

## Why it matters

We have seen that a [cryptographic hash]({{< relref "post/hashing-e-integrita" >}}) is designed to
be *fast*. For passwords that is the wrong property: speed works for the attacker.
Storing passwords is the use case almost everyone gets wrong, and the mistake does not show until a
database leaks. Then you find out in an afternoon whether they were really protected or only
looked that way. Passwords call for the opposite approach to the rest of cryptography:
slowness as a virtue.

## What NOT to do

```text {hl_lines=[2,3,4]}
Plaintext password          → obvious disaster
Encrypted (reversible)      → the key is right there; one theft exposes them all
SHA-256(password)           → billions of guesses/second: dictionary exhausted in minutes
SHA-256(password) without salt → two users with the same password have the same hash
```

The key point: when a hash database leaks, the attacker does not "decrypt", they *guess*. They try
billions of candidates (common passwords, dictionaries, brute force) and compare hashes. Their limit is
*speed*. A fast hash like SHA-256 hands them billions of guesses per second.

## Salt: against precomputation

A **salt** is a random value, unique to each password, stored next to the hash (it is not
secret). You hash `salt + password`. Two effects:

```mermaid
flowchart TD
    A[No salt] --> A1[Same password<br/>→ same hash] --> A2[Rainbow table:<br/>precomputed hashes<br/>reusable against everyone]
    B[With unique salt] --> B1[Same password<br/>→ DIFFERENT hashes] --> B2[Precomputation useless:<br/>each hash must be attacked<br/>individually]
    style A2 fill:#fde2e4,stroke:#e63946
    style B2 fill:#e8f0fe,stroke:#4361ee
```

The salt makes **rainbow tables** (tables of precomputed hashes) useless and stops you from seeing which
users share the same password. But it does not slow down guessing: that needs something else.

## Adjustable cost

Password hashing algorithms are *deliberately slow and expensive*, with a **cost** parameter
you can raise as hardware improves:

- **bcrypt**: slow, with a cost factor (work factor). Proven over decades. Careful: it only considers the
  first 72 bytes of the password.
- **scrypt**: slow *and* **memory**-hungry (memory-hard), to neutralise GPUs.
- **Argon2**: winner of the Password Hashing Competition, tunable in time, memory and
  parallelism. The **Argon2id** variant is today's recommendation.

The idea of *memory-hardness* is crucial: GPUs and ASICs have tons of cores but little memory per
core. An algorithm that requires, say, 64 MB for every attempt cancels out the advantage of parallel
hardware, which is the attacker's main weapon.

## Tuning it well

```text {hl_lines=[2]}
Goal: a single hash takes ~0.1–0.5s and uses tens of MB of RAM
  → for you (one login) it is unnoticeable
  → for the attacker (billions of guesses) it is prohibitive in time AND in hardware cost
Revisit the parameters periodically: hardware improves, the cost has to go up.
```

As a starting point, OWASP recommends at least 19 MiB of memory, 2 iterations and parallelism 1 for Argon2id.

The parameter should be chosen based on *your* infrastructure: high enough to hurt the attacker,
low enough not to slow down legitimate logins or expose you to a DoS. And it needs revisiting over time.

## The full picture

Robust password hashing = **Argon2id** (or bcrypt if Argon2 is not available) + **unique salt** per
user (handled automatically by the library) + **cost tuned** and revisited. And, upstream, reduce the
value of the target: MFA, [well-managed secrets]({{< relref "post/gestione-dei-segreti" >}}), and where
possible move to passwordless mechanisms. A database with well-tuned Argon2id passwords, if
it leaks, costs the attacker far more than most accounts are worth.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the salt is stored in plaintext next to the hash, what is it for? The attacker who steals the database has the salts too.</summary>
<p>It is true that the attacker gets the salts along with the hashes, and this confuses many people, but the salt was
never meant to be secret, and understanding what it is really for explains why it works even though it is
public. The salt defends against a specific attack: <em>precomputation</em> and <em>sharing the work
across several passwords</em>. Without salt, an attacker can do the work once and reuse it against
everyone: they build a gigantic table (rainbow table) in advance that maps common passwords to their
hashes, and then, when they steal a database, they simply compare the stolen hashes with the ready-made table.
No new computation, instant answers for millions of accounts. Worse, if two users have the same
password they have the same hash, so cracking one cracks them all together, and you immediately see who shares
the password. A unique salt per user destroys both shortcuts. Since every password is hashed
with a different salt, the precomputed table becomes useless: there would have to be a separate rainbow table
<em>for every possible salt</em>, meaning billions of tables, which is infeasible. Precomputation
collapses. And two users with the same password now have different hashes, so the attacker has to attack
each account <em>individually</em>, from scratch, without reusing anything. Note what the salt does and does not
do: it does not slow down the attempt on a <em>single</em> hash (that is the job of the adjustable cost of
Argon2/bcrypt), but it stops the attacker from amortising the effort over many passwords or paying for it
before the theft. The fact that it is public does not weaken it, because its strength does not lie in
secrecy but in being <em>unique and different for each one</em>: it forces the adversary to do fresh,
separate work for every password, instead of a single job reusable for all of them. Salt and cost
work on orthogonal axes (the salt removes horizontal shortcuts, across passwords; the cost makes
each individual vertical attempt expensive), and it is the combination of the two that makes a stolen database
unprofitable to attack.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Passwords are protected with slow, memory-hard algorithms (Argon2id today), with a unique salt per
user and a cost that is tuned and revisited over time: never plaintext, never encrypted, never with a fast hash.
So far the whole series has used *shared keys*: the same key to encrypt and decrypt, to
generate and verify. But how do two parties who have never met come to share a key?
That is the problem asymmetric cryptography solves, next chapter.
