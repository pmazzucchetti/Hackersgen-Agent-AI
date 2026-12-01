"""Controlli sulla struttura dei file delle lezioni, letti come codice senza eseguirli."""

import ast
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent


def _albero(percorso: str) -> ast.Module:
    """Il file di una lezione trasformato in albero sintattico (AST)."""
    return ast.parse((RADICE / percorso).read_text(encoding="utf-8"))


def _moduli_importati(albero: ast.Module) -> set[str]:
    """I nomi dei moduli importati con `import x` o `from x import y`."""
    nomi = set()
    for nodo in ast.walk(albero):
        if isinstance(nodo, ast.Import):
            nomi.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nomi.add(nodo.module)
    return nomi


def _attributi_usati(albero: ast.Module) -> set[str]:
    """Tutti gli attributi letti nel file, per esempio `usage.prompt_tokens` → "prompt_tokens"."""
    return {nodo.attr for nodo in ast.walk(albero) if isinstance(nodo, ast.Attribute)}


def test_prima_chiamata_non_usa_config():
    albero = _albero("lezione3/01_prima_chiamata.py")
    importati = _moduli_importati(albero)
    assert "config" not in importati
    assert "openai" in importati


def test_prima_chiamata_mostra_token_in_e_out():
    attributi = _attributi_usati(_albero("lezione3/01_prima_chiamata.py"))
    assert {"prompt_tokens", "completion_tokens"} <= attributi


def test_chat_usa_config_chat():
    albero = _albero("lezione3/02_chat.py")
    funzioni = {nodo.name for nodo in ast.walk(albero) if isinstance(nodo, ast.FunctionDef)}
    chiamate = {
        f"{nodo.func.value.id}.{nodo.func.attr}"
        for nodo in ast.walk(albero)
        if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute) and isinstance(nodo.func.value, ast.Name)
    }
    assert "rispondi" in funzioni
    assert "config.chat" in chiamate


def _carica_lezione(percorso: str, monkeypatch):
    """Importa il file di una lezione senza controllare il modello e senza aprire la chat."""
    import importlib.util
    import sys

    sys.path.insert(0, str(RADICE))
    import config

    monkeypatch.setattr(config, "controlla_modello", lambda *_: None)
    monkeypatch.setattr(config, "chat", lambda *_, **__: None)
    specifica = importlib.util.spec_from_file_location("lezione", RADICE / percorso)
    modulo = importlib.util.module_from_spec(specifica)
    specifica.loader.exec_module(modulo)
    return modulo, config


def test_contesto_app_contiene_i_dati_dell_app(monkeypatch):
    lezione, config = _carica_lezione("lezione3/04_contesto.py", monkeypatch)
    contesto = lezione.contesto_app()
    for atteso in (config.UTENTE, "4B", config.CITTA, config.DATA_DI_OGGI, config.ORA_DI_OGGI, "storia"):
        assert atteso in contesto
    assert lezione.SYSTEM_PROMPT.startswith(lezione.CHI_SEI)


# --- lezione 4: login e percorsi ---------------------------------------------------------

CON_LOGIN = ["lezione4/05_login.py", "lezione4/06_autonomo.py", "lezione4/07_assistente.py"]


def _testo(percorso: str) -> str:
    return (RADICE / percorso).read_text(encoding="utf-8")


def test_login_non_scrive_utente_nel_prompt():
    for percorso in ("lezione4/05_login.py", "lezione4/07_assistente.py"):
        assert "(utente:" not in _testo(percorso), percorso


def test_ruoli_scrive_utente_nel_prompt():
    assert "(utente:" in _testo("lezione4/04_ruoli.py")  # il passo con il difetto: l'utente lo scrive il modello


def test_login_usa_accedi():
    for percorso in CON_LOGIN:
        assert "accedi" in _attributi_usati(_albero(percorso)), percorso


def test_login_usa_getpass():
    for percorso in ("lezione4/05_login.py", "lezione4/07_assistente.py"):
        assert "getpass" in _moduli_importati(_albero(percorso)), percorso


def test_percorsi_dalla_radice():
    for percorso in ("lezione4/04_ruoli.py", *CON_LOGIN):
        testo = _testo(percorso)
        assert 'Path("scuola"' not in testo and 'open("registro.log"' not in testo, percorso
    assert "RADICE" in _attributi_usati(_albero("lezione4/07_assistente.py"))


def test_autonomo_senza_cambia_voto():
    albero = _albero("lezione4/06_autonomo.py")
    tupla = next(nodo for nodo in ast.walk(albero) if isinstance(nodo, ast.Tuple)
                 and all(isinstance(e, ast.Constant) for e in nodo.elts) and "voti" in [e.value for e in nodo.elts])
    assert "cambia_voto" not in [e.value for e in tupla.elts]


def test_config_radice_e_la_cartella_della_repo():
    import config

    assert (config.RADICE / "scuola" / "regolamento.md").exists()
