"""I permessi degli strumenti: le regole di permessi.json e la conferma di chi usa l'assistente."""

import json
import sys
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))

import config  # noqa: E402
import permessi  # noqa: E402

REGOLE = {"allow": ["voti", "verifiche"], "ask": ["cambia_voto"], "deny": ["cancella_tutto", "verifiche"]}


@pytest.mark.parametrize("strumento, attesa", [
    ("voti", "allow"),
    ("cambia_voto", "ask"),
    ("cancella_tutto", "deny"),
    ("verifiche", "deny"),       # in allow e in deny: vince deny
    ("strumento_nuovo", "ask"),  # non è in nessun elenco: si chiede
])
def test_regola(strumento, attesa):
    assert permessi.regola(strumento, REGOLE) == attesa


def test_senza_file_si_chiede_tutto(tmp_path):
    regole = permessi.carica(tmp_path / "non_esiste.json")
    assert permessi.regola("voti", regole) == "ask"


def test_carica_legge_permissions(tmp_path):
    file = tmp_path / "permessi.json"
    file.write_text(json.dumps({"permissions": REGOLE}), encoding="utf-8")
    assert permessi.carica(file) == REGOLE


def _mai_chiamata(azione):
    raise AssertionError("per allow e deny non si chiede niente a nessuno")


def test_allow_esegue_senza_chiedere():
    assert permessi.controlla("voti", {}, REGOLE, chiedi=_mai_chiamata) is None


def test_deny_blocca_senza_chiedere():
    assert "permessi.json" in permessi.controlla("cancella_tutto", {}, REGOLE, chiedi=_mai_chiamata)


def test_ask_chiede_e_mostra_strumento_e_argomenti():
    chieste = []
    esito = permessi.controlla("cambia_voto", {"studente": "marco", "voto": 9}, REGOLE,
                               chiedi=lambda azione: chieste.append(azione) or "si")
    assert esito is None
    assert chieste == ['cambia_voto {"studente": "marco", "voto": 9}']


def test_ask_negato_dice_che_ha_negato_l_utente():
    esito = permessi.controlla("cambia_voto", {}, REGOLE, chiedi=lambda azione: "no")
    assert "negato" in esito and "utente" in esito


@pytest.mark.parametrize("risposta", [True, "SI", "s", None, ""])
def test_ask_vale_solo_si_o_sempre(risposta):
    assert permessi.controlla("cambia_voto", {}, REGOLE, chiedi=lambda azione: risposta) is not None


def test_consenti_sempre_sposta_lo_strumento_in_allow(tmp_path):
    file = tmp_path / "permessi.json"
    file.write_text(json.dumps({"permissions": REGOLE, "altro": 1}), encoding="utf-8")
    assert permessi.controlla("cambia_voto", {}, chiedi=lambda azione: "sempre", percorso=file) is None
    salvato = json.loads(file.read_text(encoding="utf-8"))
    assert permessi.regola("cambia_voto", salvato["permissions"]) == "allow"
    assert "cambia_voto" not in salvato["permissions"]["ask"]
    assert salvato["altro"] == 1 and salvato["permissions"]["deny"] == REGOLE["deny"]
    assert permessi.controlla("cambia_voto", {}, chiedi=_mai_chiamata, percorso=file) is None  # non chiede più


def test_consenti_sempre_senza_file_lo_crea(tmp_path):
    file = tmp_path / "permessi.json"
    permessi.controlla("cambia_voto", {}, chiedi=lambda azione: "sempre", percorso=file)
    assert permessi.regola("cambia_voto", permessi.carica(file)) == "allow"


def test_permessi_json_della_repo():
    regole = permessi.carica()
    assert permessi.regola("voti", regole) == "allow"
    assert permessi.regola("cambia_voto", regole) == "ask"
    strumenti = {"verifiche", "compiti", "voti", "cambia_voto", "sportelli", "prenota_sportello",
                 "cerca_documenti", "leggi_pdf"}
    elencati = set(regole["allow"]) | set(regole["ask"]) | set(regole["deny"])
    assert strumenti <= elencati, "ogni strumento del 07 ha la sua regola, nessuno resta al valore di partenza"


@pytest.mark.parametrize("scritto, attesa", [("s", "si"), ("sì", "si"), ("SI", "si"), ("sempre", "sempre"),
                                             ("", "no"), ("n", "no"), ("forse", "no")])
def test_conferma_nel_terminale(monkeypatch, scritto, attesa):
    monkeypatch.setattr(sys, "argv", ["07_assistente.py"])
    monkeypatch.setattr("builtins.input", lambda domanda: scritto)
    assert config.conferma("cambia_voto {}") == attesa


def test_conferma_senza_tastiera_nega(monkeypatch):
    def fine_input(domanda):
        raise EOFError

    monkeypatch.setattr(sys, "argv", ["07_assistente.py"])
    monkeypatch.setattr("builtins.input", fine_input)
    assert config.conferma("cambia_voto {}") == "no"


def test_permessi_installato_come_config_e_registro():
    import tomllib

    progetto = tomllib.loads((RADICE / "pyproject.toml").read_text(encoding="utf-8"))
    assert "permessi" in progetto["tool"]["setuptools"]["py-modules"]
