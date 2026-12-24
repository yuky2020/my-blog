---
title: "Five attempts, two hundred answers: the race against lockout"
description: "After five wrong passwords the account locks. Unless they all arrive at once. A real race condition in OpenSASE, the fix, and limits that become weapons."
slug: "opensase-corsa-lockout"
date: 2026-12-23T13:23:00+01:00
lastmod: 2026-12-23T13:23:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Authentication
    - MFA
    - Python
keywords:
    - race condition
    - account lockout
    - TOCTOU
    - brute force parallelo
    - rate limiting
image: "cover-en.jpg"
toc: true
links:
  - title: "The fix"
    description: "Pull request number 167, with the parallel tests."
    website: https://github.com/yuky2020/opensase/pull/167
  - title: "OpenSASE ADR-0061"
    description: "Local users: passwords, codes and lockouts."
    website: https://yuky2020.github.io/opensase/adr/0061-local-users/
  - title: "CWE-367"
    description: "Time-of-check time-of-use, the family this bug belongs to."
    website: https://cwe.mitre.org/data/definitions/367.html
---

## The problem: a rule everyone can write

If you have no identity provider you can create users directly in OpenSASE, with a password and a six-digit
code from the phone. Six digits are a million combinations: not many, if you can try forever.

So there is a lockout. After five errors in a row the account stops for fifteen minutes. The code, in words:

1. is the account locked? If so, refuse;
2. check password and code;
3. if they are wrong, add one to the counter. At five, lock.

It is correct, it passes the tests and it looks obvious. It has a hole as big as step 2.

## All in at once

Step 2 is **slow on purpose**. A password is protected with a
[costly hash]({{< relref "post/password-hashing-argon2" >}}), here 600,000 rounds of PBKDF2, so that whoever
steals the database struggles to guess it. That delay is a defence.

Now an attacker sends two hundred attempts at the same instant:

```mermaid
sequenceDiagram
    participant A as Attempt 1
    participant B as Attempts 2-200
    participant C as Counter
    A->>C: locked? no (0 errors)
    B->>C: locked? no (0 errors)
    Note over A,B: all computing the hash
    A->>C: error, +1
    B->>C: error, +199
    Note over C: now it locks, too late
```

They all read the counter while it is still zero. The lock trips, but the two hundred answers have already
gone out. The slow defence widened exactly the window the attack needed.

This pattern has a name, **TOCTOU**: *time of check, time of use*. Between the moment you check and the moment
you act, the world has changed. It is the same mistake seen with
[DNS rebinding]({{< relref "post/opensase-confini-tenant" >}}), where what changed was an address.

## The fix: pay first

The idea is to count the attempt **before** knowing how it will end. Like a deposit: you pay it on the way in,
and if the password is right you get it back.

1. In a single, indivisible step: if the counter is below five, add one; otherwise refuse.
2. Check password and code.
3. If they are right, reset the counter.

The database has to do the "single step". A lock in the program's memory is not enough when there is more than
one server, because each would have its own.

If the program stops halfway, the attempt stays counted. That is erring on the right side.

## Limits can become weapons

While fixing this, three more turned up. Every limit is also a tool for someone who trips it on purpose.

**The shared limit.** Logins started and not finished take memory, so they had a cap: 10,000 across the whole
installation. Opening ten thousand, with no credentials at all, was enough to stop **all** tenants from
logging in for ten minutes. Now the cap is per tenant, and when it is full the oldest one is pushed out
instead of the new one being turned away.

**The address that never runs out.** The per-address limit counted IPv6 addresses one by one. But an ordinary
home line gets 18 billion billion of them: just change it on every attempt. Now the /64 block is counted, that
is the line.

**The defence that consumes.** If every attempt costs a heavy computation, a thousand attempts stall the
server. Now hashes run in a limited number of slots, half the processors. Whoever finds no slot within five
seconds gets "try again later".

There was already, on the other hand, a choice against the simplest prank: locking out a colleague by getting
their password wrong for them. If the account only accepts logins from certain networks, attempts from other
ones are refused but **do not count**.

## What it does not cover

- **The prank from the right network.** Someone on an allowed network can still lock an account for fifteen
  minutes. It is the price of any lockout.
- **The slow attack.** Four attempts, then a pause. Against that you need the second factor and someone
  looking at the log, where every refusal is written with the real reason.
- **Phishing.** A six-digit code can be talked out of someone. Passkeys would resist, but local users do not
  have them yet.

## Lab

Two hundred attempts against a limit of five, first one at a time and then all together. Save it as
`corsa.py`:

```python
import threading
import time

LIMITE = 5


class Account:
    def __init__(self):
        self.falliti, self.risposte = 0, 0
        self.lucchetto = threading.Lock()


def lento_hash():
    time.sleep(0.05)              # computing the password hash


def controlla_poi_conta(a):
    if a.falliti >= LIMITE:       # 1. check
        return
    lento_hash()                  # 2. everyone else gets through here
    with a.lucchetto:
        a.risposte += 1
        a.falliti += 1            # 3. count


def conta_poi_controlla(a):
    with a.lucchetto:             # book the attempt in a single step
        if a.falliti >= LIMITE:
            return
        a.falliti += 1
    lento_hash()
    with a.lucchetto:
        a.risposte += 1


for prova in (controlla_poi_conta, conta_poi_controlla):
    for insieme in (1, 200):
        a = Account()
        for _ in range(200 // insieme):
            t = [threading.Thread(target=prova, args=(a,)) for _ in range(insieme)]
            [x.start() for x in t]
            [x.join() for x in t]
        print(f"{prova.__name__:20} {insieme:3} alla volta: {a.risposte:3} password provate")
```

Run it with `python3 corsa.py`:

```text
controlla_poi_conta    1 alla volta:   5 password provate
controlla_poi_conta  200 alla volta: 200 password provate
conta_poi_controlla    1 alla volta:   5 password provate
conta_poi_controlla  200 alla volta:   5 password provate
```

Each line reads: how many at a time (`alla volta`), and how many passwords got tried (`password provate`).

The first line is the test everyone writes: five attempts, lock, green. The second is the same code with the
same data, only faster: **two hundred**.

A security control tested only sequentially is not tested. The test added to OpenSASE fires twenty-five
attempts in parallel and demands at most five answers.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why not put a lock around everything, check and hash included?</summary>
<p>It would work, with one attempt at a time per account. But the lock would stay closed for the whole duration
of the hash, and with several servers it would have to live in the database, keeping a transaction open for
every wrong password. Counting first gets the same limit with an update that takes an instant.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Every time you read "if it has not exceeded the limit, then do it", ask yourself how many can be reading that
line at the same moment. It goes for passwords, for discount codes and for the last ticket to a concert.

That closes the first round of *Inside OpenSASE*: from the tunnel to the browser, by way of the boundaries and
the mistakes. The second one starts from the [next
chapter]({{< relref "post/opensase-regole-non-linguaggio" >}}): a badly written rule that nobody reports. The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
