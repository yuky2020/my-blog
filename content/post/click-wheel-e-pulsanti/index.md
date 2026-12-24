---
title: "Click wheel e pulsanti"
description: "La ghiera è l'anima dell'iPod — e dopo vent'anni spesso 'scrolla' male o fa doppio click. È un ricambio da pochi euro, sostituibile senza saldare, e cambiarla fa tornare l'iPod reattivo come nuovo. Come funziona il click wheel capacitivo, perché smette di rispondere bene, e lo scambio passo per passo."
slug: "click-wheel-e-pulsanti"
date: 2025-09-30T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - DIY
keywords:
    - click wheel ipod
    - ghiera ipod
    - ipod ghiera non funziona
    - sostituire click wheel
image: "cover.png"
toc: true
links:
  - title: "iFixit — Tasto e ghiera dell'iPod Classic"
    description: "Come si separa il frontale dal telaio, con le foto delle sei viti."
    website: https://www.ifixit.com/Guide/iPod+Classic+Click+Wheel+Button+Replacement/568
---

## L'anima dell'iPod

Il **click wheel** è ciò che ha reso l'iPod l'iPod: scorri col pollice e la lista vola, un gesto che
nessun touchscreen ha mai eguagliato per la musica. Ma è anche una delle parti che invecchia peggio.
Dopo vent'anni di pollici, la ghiera comincia a "saltare", a non registrare lo scorrimento, o a fare
doppi click sui tasti. La buona notizia: è un ricambio economico e lo cambi senza saldatore.

## Come funziona (e perché si rovina)

Il click wheel non ha parti che girano: è una superficie **capacitiva**. Sotto la plastica c'è un
reticolo di elettrodi che sente dove tocca il dito, come un trackpad circolare. I quattro tasti
(menu, play, avanti, indietro) e il bottone centrale sono invece **contatti meccanici**.

```text {hl_lines=[2,3]}
Scrolling      → sensore capacitivo (sente la posizione del dito)
Tasti e centro → interruttori meccanici a membrana (click fisico)
```

Due cose lo rovinano: lo **sporco e il grasso** che si infilano sotto la plastica e disturbano il
sensore capacitivo, e l'**usura dei contatti meccanici** dei tasti, che iniziano a fare falsi contatti o
doppi click.

## Prima di cambiarlo: pulizia e taratura

Spesso non serve nemmeno il ricambio:

```text {hl_lines=[2]}
1. Pulisci la superficie con un panno appena umido di alcol isopropilico (non bagnare i bordi).
2. Se usi Rockbox, c'è un menu di debug che mostra i valori grezzi della ghiera:
   serve a capire se il sensore risponde o se è davvero morto.
3. Un reset (MENU + centrale tenuti premuti) a volte ripristina una ghiera "impazzita".
```

Se dopo la pulizia lo scrolling è ancora irregolare o i tasti fanno doppio click, è ora del ricambio.

## Lo scambio

Il ricambio arriva come assieme (ghiera + cavo flat) già pronto, da pochi euro. Sul Classic la ghiera non è
attaccata al frontale: resta sul **telaio di metallo**, insieme a schermo e logic board. Il lavoro è arrivarci. Con l'iPod aperto (vedi il [teardown]({{< relref "post/aprire-ipod-teardown" >}})):

```text
1. Togli il retro e il disco, scollegando i loro flat.
2. Svita le SEI viti a croce che tengono il frontale al telaio: tre per lato.
3. Separa il frontale lungo i bordi: c'è un leggero adesivo. Il tasto centrale è sciolto, non perderlo.
4. Scollega il flat della ghiera (alza la linguetta, sfila piano) e sostituiscila.
5. Rimetti il tasto centrale nel frontale, richiudi, riavvita.
```

Nessuna saldatura: viti, connettori e poco adesivo. Prima di richiudere tutto, accendi e prova scorrimento e
tasti.

## Il bottone centrale

Il **tasto centrale** è spesso quello che cede per primo (è il più usato). Alcuni ricambi lo includono
nell'assieme ghiera; altri lo hanno separato. Se solo il centrale fa i capricci e il resto va, prova
prima il solo bottone di plastica, che sul Classic è un pezzo separato e costa pochissimo.

## Conclusione

Il click wheel è il gesto che definisce l'iPod, ed è un ricambio da pochi euro che ridà reattività da
primo giorno — spesso basta perfino una pulizia. Rimessa a nuovo l'interazione, la mod successiva è la
più vistosa di tutte: cambiare la **scocca**, per un iPod che sembra uscito di fabbrica in un colore che
Apple non ha mai venduto. È la [nuova scocca]({{< relref "post/scocca-e-colori-custom" >}}), prossimo capitolo.
