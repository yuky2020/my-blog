---
title: "Sostituire la batteria"
description: "Una batteria iPod di vent'anni è al 30% della sua capacità o si è gonfiata. Cambiarla è la mod col miglior rapporto fatica-risultato: niente saldatore, solo un connettore da sfilare. E togliendo il disco meccanico per mettere flash, nel guscio ci sta una batteria enorme: giorni di autonomia invece di ore."
slug: "sostituire-batteria-ipod"
date: 2025-08-26T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - DIY
keywords:
    - batteria ipod
    - sostituire batteria ipod classic
    - ipod batteria gonfia
    - ipod autonomia
image: "cover.png"
toc: true
links:
  - title: "iFixit — Sostituzione batteria iPod Classic"
    description: "Guida con foto e codici dei ricambi compatibili."
    website: https://www.ifixit.com/Guide/iPod+Classic+Battery+Replacement/561
  - title: "iFlash — Guida alle batterie maggiorate"
    description: "Misure reali, capacità stimate e quale retro serve per ciascuna."
    website: https://www.iflash.xyz/3rd-party-extended-battery-guide/
---

## Il primo pezzo da cambiare

La batteria è l'unico componente dell'iPod che muore *sempre*. Le celle agli ioni di litio perdono
capacità con gli anni anche da ferme, e dopo quindici-vent'anni una batteria originale regge una
frazione del tempo di un tempo — o peggio, si **gonfia**, spingendo sul retro della scocca fino a
deformarla. È il primo pezzo da cambiare, ed è anche il più semplice: nessuna saldatura, solo un
cavetto piatto da sfilare. Il difficile è aprire l'iPod.

> La batteria gonfia è un rischio concreto: il litio gonfio può incendiarsi se forato. Se la tua è
> gonfia, maneggiala con delicatezza, non pungerla né piegarla, e smaltiscila nel contenitore pile,
> mai nei rifiuti comuni.

## Scegliere la batteria giusta

Le batterie di ricambio per iPod sono tutte di terze parti (le originali Apple non si trovano più
nuove). Due cose contano: **capacità** e **spessore**.

```text {hl_lines=[2,4]}
iPod "thin" (retro sottile)     → batteria originale da ~550-650 mAh
iPod "thick" (retro profondo)   → batteria originale da ~850 mAh
Se metti flash e TOGLI il disco → si libera spazio: entrano batterie vendute come 1800-3000 mAh
```

La sinergia più importante di questa serie: **flash + batteria grossa**. Tolto il disco meccanico
(capitolo 4), entra una batteria circa **tre volte** più capace dell'originale. Significa passare da ore a **giorni** di
riproduzione.

Non fidarti però del numero stampato. iFlash ha misurato alcuni campioni e, dal volume, stima che quella venduta
come 3000 mAh ne valga circa **1800**, e quella da 2000 circa 1700. La "3000" chiede sempre il retro profondo. Per
il retro sottile controlla la [tabella delle combinazioni](https://www.iflash.xyz/3rd-party-extended-battery-guide/).

## Lo scambio, passo per passo

Con l'iPod già aperto (vedi il [teardown]({{< relref "post/aprire-ipod-teardown" >}})):

```text
1. Individua il flat della batteria e la barretta scura che lo blocca sul connettore.
2. Alza la barretta di 1-2 mm, dritta, e sfila il flat. Il connettore resta sulla scheda.
3. La batteria è incollata al retro: scollala facendo leva PIATTA, senza toccare i flat di jack e hold.
4. Posiziona la nuova, infila il flat fino in fondo e riabbassa la barretta.
5. Non incollare la nuova finché non hai verificato che l'iPod accende e carica.
```

Nessuno stadio richiede il saldatore: le batterie di ricambio arrivano già con il loro
cavetto piatto.

## Il primo avvio: non fidarti subito

Una batteria nuova non ha bisogno di rodaggio, ma l'**indicatore** di carica sì: finché non ha visto un ciclo
completo può sbagliare.

```text {hl_lines=[2]}
1. Carica completa (fino a batteria piena, un paio d'ore).
2. Usa fino allo spegnimento, poi ricarica piena: così l'indicatore si calibra.
3. Solo dal secondo-terzo ciclo l'autonomia misurata è quella vera.
```

Se con Rockbox installato (capitolo 6), puoi leggere la tensione reale della batteria dal menu di
debug — utile per capire se una cella è buona o difettosa.

## Gestire il connettore senza romperlo

Il connettore della batteria è il punto fragile dell'intero iPod. Due regole:

- **Muovi solo la barretta**, dritta verso l'alto e di un paio di millimetri.
- **Non fare mai leva sulla parte bianca**: è saldata alla scheda. Se si stacca, ripararla è molto difficile.

## Conclusione

Cambiare la batteria è la mod che ridà vita vera a un iPod stanco, e non richiede il
saldatore: solo pazienza nell'aprirlo e un cavetto da sfilare con criterio. Ma il suo pieno potenziale si libera insieme alla
mod successiva: togliere il disco meccanico apre lo spazio per la batteria grossa *e* elimina l'unico
pezzo rumoroso e fragile rimasto. È il passaggio a [memoria flash]({{< relref "post/da-hdd-a-storage-flash" >}}),
prossimo capitolo.
