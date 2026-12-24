// Python in un worker: la pagina resta fluida e "Ferma" lo chiude davvero.
import { loadPyodide } from "/lib/pyodide-314.0.8/pyodide.mjs";
const manda = (tipo, testo) => postMessage({ tipo, testo });
const pronto = loadPyodide({ indexURL: "/lib/pyodide-314.0.8/" });
pronto.then(() => manda("pronto"), (e) => manda("guasto", String(e)));
onmessage = async ({ data }) => {
  const py = await pronto, dec = new TextDecoder();
  const uscita = { write: (b) => { manda("testo", dec.decode(b, { stream: true })); return b.length; } };
  py.setStdout(uscita); py.setStderr(uscita);
  const spazio = py.toPy({ __name__: "__main__" });
  try { await py.runPythonAsync(data, { globals: spazio, filename: "laboratorio.py" }); manda("fine"); }
  catch (e) { manda("errore", String(e.message || e).split("\n").filter((r) => !/_pyodide|pyodide\/|^\s+(await|coroutine|\.run|self\.)|^\s+[\^~]+$|<\d+ lines>/.test(r)).join("\n")); }
  finally { spazio.destroy(); }
};
