"""La chat nel browser, invece che nel terminale.

Si attiva aggiungendo --web al comando, per esempio:

    uv run lezione3/05_rag.py --web

Avvia un piccolo server web sul tuo computer (raggiungibile solo da lì) e apre la pagina.
A destra, il playground: per ogni domanda chi parla con chi (tu, l'assistente, il modello, i
documenti, la scuola), con tempi, token e i messaggi veri, e le azioni eseguite davvero.
La pagina è in playground/static/: HTML, CSS e JavaScript semplici, senza build.
"""

import contextlib
import io
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

INDIRIZZO = "127.0.0.1"  # solo il tuo computer: nessun altro può collegarsi
PORTE = range(8000, 8010)
STATICA = Path(__file__).parent / "static"  # la pagina: HTML, CSS e JavaScript, senza build
STATICI = {
    "/stile.css": ("stile.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/font/Inter.ttf": ("font/Inter.ttf", "font/ttf"),
    "/font/Orbitron.ttf": ("font/Orbitron.ttf", "font/ttf"),
}
# Una domanda alla volta: la conversazione è una sola, e due risposte insieme la mescolerebbero
_UNA_DOMANDA = threading.Lock()

# La conferma in corso (vedi chiedi_conferma): l'azione da mostrare nel pop-up e la risposta
_CONFERMA = {"azione": None, "risposta": "no"}
RISPOSTE = ("si", "sempre", "no")  # le sole risposte possibili al pop-up
_CONFERMA_LOCK = threading.Lock()
_RISPOSTA_ARRIVATA = threading.Event()


def chiedi_conferma(azione: str, attesa: float = 120.0) -> str:
    """Mette in attesa il programma finché la pagina non risponde al pop-up: "si", "sempre" o "no".
    Senza risposta: no."""
    with _CONFERMA_LOCK:
        _CONFERMA.update(azione=azione, risposta="no")
        _RISPOSTA_ARRIVATA.clear()
    arrivata = _RISPOSTA_ARRIVATA.wait(attesa)  # la pagina la vede leggendo /traccia, e risponde su /conferma
    with _CONFERMA_LOCK:
        risposta = _CONFERMA["risposta"] if arrivata else "no"
        _CONFERMA["azione"] = None
    return risposta


def _rispondi_conferma(risposta: str) -> bool:
    """La risposta della pagina. False se non c'era nessuna conferma in attesa."""
    with _CONFERMA_LOCK:
        if _CONFERMA["azione"] is None:
            return False
        _CONFERMA.update(azione=None, risposta=risposta if risposta in RISPOSTE else "no")
        _RISPOSTA_ARRIVATA.set()
    return True


def avvia(rispondi, nome: str) -> None:
    """Serve la pagina e passa ogni domanda a `rispondi`, come la chat nel terminale."""
    server = _server_libero(_gestore(rispondi, nome))
    url = f"http://{INDIRIZZO}:{server.server_port}"
    print(f"La chat è aperta nel browser: {url}  (Ctrl+C per chiudere)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    print("\nCiao!")


def _server_libero(gestore) -> ThreadingHTTPServer:
    """Il server web sulla prima porta libera. Ogni richiesta ha il suo thread: mentre una
    domanda è in corso, la pagina può chiedere la traccia."""
    for porta in PORTE:
        try:
            server = ThreadingHTTPServer((INDIRIZZO, porta), gestore)
            server.daemon_threads = True  # i thread delle richieste si chiudono insieme al programma
            return server
        except OSError:  # porta già occupata: proviamo la successiva
            continue
    raise SystemExit(f"Nessuna porta libera fra {PORTE.start} e {PORTE.stop - 1}: chiudi le altre chat")


def _traccia():
    """Il modulo del tracciamento, se il client del modello è stato avvolto (vedi playground/traccia.py)."""
    return sys.modules.get("playground.traccia")


def _rispondi_catturando(rispondi, domanda: str) -> dict:
    """Esegue `rispondi`, raccoglie quello che stampa e i passi fatti dietro le quinte."""
    with _UNA_DOMANDA:
        traccia = _traccia()
        if traccia:
            traccia.nuovo_turno(domanda)
        stampato = io.StringIO()
        try:
            with contextlib.redirect_stdout(stampato):
                risposta = rispondi(domanda)
        except Exception as errore:  # noqa: BLE001 - qualunque errore va mostrato nella pagina, non perso
            risposta = f"Si è verificato un errore: {errore}"
        passi = traccia.istantanea() if traccia else []
        registro = list(traccia.REGISTRO) if traccia else []
    righe = [r.strip() for r in stampato.getvalue().splitlines() if r.strip()]
    print("\n".join(righe))  # resta visibile anche nel terminale
    return {"risposta": risposta or "", "dietro": righe, "passi": passi, "registro": registro}


def _pagina(nome: str) -> bytes:
    """La pagina con i dati di partenza: nome, modello e quello che è successo all'avvio."""
    import config

    traccia = _traccia()
    dati = {"nome": nome, "avvio": traccia.AVVIO if traccia else [], "modello": config.MODELLO,
            "in_locale": urlparse(config.INDIRIZZO).hostname in ("localhost", "127.0.0.1")}
    testo = json.dumps(dati, ensure_ascii=False).replace("</", "<\\/")  # non può chiudere lo <script>
    return (STATICA / "index.html").read_text(encoding="utf-8").replace("{{DATI}}", testo).encode("utf-8")


def _gestore(rispondi, nome: str):
    """La classe che risponde alle richieste HTTP: la pagina, i suoi file, la traccia e le domande."""
    pagina = _pagina(nome)  # preparata una volta sola, all'avvio

    class Gestore(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - nome imposto da http.server
            """Richieste GET: la pagina, i file dell'elenco STATICI e la traccia della domanda in corso."""
            if self.path == "/":
                return self._invia(200, pagina, "text/html; charset=utf-8")
            if self.path == "/traccia":  # la traccia della domanda in corso, letta dalla pagina mentre aspetta
                if not self._host_nostro():
                    return self._invia(403, b'{"errore": "richiesta non ammessa"}', "application/json")
                traccia = _traccia()
                passi = traccia.istantanea() if traccia else []
                corpo = json.dumps({"passi": passi, "conferma": _CONFERMA["azione"]}, ensure_ascii=False).encode("utf-8")
                return self._invia(200, corpo, "application/json")
            if self.path in STATICI:  # solo i file di questo elenco: niente percorsi costruiti dall'URL
                file, tipo = STATICI[self.path]
                return self._invia(200, (STATICA / file).read_bytes(), tipo)
            self._invia(404, b"Non trovato", "text/plain; charset=utf-8")

        def do_POST(self):  # noqa: N802 - nome imposto da http.server
            """Richieste POST: a /domanda la domanda (risponde con la risposta), a /conferma la risposta del pop-up."""
            if self.path not in ("/domanda", "/conferma"):
                return self._invia(404, b"Non trovato", "text/plain; charset=utf-8")
            if not self._dalla_nostra_pagina():
                return self._invia(403, b'{"errore": "richiesta non ammessa"}', "application/json")
            lunghezza = min(int(self.headers.get("Content-Length", 0)), 20_000)  # mai più di 20.000 byte
            try:
                dati = json.loads(self.rfile.read(lunghezza))
                if self.path == "/conferma":
                    risposta = dati.get("risposta") if isinstance(dati, dict) else None
                    return self._conferma(risposta)  # una di RISPOSTE: tutto il resto è no
                domanda = str(dati["domanda"]).strip()
            except (ValueError, KeyError, TypeError):
                return self._invia(400, b'{"errore": "richiesta non valida"}', "application/json")
            corpo = _rispondi_catturando(rispondi, domanda)  # la risposta, l'output stampato e i passi della traccia
            self._invia(200, json.dumps(corpo, ensure_ascii=False).encode("utf-8"), "application/json")

        def _conferma(self, risposta):
            """La risposta al pop-up: 409 se nessuno stava aspettando una conferma."""
            if not _rispondi_conferma(risposta):
                return self._invia(409, b'{"errore": "nessuna conferma in attesa"}', "application/json")
            self._invia(200, b'{"ok": true}', "application/json")

        def _host_nostro(self) -> bool:
            """La richiesta è indirizzata a questo server per nome e porta, non a un altro sito."""
            porta = self.server.server_port
            return self.headers.get("Host") in (f"{INDIRIZZO}:{porta}", f"localhost:{porta}")

        def _dalla_nostra_pagina(self) -> bool:
            """Accetta solo richieste JSON fatte dalla nostra pagina, non da altri siti aperti nel browser."""
            json_ok = self.headers.get("Content-Type", "").startswith("application/json")
            return self._host_nostro() and json_ok

        def _invia(self, stato, corpo, tipo):
            """Manda la risposta HTTP: codice di stato, intestazioni e corpo."""
            self.send_response(stato)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

        def log_message(self, *argomenti):  # niente righe di log del server nel terminale: resta leggibile la chat
            pass

    return Gestore
