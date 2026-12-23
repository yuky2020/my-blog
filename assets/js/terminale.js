// Il terminale del sito: Ctrl+K oppure il pulsante >_ in testata.
(() => {
  const D = document.querySelector("#terminale"), out = D.querySelector(".t-uscita"), campo = D.querySelector("input");
  const dati = JSON.parse(D.querySelector("script").textContent), piatto = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  let indice, ultimi = [], storia = [], qui = 0;
  const articoli = () => (indice ||= fetch(dati.json).then((r) => { if (!r.ok) throw 0; return r.json(); }).catch((e) => { indice = null; throw e; }));
  const riga = (testo = "", cls = "", url) => {
    const p = document.createElement("p"); if (cls) p.className = cls;
    if (url) { const a = document.createElement("a"); a.href = url; a.textContent = testo; p.append(a); } else p.textContent = testo;
    out.append(p); return p;
  };
  const lista = (v) => { ultimi = v; v.forEach((x, i) => { const p = riga(x.t, "t-voce", x.u); p.dataset.n = String(i + 1).padStart(2, "0"); if (x.d) { const s = document.createElement("span"); s.textContent = x.d; p.append(s); } }); if (v.length) riga("Per aprirne uno: apri 1", "t-nota"); };
  const C = {
    aiuto: ["elenco dei comandi", () => Object.entries(C).forEach(([k, [d]]) => { const p = riga(d, "t-comando"); p.dataset.n = k; })],
    whoami: ["chi scrive questo blog", () => { riga("Matteo Bianchi, consulente di cybersecurity a Roma."); riga("Reti, ambienti industriali, Zero Trust. Autore di OpenSASE."); riga("Tutta la storia", "", "/about-me/"); }],
    ls: ["ultimi articoli, oppure: ls serie, ls aree", async (a) => a === "serie" ? lista(dati.serie) : a === "aree" ? lista(dati.aree) : lista((await articoli()).slice(0, 12))],
    grep: ["cerca negli articoli, per esempio: grep wireguard", async (a) => {
      const w = piatto(a).split(/\s+/).filter(Boolean); if (!w.length) return riga("Uso: grep parola", "t-errore");
      const r = (await articoli()).map((p) => { let n = 0; const T = piatto(p.t), S = piatto(p.s + " " + p.k), c = piatto(p.c); for (const x of w) { const k = T.includes(x) ? 10 : S.includes(x) ? 4 : c.includes(x) ? 1 : 0; if (!k) return null; n += k; } return [n, p]; }).filter(Boolean).sort((x, y) => y[0] - x[0]);
      riga(r.length ? `${r.length} ${r.length === 1 ? "articolo" : "articoli"}` : `Nessun articolo per "${a}".`, "t-nota"); lista(r.slice(0, 12).map((x) => x[1]));
    }],
    apri: ["apre una voce dell'ultimo elenco, per esempio: apri 2", (a) => { const x = ultimi[parseInt(a, 10) - 1]; if (!x) return riga(ultimi.length ? `Scegli un numero da 1 a ${ultimi.length}.` : "Prima serve un elenco: prova ls.", "t-errore"); riga("Apro " + x.t, "t-nota"); location.href = x.u; }],
    caso: ["apre un articolo a caso", async () => { const v = await articoli(), x = v[crypto.getRandomValues(new Uint32Array(1))[0] % v.length]; riga("Apro " + x.t, "t-nota"); location.href = x.u; }],
    contatti: ["dove trovarmi", () => dati.contatti.forEach((x) => riga(x.t, "", x.u))],
    tema: ["passa da scuro a chiaro e viceversa", () => { document.querySelector("#tema").click(); riga("Tema " + (document.documentElement.dataset.tema === "dark" ? "scuro" : "chiaro") + ".", "t-nota"); }],
    clear: ["pulisce lo schermo", () => out.replaceChildren()],
    exit: ["chiude il terminale", () => D.close()],
  };
  const ALTRI = { help: "aiuto", "?": "aiuto", cerca: "grep", cd: "apri", cat: "apri", open: "apri", dir: "ls", q: "exit", ":q": "exit", ":q!": "exit", esci: "exit", id: "whoami" };
  const SCHERZI = { sudo: "matteo non si fida di nessuno, nemmeno di te. Permesso negato.", rm: "Il file system è in sola lettura. Bella mossa, però.", vim: "Per uscire: :q. Prego.", nmap: "443/tcp  open  https. Tutto il resto è filtrato.", ping: "64 byte da 127.0.0.1: tempo=0.04 ms" };
  const esegui = async (r) => {
    const [n, ...resto] = r.trim().split(/\s+/), k = n.toLowerCase(), c = C[ALTRI[k] || k];
    riga(r, "t-eco"); if (!n) return;
    try { if (c) await c[1](resto.join(" ")); else if (Object.hasOwn(SCHERZI, k)) riga(SCHERZI[k]); else riga(`${n}: comando non trovato. Scrivi aiuto.`, "t-errore"); }
    catch (e) { riga("Non riesco a leggere l'indice degli articoli. Riprova tra poco.", "t-errore"); }
    out.scrollTop = out.scrollHeight;
  };
  const apri = () => { if (D.open) return; D.showModal(); if (!out.childElementCount) { riga("Questo sito ha un terminale. Funziona davvero.", "t-nota"); C.aiuto[1](); } campo.focus(); };
  document.querySelectorAll("[data-terminale]").forEach((b) => (b.onclick = apri));
  addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); D.open ? D.close() : apri(); } });
  D.addEventListener("click", (e) => { if (e.target === D) D.close(); });
  D.querySelector(".t-riga").onsubmit = (e) => { e.preventDefault(); const r = campo.value; campo.value = ""; if (r.trim()) storia.push(r); qui = storia.length; esegui(r); };
  campo.onkeydown = (e) => {
    if (e.key === "ArrowUp" || e.key === "ArrowDown") { e.preventDefault(); qui = Math.max(0, Math.min(storia.length, qui + (e.key === "ArrowUp" ? -1 : 1))); campo.value = storia[qui] || ""; }
    if (e.key === "Tab" && !e.shiftKey && campo.value && !campo.value.includes(" ")) { const v = Object.keys(C).filter((k) => k.startsWith(campo.value)); if (v.length === 1) { e.preventDefault(); campo.value = v[0] + " "; } }
  };
})();
