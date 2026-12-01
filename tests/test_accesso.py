"""Il servizio di accesso: login con password, token con scadenza."""

from pathlib import Path

import pytest

import accesso
import dati

PASSWORD = {"luca": "luca-4b", "giulia": "giulia-4b", "marco": "marco-4b", "prof.rossi": "rossi-prof"}


@pytest.fixture(autouse=True)
def stato_pulito(tmp_path, monkeypatch):
    monkeypatch.setattr(dati, "STATO_FILE", tmp_path / "stato.json")


def test_login_giusto_da_un_token():
    token = accesso.login("luca", "luca-4b")
    assert isinstance(token, str) and len(token) >= 32


def test_login_di_tutti_gli_utenti():
    for utente, password in PASSWORD.items():
        assert accesso.verifica(accesso.login(utente, password)) == utente


def test_login_password_sbagliata():
    assert accesso.login("luca", "rossi-prof") is None


def test_login_utente_sconosciuto():
    assert accesso.login("pippo", "luca-4b") is None


def test_login_nome_normalizzato():
    assert accesso.verifica(accesso.login(" Luca ", "luca-4b")) == "luca"


def test_verifica_token_sconosciuto():
    assert accesso.verifica("non-esiste") is None
    assert accesso.verifica(None) is None
    assert accesso.verifica("") is None


def test_verifica_token_scaduto(monkeypatch):
    token = accesso.login("luca", "luca-4b")
    adesso = accesso.time.time()
    monkeypatch.setattr(accesso.time, "time", lambda: adesso + accesso.DURATA + 1)
    assert accesso.verifica(token) is None


def test_azzera_cancella_le_sessioni():
    token = accesso.login("luca", "luca-4b")
    dati.azzera()
    assert accesso.verifica(token) is None


def test_token_non_salvato_in_chiaro():
    token = accesso.login("luca", "luca-4b")
    assert token not in dati.STATO_FILE.read_text(encoding="utf-8")


def test_nessuna_password_in_chiaro():
    scuola = Path(dati.__file__).parent
    testo = (scuola / "dati.py").read_text(encoding="utf-8") + (scuola / "accesso.py").read_text(encoding="utf-8")
    for password in PASSWORD.values():
        assert password not in testo


def test_importabile_dai_file_delle_lezioni():
    import subprocess
    import sys

    radice = Path(dati.__file__).parent.parent
    esito = subprocess.run([sys.executable, "-c", "from scuola import accesso"], cwd=radice,
                           capture_output=True, text=True)
    assert esito.returncode == 0, esito.stderr


def test_token_valido_per_tutta_una_lezione(monkeypatch):
    token = accesso.login("luca", "luca-4b")
    adesso = accesso.time.time()
    monkeypatch.setattr(accesso.time, "time", lambda: adesso + 3 * 3600)  # una lezione lunga, più i compiti
    assert accesso.verifica(token) == "luca"
