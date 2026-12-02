"""La chat nel browser: risponde con la funzione della lezione e rifiuta le richieste di altri siti."""

import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playground import interfaccia  # noqa: E402


@pytest.fixture
def server():
    def rispondi(domanda):
        print(f"  [strumento: eco {domanda}]")
        return f"Hai chiesto: {domanda}"

    srv = interfaccia._server_libero(interfaccia._gestore(rispondi, "Ada"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()
    srv.server_close()


def _post(url, corpo, tipo="application/json"):
    richiesta = urllib.request.Request(url + "/domanda", data=corpo, headers={"Content-Type": tipo})
    with urllib.request.urlopen(richiesta, timeout=5) as risposta:
        return json.loads(risposta.read())


def test_pagina_con_il_nome(server):
    with urllib.request.urlopen(server, timeout=5) as risposta:
        assert '"Ada"' in risposta.read().decode()


def test_domanda_risposta_e_dietro_le_quinte(server):
    dati = _post(server, json.dumps({"domanda": "ciao"}).encode())
    assert dati["risposta"] == "Hai chiesto: ciao"
    assert dati["dietro"] == ["[strumento: eco ciao]"]


def test_rifiuta_richieste_non_json(server):
    with pytest.raises(urllib.error.HTTPError) as errore:
        _post(server, b'{"domanda": "ciao"}', tipo="text/plain")
    assert errore.value.code == 403


def test_richiesta_non_valida(server):
    with pytest.raises(urllib.error.HTTPError) as errore:
        _post(server, b"non json")
    assert errore.value.code == 400


def _get(url):
    with urllib.request.urlopen(url, timeout=5) as risposta:
        return risposta.headers.get("Content-Type"), risposta.read()


def test_pagina_con_il_modello(server):
    import config

    _, pagina = _get(server)
    assert config.MODELLO in pagina.decode()


def test_file_statici(server):
    assert _get(server + "/stile.css")[0].startswith("text/css")
    assert _get(server + "/app.js")[0].startswith("text/javascript")
    tipo, font = _get(server + "/font/Orbitron.ttf")
    assert tipo == "font/ttf" and len(font) > 10_000


@pytest.mark.parametrize("percorso", ["/../config.py", "/font/../../config.py", "/static/app.js", "/index.html"])
def test_percorsi_fuori_elenco(server, percorso):
    with pytest.raises(urllib.error.HTTPError) as errore:
        _get(server + percorso)
    assert errore.value.code == 404


def test_get_traccia_restituisce_il_turno(server):
    tipo, corpo = _get(server + "/traccia")
    assert tipo.startswith("application/json")
    assert isinstance(json.loads(corpo)["passi"], list)


def test_get_traccia_host_sbagliato(server):
    richiesta = urllib.request.Request(server + "/traccia", headers={"Host": "evil.example"})
    with pytest.raises(urllib.error.HTTPError) as errore:
        urllib.request.urlopen(richiesta, timeout=5)
    assert errore.value.code == 403


def test_una_domanda_alla_volta():
    import time

    attive, massimo = [0], [0]

    def rispondi_lenta(domanda):
        attive[0] += 1
        massimo[0] = max(massimo[0], attive[0])
        time.sleep(0.2)
        attive[0] -= 1
        return domanda

    srv = interfaccia._server_libero(interfaccia._gestore(rispondi_lenta, "Ada"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    risposte = []
    fili = [threading.Thread(target=lambda d=d: risposte.append(_post(url, json.dumps({"domanda": d}).encode())))
            for d in ("uno", "due")]
    for filo in fili:
        filo.start()
    for filo in fili:
        filo.join()
    srv.shutdown()
    srv.server_close()
    assert massimo[0] == 1
    assert sorted(r["risposta"] for r in risposte) == ["due", "uno"]


# --- la conferma nel browser: il programma aspetta, la pagina mostra il pop-up e risponde


def _post_conferma(url, corpo):
    richiesta = urllib.request.Request(url + "/conferma", data=json.dumps(corpo).encode(),
                                       headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(richiesta, timeout=5) as risposta:
        return json.loads(risposta.read())


def _aspetta_la_richiesta(url):
    import time

    for _ in range(100):
        _, corpo = _get(url + "/traccia")
        if json.loads(corpo).get("conferma"):
            return json.loads(corpo)["conferma"]
        time.sleep(0.02)
    raise AssertionError("la richiesta di conferma non è mai arrivata alla pagina")


@pytest.mark.parametrize("corpo, atteso", [
    ({"risposta": "si"}, "si"),
    ({"risposta": "sempre"}, "sempre"),
    ({"risposta": "no"}, "no"),
    ({"risposta": "forse"}, "no"),  # solo le risposte previste: tutto il resto è no
    ({"consenti": True}, "no"),
])
def test_conferma_dal_browser(server, corpo, atteso):
    esiti = []
    attesa = threading.Thread(target=lambda: esiti.append(interfaccia.chiedi_conferma("cambia_voto {}")))
    attesa.start()
    assert _aspetta_la_richiesta(server) == "cambia_voto {}"
    _post_conferma(server, corpo)
    attesa.join(timeout=5)
    assert esiti == [atteso]
    _, corpo = _get(server + "/traccia")
    assert not json.loads(corpo).get("conferma")  # dopo la risposta il pop-up sparisce


def test_conferma_senza_risposta_nega():
    assert interfaccia.chiedi_conferma("cambia_voto {}", attesa=0.05) == "no"


def test_conferma_senza_richiesta_in_corso(server):
    with pytest.raises(urllib.error.HTTPError) as errore:
        _post_conferma(server, {"risposta": "si"})
    assert errore.value.code == 409


def test_conferma_con_un_corpo_che_non_e_un_oggetto(server):
    with pytest.raises(urllib.error.HTTPError) as errore:
        _post_conferma(server, ["sempre"])
    assert errore.value.code == 409  # nessuna conferma in attesa, e il server non si rompe
