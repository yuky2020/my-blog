// Aggiunge "Esegui" ai blocchi Python delle pagine con `esegui: true`.
(() => {
  const worker = document.currentScript.dataset.worker;
  document.querySelectorAll(".testo code.language-python").forEach((codice) => {
    const blocco = codice.closest(".highlight"), originale = codice.innerHTML;
    const crea = (tag, cls, txt) => { const e = document.createElement(tag); e.className = cls; if (txt) e.textContent = txt; if (tag === "button") e.type = "button"; return e; };
    const barra = crea("div", "esegui"), vai = crea("button", "bottone pieno", "Esegui"), modifica = crea("button", "bottone", "Modifica"),
      nota = crea("span", "esegui-nota", "Gira nel tuo browser. La prima volta scarica circa 6 MB."), uscita = crea("pre", "esegui-uscita");
    uscita.hidden = true; uscita.tabIndex = 0; uscita.setAttribute("aria-label", "Risultato"); nota.setAttribute("role", "status");
    barra.append(vai, modifica, nota); blocco.after(barra, uscita);
    let w, attivo = false, pronto = false;
    // textContent e non innerText: con le righe evidenziate, innerText le raddoppia.
    const testo = () => { const c = codice.cloneNode(true); c.querySelectorAll("br").forEach((b) => b.replaceWith("\n")); return c.textContent; };
    const finito = (testo) => { attivo = false; vai.textContent = "Esegui"; nota.textContent = testo; };
    const chiudi = (testo) => { w?.terminate(); w = null; pronto = false; finito(testo); };
    const scrivi = (t) => { if (uscita.textContent.length < 60000) uscita.append(t); };
    const avvia = () => {
      w = new Worker(worker, { type: "module" });
      w.onerror = () => chiudi("Python non si è caricato. Riprova, o usa il codice sul tuo computer.");
      w.onmessage = ({ data: { tipo, testo } }) => {
        if (tipo === "pronto") { pronto = true; if (attivo) nota.textContent = "In esecuzione…"; }
        else if (tipo === "testo") scrivi(testo);
        else if (tipo === "errore") { scrivi(testo); finito("Python ha trovato un errore."); }
        else if (tipo === "guasto") chiudi("Python non si è caricato. Riprova, o usa il codice sul tuo computer.");
        else finito("Finito.");
      };
    };
    vai.onclick = () => {
      if (attivo) return chiudi("Fermato.");
      if (!w) avvia();
      attivo = true; vai.textContent = "Ferma"; uscita.hidden = false; uscita.textContent = "";
      nota.textContent = pronto ? "In esecuzione…" : "Scarico Python…";
      w.postMessage(testo().replace(/\u00a0/g, " "));
    };
    modifica.onclick = () => {
      if (codice.isContentEditable) {
        codice.contentEditable = "false"; codice.innerHTML = originale; modifica.textContent = "Modifica"; nota.textContent = "Codice originale."; return;
      }
      codice.contentEditable = "plaintext-only"; codice.spellcheck = false; codice.setAttribute("aria-label", "Codice Python modificabile");
      modifica.textContent = "Ripristina"; nota.textContent = "Cambia il codice, poi premi Esegui."; codice.focus();
    };
  });
})();
