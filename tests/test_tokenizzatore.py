"""Il tokenizzatore del playground: dal testo ai token, come li conta il modello."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playground import tokenizzatore  # noqa: E402

# Un vocabolario minuscolo, nello stesso formato di Ollama: i byte sono scritti con la mappa
# "byte → carattere" dei tokenizzatori GPT-2 (lo spazio diventa "Ġ", l'a capo "Ċ").
MERGES = ["c i", "a o", "ci ao", "Ġ m", "Ġm o", "Ġmo n", "Ġmon d", "Ġmond o"]


def _tokenizzatore():
    return tokenizzatore.Tokenizzatore(MERGES)


def test_unisce_i_pezzi_secondo_le_regole():
    assert _tokenizzatore().pezzi("ciao mondo") == ["ciao", " mondo"]


def test_senza_regole_restano_i_singoli_caratteri():
    assert _tokenizzatore().pezzi("xy") == ["x", "y"]


def test_i_segnaposto_sono_un_token_solo():
    assert _tokenizzatore().pezzi("<|im_start|>ciao<|im_end|>") == ["<|im_start|>", "ciao", "<|im_end|>"]


def test_accenti_e_a_capo_si_ricompongono():
    pezzi = _tokenizzatore().pezzi("è\nok")
    assert "".join(pezzi) == "è\nok"


def test_testo_della_chat_come_lo_riceve_il_modello():
    messaggi = [{"role": "system", "content": "Sei Ada."}, {"role": "user", "content": "ciao"}]
    assert tokenizzatore.testo_chat(messaggi) == (
        "<|im_start|>system\nSei Ada.<|im_end|>\n<|im_start|>user\nciao<|im_end|>\n<|im_start|>assistant\n")


def test_testo_della_chat_non_si_ricostruisce_con_gli_strumenti():
    assert tokenizzatore.testo_chat([{"role": "user", "content": "ciao"}], strumenti=["voti"]) is None
    assert tokenizzatore.testo_chat([{"role": "tool", "content": "[]", "tool_call_id": "c1"}]) is None
    assert tokenizzatore.testo_chat([{"role": "assistant", "content": None, "tool_calls": []}]) is None
