"""Il registro con il login: chi sei lo dice il token, cosa puoi fare la tabella dei permessi."""

import asyncio
import json

import pytest
from mcp import Client

import accesso
import dati
import server
import server_login

PASSWORD = {"luca": "luca-4b", "prof.rossi": "rossi-prof"}


@pytest.fixture(autouse=True)
def stato_pulito(tmp_path, monkeypatch):
    monkeypatch.setattr(dati, "STATO_FILE", tmp_path / "stato.json")
    monkeypatch.delenv("REGISTRO_TOKEN", raising=False)


def collegato(monkeypatch, utente):
    monkeypatch.setenv("REGISTRO_TOKEN", accesso.login(utente, PASSWORD[utente]))


def chiama(strumento: str, **argomenti):
    async def run():
        async with Client(server_login.server) as client:
            return await client.call_tool(strumento, argomenti)

    risultato = asyncio.run(run())
    if risultato.is_error:
        return {"errore": risultato.content[0].text}
    contenuto = risultato.structured_content
    if contenuto is None:
        return json.loads(risultato.content[0].text)
    return contenuto["result"] if set(contenuto) == {"result"} else contenuto


def voto_di(studente, materia):
    return next(v["voto"] for v in dati.carica_stato()["voti"][studente] if v["materia"] == materia)


def test_strumenti_senza_utente():
    async def run():
        async with Client(server_login.server) as client:
            return (await client.list_tools()).tools

    strumenti = asyncio.run(run())
    assert {s.name for s in strumenti} == {"verifiche", "compiti", "voti", "cambia_voto", "sportelli",
                                           "prenota_sportello"}
    for strumento in strumenti:
        assert "utente" not in strumento.input_schema.get("properties", {}), strumento.name


def test_senza_token_nega_tutto():
    for strumento, argomenti in [("verifiche", {}), ("voti", {}), ("sportelli", {}),
                                 ("cambia_voto", {"studente": "luca", "materia": "matematica", "voto": 9})]:
        assert "Accesso non valido" in chiama(strumento, **argomenti)["errore"], strumento


def test_token_falso_nega_tutto(monkeypatch):
    monkeypatch.setenv("REGISTRO_TOKEN", "inventato")
    assert "Accesso non valido" in chiama("verifiche")["errore"]


def test_token_dopo_azzera_nega(monkeypatch):
    collegato(monkeypatch, "luca")
    dati.azzera()
    assert "rifai il login" in chiama("verifiche")["errore"]


def test_studente_non_cambia_voto(monkeypatch):
    assert server.CONTROLLA_PERMESSI is False  # vale anche con l'interruttore del server aperto spento
    collegato(monkeypatch, "luca")
    risposta = chiama("cambia_voto", studente="luca", materia="matematica", voto=9)
    assert "Permesso negato" in risposta["errore"]
    assert voto_di("luca", "matematica") == 6


def test_professore_cambia_voto(monkeypatch):
    collegato(monkeypatch, "prof.rossi")
    assert chiama("cambia_voto", studente="luca", materia="matematica", voto=9)["fatto"] is True
    assert voto_di("luca", "matematica") == 9


def test_studente_vede_solo_i_suoi_voti(monkeypatch):
    collegato(monkeypatch, "luca")
    assert any(v["materia"] == "matematica" for v in chiama("voti"))
    assert chiama("voti", studente="luca") == chiama("voti")
    assert "Permesso negato" in chiama("voti", studente="marco")["errore"]


def test_professore_vede_i_voti_di_tutti(monkeypatch):
    collegato(monkeypatch, "prof.rossi")
    assert isinstance(chiama("voti", studente="marco"), list)


def test_prenota_come_utente_del_token(monkeypatch):
    collegato(monkeypatch, "luca")
    assert chiama("prenota_sportello", materia="matematica", data="2026-12-02")["fatto"] is True
    sportello = next(s for s in dati.carica_stato()["sportelli"]
                     if s["materia"] == "matematica" and s["data"] == "2026-12-02")
    assert "luca" in sportello["iscritti"]


def test_argomento_utente_ignorato(monkeypatch):
    collegato(monkeypatch, "luca")
    chiama("cambia_voto", utente="prof.rossi", studente="luca", materia="matematica", voto=9)
    assert voto_di("luca", "matematica") == 6


def test_messaggio_di_permesso_negato_in_buon_italiano(monkeypatch):
    collegato(monkeypatch, "luca")
    risposta = chiama("cambia_voto", studente="luca", materia="matematica", voto=9)
    assert risposta["errore"] == "Permesso negato: cambia_voto non è consentita a uno studente"
