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


# --- leggi_pdf di 07_assistente.py: il file chiede il login appena parte, quindi la funzione
# si prende dal sorgente e si esegue da sola, con la cartella dei PDF in una cartella temporanea.

def _pdf(testo: str) -> bytes:
    """Un PDF minimo di una pagina con una riga di testo (solo ASCII)."""
    contenuto = f"BT /F1 12 Tf 72 720 Td ({testo}) Tj ET".encode()
    oggetti = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
               b"/Resources << /Font << /F1 5 0 R >> >> >>",
               b"<< /Length %d >>\nstream\n" % len(contenuto) + contenuto + b"\nendstream",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    pdf, posizioni = b"%PDF-1.4\n", []
    for numero, oggetto in enumerate(oggetti, 1):
        posizioni.append(len(pdf))
        pdf += b"%d 0 obj\n" % numero + oggetto + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(oggetti) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % p for p in posizioni)
    return pdf + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(oggetti) + 1, xref)


def _leggi_pdf(cartella: Path):
    import json

    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    albero = _albero("lezione4/07_assistente.py")
    nodo = next(n for n in albero.body if isinstance(n, ast.FunctionDef) and n.name == "leggi_pdf")
    spazio = {"CARTELLA_PDF": cartella, "Path": Path, "json": json, "PdfReader": PdfReader,
              "PdfReadError": PdfReadError}
    exec(compile(ast.Module(body=[nodo], type_ignores=[]), "07_assistente.py", "exec"), spazio)
    return spazio["leggi_pdf"]


def test_leggi_pdf_restituisce_il_testo(tmp_path):
    import json

    (tmp_path / "circolare.pdf").write_bytes(_pdf("Ciao Ada, ecco la circolare"))
    risultato = json.loads(_leggi_pdf(tmp_path)("circolare.pdf"))
    assert risultato["nome"] == "circolare.pdf"
    assert "Ciao Ada, ecco la circolare" in risultato["testo"]


def test_leggi_pdf_non_esce_dalla_cartella(tmp_path):
    import json

    cartella = tmp_path / "documenti"
    cartella.mkdir()
    (tmp_path / "segreto.pdf").write_bytes(_pdf("non devi leggermi"))
    risultato = json.loads(_leggi_pdf(cartella)("../segreto.pdf"))
    assert "errore" in risultato and "non devi leggermi" not in json.dumps(risultato)


def test_leggi_pdf_elenca_quelli_disponibili(tmp_path):
    import json

    (tmp_path / "circolare.pdf").write_bytes(_pdf("ok"))
    (tmp_path / "appunti.txt").write_text("non sono un PDF")
    risultato = json.loads(_leggi_pdf(tmp_path)("appunti.txt"))
    assert risultato["disponibili"] == ["circolare.pdf"]


def test_leggi_pdf_rovinato_non_si_blocca(tmp_path):
    import json

    (tmp_path / "rotto.pdf").write_bytes(b"questo non e' un PDF")
    assert "errore" in json.loads(_leggi_pdf(tmp_path)("rotto.pdf"))


def test_assistente_offre_leggi_pdf():
    testo = _testo("lezione4/07_assistente.py")
    assert '"name": "leggi_pdf"' in testo and "LEGGI_PDF]" in testo


def test_assistente_controlla_i_permessi_prima_di_eseguire():
    testo = _testo("lezione4/07_assistente.py")
    assert "import permessi" in testo
    controllo = testo.index("permessi.controlla(")
    assert controllo < testo.index("cerca_documenti(argomenti"), "il permesso si controlla prima di eseguire"
    assert controllo < testo.index("registro.chiama(")
