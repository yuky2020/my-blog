---
title: "Is it really worth running a model at home?"
description: "Electricity, a graphics card to pay off, hours of work: a spreadsheet in thirty lines. The answer on money is uncomfortable, but money isn't the only column."
slug: "locale-conviene"
date: 2026-12-24T08:51:00+01:00
lastmod: 2026-12-24T08:51:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Costs"
    - "Python"
keywords:
    - "costo LLM locale"
    - "consumo GPU"
    - "self-hosting"
    - "privacy"
image: "cover-en.jpg"
toc: true
links:
  - title: "PagedAttention"
    description: "Where the efficiency of the big services comes from."
    website: https://arxiv.org/abs/2309.06180
---

## The problem: "this way it's free"

The model runs on your computer, no subscription, no meter. Free.

Except for the electricity, and except for the graphics card bought for the occasion. Let's do the sums with numbers in plain sight, so
you can dispute and change them.

## The items

```mermaid
flowchart LR
    S["ico:server Card<br/>spread over the years"] --> T["Monthly cost"]
    F["ico:orologio On but idle"] --> T
    L["ico:ingranaggi While working"] --> T
    T --> C{"Less than<br/>the service?"}
```

The item people forget is the middle one. A card that is waiting draws little power, but it waits **twenty-four hours a day**.

## Lab

All the prices are **assumptions**, not a price list: they are there to show the shape of the result. Put in your own bill and the service
you would use. Save it as `conti.py`:

```python
# All prices are assumptions: replace them with your own.
KWH = 0.30                 # euros per kWh on the bill
SCHEDA = 700.0             # euros, the computer is already there
ANNI = 3
WATT_LAVORO, WATT_FERMO = 180, 12       # the card only
VELOCITA = 50              # tokens per second
API = 0.60                 # euros per million tokens on an external service

def corrente_per_milione():
    ore = 1e6 / VELOCITA / 3600
    return ore * WATT_LAVORO / 1000 * KWH

def al_mese(token):
    ore = token / VELOCITA / 3600
    fermo = max(0, 730 - ore) * WATT_FERMO / 1000 * KWH
    return token / 1e6 * corrente_per_milione() + fermo + SCHEDA / ANNI / 12

print(f"un milione di token: {1e6 / VELOCITA / 3600:.1f} ore, "
      f"{corrente_per_milione():.2f} euro di corrente\n")
print("token al mese   in casa   servizio")
for m in (1, 5, 20, 50, 100):
    print(f"{m:8} milioni   {al_mese(m * 1e6):7.2f}   {m * API:8.2f}")

massimo = 730 * 3600 * VELOCITA
print(f"\nmassimo possibile in un mese: {massimo / 1e6:.0f} milioni di token")
t = next((m for m in range(1, int(massimo / 1e6)) if al_mese(m * 1e6) < m * API), None)
print("pareggio:", f"{t} milioni al mese" if t else "mai, con questi prezzi")
```

Run it with `python3 conti.py`:

```text
un milione di token: 5.6 ore, 0.30 euro di corrente

token al mese   in casa   servizio
       1 milioni     22.35       0.60
       5 milioni     23.47       3.00
      20 milioni     27.67      12.00
      50 milioni     36.07      30.00
     100 milioni     50.07      60.00

massimo possibile in un mese: 131 milioni di token
pareggio: 69 milioni al mese
```

With these numbers, electricity alone costs half as much as the service. But there is the card, and break-even (`pareggio`) comes at **69 million tokens a
month**. A person chatting uses far fewer. An agent working overnight can get there.

At one million a month, at home you spend **almost forty times as much**. That is not a bug in the program. A big service keeps
its machines full day and night, as in the chapter about the bus. Yours travels empty most of the time.

If you already had the card for video games, set `SCHEDA = 0` and the picture changes quite a lot.

## The columns that aren't money

- **The data stays there.** Medical reports, contracts, a client's code: sometimes it is not a preference, it is an obligation.
- **It works without a network**, and nobody withdraws it. A service can change model from one day to the next, a file on disk can't.
- **You can experiment.** Ten thousand overnight runs don't produce any invoice.
- **You learn.** It is the reason this series exists.

On the other side there is quality: today's best models don't fit in a home computer. For a hard task the
comparison isn't about price.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So what is the sensible choice?</summary>
<p>For many it is a mix. At home the small, repetitive or confidential jobs: summaries, classification, searching your notes,
home automation. Outside the hard ones, with no sensitive data. Agent programs usually let you choose the model
task by task.</p>
</details>
{{< /rawhtml >}}

## Conclusion

If you are after savings, do the sums first, because they may disappoint you. If you are after privacy and independence, the price is
that of a moderate hobby, and for many it is worth it.

The series ends here. We looked at the model from outside: how much it weighs, how fast it runs, what it costs. To open it and see how
it picks words there is [LLMs taken apart]({{< relref "post/llm-smontati-la-serie" >}}).

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
