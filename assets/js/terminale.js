// Il terminale del sito: Ctrl+K oppure il pulsante >_ in testata.
(() => {
  const _ = (it, en) => (document.documentElement.lang === "en" ? en : it);
  const D = document.querySelector("#terminale"), out = D.querySelector(".t-uscita"), campo = D.querySelector("input");
  const dati = JSON.parse(D.querySelector("script").textContent), piatto = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  let indice, ultimi = [], storia = [], qui = 0;
  const articoli = () => (indice ||= fetch(dati.json).then((r) => { if (!r.ok) throw 0; return r.json(); }).catch((e) => { indice = null; throw e; }));
  const riga = (testo = "", cls = "", url) => {
    const p = document.createElement("p"); if (cls) p.className = cls;
    if (url) { const a = document.createElement("a"); a.href = url; a.textContent = testo; p.append(a); } else p.textContent = testo;
    out.append(p); return p;
  };
  const lista = (v) => { ultimi = v; v.forEach((x, i) => { const p = riga(x.t, "t-voce", x.u); p.dataset.n = String(i + 1).padStart(2, "0"); if (x.d) { const s = document.createElement("span"); s.textContent = x.d; p.append(s); } }); if (v.length) riga(_("Per aprirne uno: apri 1", "To open one: open 1"), "t-nota"); };
  const C = {
    [_("aiuto", "help")]: [_("elenco dei comandi", "list of commands"), () => Object.entries(C).forEach(([k, [d]]) => { const p = riga(d, "t-comando"); p.dataset.n = k; })],
    whoami: [_("chi scrive questo blog", "who writes this blog"), () => { riga(_("Matteo Bianchi, consulente di cybersecurity a Roma.", "Matteo Bianchi, cybersecurity consultant in Rome.")); riga(_("Reti, ambienti industriali, Zero Trust. Autore di OpenSASE.", "Networks, industrial systems, Zero Trust. Author of OpenSASE.")); riga(_("Tutta la storia", "The whole story"), "", dati.io); }],
    ls: [_("ultimi articoli, oppure: ls serie, ls aree", "latest articles, or: ls series, ls topics"), async (a) => ["serie", "series"].includes(a) ? lista(dati.serie) : ["aree", "topics"].includes(a) ? lista(dati.aree) : lista((await articoli()).slice(0, 12))],
    grep: [_("cerca negli articoli, per esempio: grep wireguard", "search the articles, for example: grep wireguard"), async (a) => {
      const w = piatto(a).split(/\s+/).filter(Boolean); if (!w.length) return riga(_("Uso: grep parola", "Usage: grep word"), "t-errore");
      const r = (await articoli()).map((p) => { let n = 0; const T = piatto(p.t), S = piatto(p.s + " " + p.k), c = piatto(p.c); for (const x of w) { const k = T.includes(x) ? 10 : S.includes(x) ? 4 : c.includes(x) ? 1 : 0; if (!k) return null; n += k; } return [n, p]; }).filter(Boolean).sort((x, y) => y[0] - x[0]);
      riga(r.length ? `${r.length} ${r.length === 1 ? _("articolo", "article") : _("articoli", "articles")}` : _(`Nessun articolo per "${a}".`, `No articles for "${a}".`), "t-nota"); lista(r.slice(0, 12).map((x) => x[1]));
    }],
    [_("apri", "open")]: [_("apre una voce dell'ultimo elenco, per esempio: apri 2", "open an entry of the last list, for example: open 2"), (a) => { const x = ultimi[parseInt(a, 10) - 1]; if (!x) return riga(ultimi.length ? _(`Scegli un numero da 1 a ${ultimi.length}.`, `Pick a number from 1 to ${ultimi.length}.`) : _("Prima serve un elenco: prova ls.", "You need a list first: try ls."), "t-errore"); riga(_("Apro ", "Opening ") + x.t, "t-nota"); location.href = x.u; }],
    [_("caso", "random")]: [_("apre un articolo a caso", "open a random article"), async () => { const v = await articoli(), x = v[crypto.getRandomValues(new Uint32Array(1))[0] % v.length]; riga(_("Apro ", "Opening ") + x.t, "t-nota"); location.href = x.u; }],
    [_("contatti", "contacts")]: [_("dove trovarmi", "where to find me"), () => dati.contatti.forEach((x) => riga(x.t, "", x.u))],
    [_("tema", "theme")]: [_("passa da scuro a chiaro e viceversa", "switch between dark and light"), () => { document.querySelector("#tema").click(); riga(document.documentElement.dataset.tema === "dark" ? _("Tema scuro.", "Dark theme.") : _("Tema chiaro.", "Light theme."), "t-nota"); }],
    clear: [_("pulisce lo schermo", "clear the screen"), () => out.replaceChildren()],
    exit: [_("chiude il terminale", "close the terminal"), () => D.close()],
  };
  const [A, O, R, T, K] = [_("aiuto", "help"), _("apri", "open"), _("caso", "random"), _("tema", "theme"), _("contatti", "contacts")];
  // I comandi valgono in entrambe le lingue.
  const ALTRI = { help: A, aiuto: A, "?": A, open: O, apri: O, cd: O, cat: O, caso: R, random: R, tema: T, theme: T, contatti: K, contacts: K, cerca: "grep", search: "grep", dir: "ls", q: "exit", ":q": "exit", ":q!": "exit", esci: "exit", id: "whoami" };
  const SCHERZI = { sudo: _("matteo non si fida di nessuno, nemmeno di te. Permesso negato.", "matteo trusts no one, not even you. Permission denied."), rm: _("Il file system è in sola lettura. Bella mossa, però.", "The file system is read-only. Nice try, though."), vim: _("Per uscire: :q. Prego.", "To quit: :q. You're welcome."), nmap: _("443/tcp  open  https. Tutto il resto è filtrato.", "443/tcp  open  https. Everything else is filtered."), ping: _("64 byte da 127.0.0.1: tempo=0.04 ms", "64 bytes from 127.0.0.1: time=0.04 ms") };
  const esegui = async (r) => {
    const [n, ...resto] = r.trim().split(/\s+/), k = n.toLowerCase(), c = C[ALTRI[k] || k];
    riga(r, "t-eco"); if (!n) return;
    try { if (c) await c[1](resto.join(" ")); else if (Object.hasOwn(SCHERZI, k)) riga(SCHERZI[k]); else riga(_(`${n}: comando non trovato. Scrivi aiuto.`, `${n}: command not found. Type help.`), "t-errore"); }
    catch (e) { riga(_("Non riesco a leggere l'indice degli articoli. Riprova tra poco.", "I can't read the article index. Try again soon."), "t-errore"); }
    out.scrollTop = out.scrollHeight;
  };
  const apri = () => { if (D.open) return; D.showModal(); if (!out.childElementCount) { riga(_("Questo sito ha un terminale. Funziona davvero.", "This site has a terminal. It really works."), "t-nota"); C[A][1](); } campo.focus(); };
  document.querySelectorAll("[data-terminale]").forEach((b) => (b.onclick = apri));
  addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); D.open ? D.close() : apri(); } });
  D.addEventListener("click", (e) => { if (e.target === D) D.close(); });
  D.querySelector(".t-riga").onsubmit = (e) => { e.preventDefault(); const r = campo.value; campo.value = ""; if (r.trim()) storia.push(r); qui = storia.length; esegui(r); };
  campo.onkeydown = (e) => {
    if (e.key === "ArrowUp" || e.key === "ArrowDown") { e.preventDefault(); qui = Math.max(0, Math.min(storia.length, qui + (e.key === "ArrowUp" ? -1 : 1))); campo.value = storia[qui] || ""; }
    if (e.key === "Tab" && !e.shiftKey && campo.value && !campo.value.includes(" ")) { const v = Object.keys(C).filter((k) => k.startsWith(campo.value)); if (v.length === 1) { e.preventDefault(); campo.value = v[0] + " "; } }
  };
})();
