---
title: "Conviene davvero far girare un modello in casa?"
description: "Corrente, scheda da ammortizzare, ore di lavoro: un foglio di calcolo in trenta righe. La risposta sui soldi è scomoda, ma i soldi non sono l'unica colonna."
slug: "locale-conviene"
date: 2026-12-24T08:51:00+01:00
lastmod: 2026-12-24T08:51:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Costi"
    - "Python"
keywords:
    - "costo LLM locale"
    - "consumo GPU"
    - "self-hosting"
    - "privacy"
image: "cover.png"
toc: true
links:
  - title: "PagedAttention"
    description: "Da dove viene l'efficienza dei grandi servizi."
    website: https://arxiv.org/abs/2309.06180
---

## Il problema: "così è gratis"

Il modello gira sul vostro computer, nessun abbonamento, nessun contatore. Gratis.

Tranne la corrente, e tranne la scheda video comprata per l'occasione. Facciamo il conto con numeri scritti in chiaro, così che
possiate contestarli e cambiarli.

## Le voci

```mermaid
flowchart LR
    S["ico:server Scheda<br/>divisa per gli anni"] --> T["Costo al mese"]
    F["ico:orologio Accesa ma ferma"] --> T
    L["ico:ingranaggi Mentre lavora"] --> T
    T --> C{"Meno del<br/>servizio?"}
```

La voce che si dimentica è quella in mezzo. Una scheda che aspetta consuma poco, ma aspetta **ventiquattr'ore al giorno**.

## Lab

Tutti i prezzi sono **ipotesi**, non un listino: servono a vedere la forma del risultato. Mettete la vostra bolletta e il servizio
che usereste. Salvate come `conti.py`:

```python
# Tutti i prezzi sono ipotesi: sostituiteli con i vostri.
KWH = 0.30                 # euro per kWh in bolletta
SCHEDA = 700.0             # euro, il computer c'e' gia'
ANNI = 3
WATT_LAVORO, WATT_FERMO = 180, 12       # solo la scheda
VELOCITA = 50              # token al secondo
API = 0.60                 # euro per milione di token in un servizio esterno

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

Eseguitelo con `python3 conti.py`:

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

Con questi numeri la sola corrente costa la metà del servizio. Ma c'è la scheda, e il pareggio arriva a **69 milioni di token al
mese**. Una persona che chatta ne usa molti meno. Un agente che lavora di notte può arrivarci.

Con un milione al mese, in casa si spende **quasi quaranta volte tanto**. Non è un errore del programma. Un grande servizio tiene
le macchine piene giorno e notte, come nel capitolo sull'autobus. La vostra, per la maggior parte del tempo, viaggia vuota.

Se la scheda l'avevate già per i videogiochi, mettete `SCHEDA = 0` e il quadro cambia parecchio.

## Le colonne che non sono soldi

- **I dati restano lì.** Referti, contratti, codice di un cliente: a volte non è una preferenza, è un obbligo.
- **Funziona senza rete**, e nessuno lo ritira. Un servizio può cambiare modello da un giorno all'altro, un file sul disco no.
- **Si può sperimentare.** Diecimila prove notturne non fanno arrivare nessuna fattura.
- **Si impara.** È il motivo per cui esiste questa serie.

Dall'altra parte c'è la qualità: i modelli più bravi, oggi, non entrano in un computer di casa. Per un compito difficile il
confronto non è sul prezzo.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora qual è la scelta sensata?</summary>
<p>Per molti è mista. In casa i lavori piccoli, ripetitivi o riservati: riassunti, classificazioni, ricerca negli appunti,
domotica. Fuori quelli difficili, senza dati delicati. I programmi per agenti di solito permettono di scegliere il modello
compito per compito.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Se cercate il risparmio, fate prima il conto, perché potrebbe deludervi. Se cercate riservatezza e indipendenza, il prezzo è
quello di un hobby moderato, e per molti ne vale la pena.

La serie finisce qui. Abbiamo guardato il modello da fuori: quanto pesa, quanto corre, quanto costa. Per aprirlo e vedere come
sceglie le parole c'è [LLM smontati]({{< relref "post/llm-smontati-la-serie" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
