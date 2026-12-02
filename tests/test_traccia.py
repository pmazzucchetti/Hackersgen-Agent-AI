"""Il tracciamento del playground: i passi di una domanda e il registro di ogni strumento eseguito."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playground import traccia  # noqa: E402


@pytest.fixture(autouse=True)
def traccia_pulita():
    traccia.AVVIO.clear()
    traccia.REGISTRO.clear()
    traccia._INDICE.clear()
    traccia._TOKENIZZATORE = None  # nei test nessuna lettura da Ollama, salvo dove serve
    traccia._stato.update(domanda=None, chiamate={}, risultati_visti=set(), logprobs=True)
    yield


def _risposta(contenuto=None, chiamate=None):
    messaggio = NS(content=contenuto, tool_calls=chiamate,
                   model_dump=lambda **_: {"role": "assistant", "content": contenuto})
    return NS(choices=[NS(message=messaggio)], usage=NS(prompt_tokens=10, completion_tokens=2))


def _chiamata(id_, nome, argomenti):
    return NS(id=id_, function=NS(name=nome, arguments=json.dumps(argomenti)))


def test_turno_con_strumento_e_risposta():
    risposte = iter([_risposta(chiamate=[_chiamata("c1", "voti", {"utente": "luca"})]),
                     _risposta(contenuto="Hai 6 in matematica")])
    crea = traccia._avvolgi_modello(lambda **_: next(risposte))
    traccia.nuovo_turno("i miei voti?")
    crea(messages=[{"role": "user", "content": "i miei voti?"}], tools=[{"function": {"name": "voti"}}])
    crea(messages=[{"role": "user", "content": "i miei voti?"},
                   {"role": "tool", "tool_call_id": "c1", "content": '{"errore": "no"}'}])
    tipi = [p["tipo"] for p in traccia.TURNO]
    assert tipi == ["modello", "strumento", "modello"]
    assert traccia.TURNO[1]["errore"] is True
    assert traccia.TURNO[0]["token"] == {"in": 10, "out": 2}
    assert traccia.REGISTRO[0]["strumento"] == "voti"
    assert traccia.REGISTRO[0]["esito"] == "rifiutato: no"
    assert traccia.REGISTRO[0]["domanda"] == "i miei voti?"



@pytest.mark.parametrize("negato", ["Permesso negato: l'utente non ha consentito cambia_voto",
                                    "Permesso negato: cambia_voto è vietato in permessi.json"])
def test_strumento_bloccato_dai_permessi(negato):
    risposte = iter([_risposta(chiamate=[_chiamata("c1", "cambia_voto", {"studente": "marco", "voto": 9})]),
                     _risposta(contenuto="Non posso")])
    crea = traccia._avvolgi_modello(lambda **_: next(risposte))
    traccia.nuovo_turno("metti 9 a marco")
    crea(messages=[{"role": "user", "content": "metti 9 a marco"}], tools=[{"function": {"name": "cambia_voto"}}])
    crea(messages=[{"role": "user", "content": "metti 9 a marco"},
                   {"role": "tool", "tool_call_id": "c1", "content": json.dumps({"errore": negato})}])
    span = traccia.TURNO[1]
    assert span["errore"] is True
    assert span["dettaglio"]["negato"] == negato  # la pagina scrive "permesso negato", non "esegue"


def test_errore_dello_strumento_non_e_un_permesso_negato():
    risposte = iter([_risposta(chiamate=[_chiamata("c1", "leggi_pdf", {"nome": "x.pdf"})]), _risposta(contenuto="ok")])
    crea = traccia._avvolgi_modello(lambda **_: next(risposte))
    traccia.nuovo_turno("leggi x.pdf")
    crea(messages=[{"role": "user", "content": "leggi x.pdf"}], tools=[{"function": {"name": "leggi_pdf"}}])
    crea(messages=[{"role": "user", "content": "leggi x.pdf"},
                   {"role": "tool", "tool_call_id": "c1", "content": '{"errore": "PDF non trovato: x.pdf"}'}])
    assert "negato" not in traccia.TURNO[1]["dettaglio"]

def test_passi_prima_della_prima_domanda_vanno_in_avvio():
    elenco = traccia._avvolgi_elenco(lambda: [{"function": {"name": "voti"}}])
    elenco()
    assert traccia.AVVIO and traccia.AVVIO[0]["tipo"] == "mcp"


def test_chiamata_mcp_mostra_la_richiesta_json_rpc():
    chiama = traccia._avvolgi_mcp(lambda nome, argomenti: '{"fatto": true}')
    traccia.nuovo_turno("prenota")
    assert chiama("prenota_sportello", {"materia": "storia"}) == '{"fatto": true}'
    richiesta = traccia.TURNO[-1]["dettaglio"]["richiesta"]
    assert richiesta["method"] == "tools/call" and richiesta["params"]["name"] == "prenota_sportello"


TOKEN = "Xk3vQ9-segreto-di-quarantatre-caratteri-ab"


def _registro_con_login(monkeypatch, token=TOKEN):
    server = NS(args=["/repo/scuola/server_login.py"], env={"PATH": "/usr/bin", "REGISTRO_TOKEN": token})
    monkeypatch.setitem(sys.modules, "registro", NS(SERVER=server))


def test_chiamata_mcp_con_login_mostra_il_token_accorciato(monkeypatch):
    _registro_con_login(monkeypatch)
    chiama = traccia._avvolgi_mcp(lambda nome, argomenti: "[]")
    traccia.nuovo_turno("i miei voti?")
    chiama("voti", {})
    avvio = traccia.TURNO[-1]["dettaglio"]["avvio"]
    assert avvio["server"] == "scuola/server_login.py"
    assert avvio["REGISTRO_TOKEN"].startswith("Xk3vQ9")
    assert TOKEN not in json.dumps(traccia.TURNO[-1])  # mai intero: la traccia è un log come gli altri


def test_tools_list_con_login_mostra_il_token(monkeypatch):
    _registro_con_login(monkeypatch)
    traccia._avvolgi_elenco(lambda: [{"function": {"name": "voti"}}])()
    assert traccia.AVVIO[-1]["dettaglio"]["avvio"]["server"] == "scuola/server_login.py"


def test_server_aperto_niente_token_in_traccia(monkeypatch):
    server = NS(args=["/repo/scuola/server.py"], env=None)
    monkeypatch.setitem(sys.modules, "registro", NS(SERVER=server))
    traccia._avvolgi_mcp(lambda nome, argomenti: "[]")("voti", {"utente": "luca"})
    assert "avvio" not in traccia.AVVIO[-1]["dettaglio"]


def test_i_risultati_dei_turni_prima_non_si_ripetono():
    risposte = iter([_risposta(chiamate=[_chiamata("c1", "voti", {})]), _risposta(contenuto="ok"),
                     _risposta(contenuto="ancora ok")])
    crea = traccia._avvolgi_modello(lambda **_: next(risposte))
    conversazione = [{"role": "user", "content": "voti?"}]
    traccia.nuovo_turno("voti?")
    crea(messages=conversazione)
    conversazione.append({"role": "tool", "tool_call_id": "c1", "content": "[]"})
    crea(messages=conversazione)
    traccia.nuovo_turno("grazie")
    crea(messages=conversazione + [{"role": "user", "content": "grazie"}])
    assert len(traccia.REGISTRO) == 1
    assert [p["tipo"] for p in traccia.TURNO] == ["modello"]


def test_una_chiamata_mcp_non_compare_due_volte():
    risposte = iter([_risposta(chiamate=[_chiamata("c9", "voti", {"utente": "luca"})]), _risposta(contenuto="ok")])
    crea = traccia._avvolgi_modello(lambda **_: next(risposte))
    chiama = traccia._avvolgi_mcp(lambda nome, argomenti: "[]")
    traccia.nuovo_turno("voti?")
    conversazione = [{"role": "user", "content": "voti?"}]
    crea(messages=conversazione)
    chiama("voti", {"utente": "luca"})
    crea(messages=conversazione + [{"role": "tool", "tool_call_id": "c9", "content": "[]"}])
    assert [p["tipo"] for p in traccia.TURNO] == ["modello", "mcp", "modello"]
    assert len(traccia.REGISTRO) == 1


def _con_logprobs(risposta, pezzi):
    """Aggiunge a una risposta finta le probabilità dei token, nella forma dell'API: (token, logprob)."""
    alternative = [NS(token=f"alt{i}", logprob=-float(i + 1)) for i in range(5)]
    contenuto = [NS(token=tok, logprob=lp, top_logprobs=alternative) for tok, lp in pezzi]
    risposta.choices[0].logprobs = NS(content=contenuto)
    return risposta


def test_probabilita_dai_logprobs():
    risposta = _con_logprobs(_risposta(contenuto="Ciao!"), [("Ciao", 0.0), ("!", -0.6931)])
    probabilita = traccia._probabilita(risposta)
    assert [p["token"] for p in probabilita] == ["Ciao", "!"]
    assert probabilita[0]["p"] == 1.0
    assert probabilita[1]["p"] == 0.5
    assert len(probabilita[0]["alternative"]) == 5
    assert probabilita[0]["alternative"][0] == {"token": "alt0", "p": 0.368}


def test_niente_probabilita_con_gli_strumenti():
    ricevute = []

    def crea_finta(**opzioni):
        ricevute.append(opzioni)
        return _risposta(chiamate=[_chiamata("c1", "voti", {})])

    crea = traccia._avvolgi_modello(crea_finta)
    traccia.nuovo_turno("voti?")
    crea(messages=[{"role": "user", "content": "voti?"}], tools=[{"function": {"name": "voti"}}])
    assert "logprobs" not in ricevute[0]
    assert traccia.TURNO[0]["dettaglio"]["probabilita"] is None


def test_chiede_le_probabilita_senza_strumenti():
    ricevute = []

    def crea_finta(**opzioni):
        ricevute.append(opzioni)
        return _con_logprobs(_risposta(contenuto="ok"), [("ok", 0.0)])

    crea = traccia._avvolgi_modello(crea_finta)
    traccia.nuovo_turno("ciao")
    crea(messages=[{"role": "user", "content": "ciao"}])
    assert ricevute[0]["logprobs"] is True and ricevute[0]["top_logprobs"] == 5
    assert traccia.TURNO[0]["dettaglio"]["probabilita"][0]["token"] == "ok"


def test_provider_senza_logprobs():
    import httpx2
    import openai

    ricevute = []

    def crea_finta(**opzioni):
        ricevute.append(opzioni)
        if "logprobs" in opzioni:
            richiesta = httpx2.Request("POST", "http://modello")
            raise openai.BadRequestError("logprobs non supportati", response=httpx2.Response(400, request=richiesta),
                                         body=None)
        return _risposta(contenuto="ok")

    crea = traccia._avvolgi_modello(crea_finta)
    traccia.nuovo_turno("ciao")
    crea(messages=[{"role": "user", "content": "ciao"}])
    crea(messages=[{"role": "user", "content": "ciao"}])
    assert [("logprobs" in r) for r in ricevute] == [True, False, False]
    assert traccia.TURNO[0]["dettaglio"]["probabilita"] is None


def _embedding(vettori):
    """Una risposta finta del modello di embedding: un vettore per testo."""
    return NS(data=[NS(embedding=v) for v in vettori])


TESTI = ["## A\nprimo paragrafo", "## B\nsecondo paragrafo", "## C\nterzo paragrafo"]
VETTORI = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.6, 0.8, 0.0]]


def _indicizza_e_cerca(vettore_domanda):
    risposte = iter([_embedding(VETTORI), _embedding([vettore_domanda])])
    crea = traccia._avvolgi_embedding(lambda **_: next(risposte))
    crea(model="e", input=TESTI)
    traccia.nuovo_turno("domanda")
    crea(model="e", input=["domanda"])
    return traccia.TURNO[-1]["dettaglio"]["classifica"]


def test_indice_e_classifica():
    classifica = _indicizza_e_cerca([0.0, 1.0, 0.0])
    assert [c["titolo"] for c in classifica] == ["B", "C", "A"]
    assert classifica[0]["somiglianza"] == 1.0
    assert classifica[1]["somiglianza"] == 0.8
    assert classifica[0]["testo"] == TESTI[1]
    assert not any(c["passato"] for c in classifica)


def test_passato_al_modello():
    classifica = _indicizza_e_cerca([0.0, 1.0, 0.0])
    crea = traccia._avvolgi_modello(lambda **_: _risposta(contenuto="ok"))
    crea(messages=[{"role": "user", "content": f"Estratti:\n{TESTI[1]}\n\nDomanda: domanda"}])
    assert {c["titolo"]: c["passato"] for c in classifica} == {"A": False, "B": True, "C": False}


def test_senza_indice_niente_classifica():
    crea = traccia._avvolgi_embedding(lambda **_: _embedding([[1.0, 0.0]]))
    traccia.nuovo_turno("domanda")
    crea(model="e", input=["domanda"])
    assert "classifica" not in traccia.TURNO[-1]["dettaglio"]


def test_span_in_corso_visibile_durante_la_chiamata():
    visti = []

    def crea_finta(**_):
        visti.append((traccia.TURNO[-1]["stato"], traccia.TURNO[-1]["durata"]))
        return _risposta(contenuto="ok")

    crea = traccia._avvolgi_modello(crea_finta)
    traccia.nuovo_turno("ciao")
    crea(messages=[{"role": "user", "content": "ciao"}])
    assert visti == [("in_corso", None)]
    assert traccia.TURNO[-1]["stato"] == "fatto" and traccia.TURNO[-1]["durata"] is not None


def test_chiamata_fallita_resta_in_errore():
    def crea_finta(**_):
        raise RuntimeError("modello spento")

    crea = traccia._avvolgi_modello(crea_finta)
    traccia.nuovo_turno("ciao")
    with pytest.raises(RuntimeError):
        crea(messages=[{"role": "user", "content": "ciao"}])
    assert traccia.TURNO[-1]["stato"] == "errore"


def test_ordine_per_inizio():
    risposte = iter([_risposta(chiamate=[_chiamata("c1", "cerca_documenti", {"testo": "ritardo"})]),
                     _risposta(contenuto="alle 8:10")])
    crea = traccia._avvolgi_modello(lambda **_: next(risposte))
    embedding = traccia._avvolgi_embedding(lambda **_: _embedding([[1.0, 0.0]]))
    traccia.nuovo_turno("ritardo?")
    crea(messages=[{"role": "user", "content": "ritardo?"}], tools=[{"function": {"name": "cerca_documenti"}}])
    embedding(model="e", input=["ritardo"])  # eseguito dal codice della lezione dentro lo strumento
    crea(messages=[{"role": "user", "content": "ritardo?"},
                   {"role": "tool", "tool_call_id": "c1", "content": "Ritardi: entro le 8:10"}])
    assert [s["tipo"] for s in traccia.TURNO] == ["modello", "strumento", "embedding", "modello"]
    assert traccia.TURNO[1]["durata_stimata"] is True


def test_passati_solo_i_pezzi_della_domanda_in_corso():
    crea = traccia._avvolgi_modello(lambda **_: _risposta(contenuto="ok"))
    _indicizza_e_cerca([1.0, 0.0, 0.0])  # prima domanda: A è il più vicino
    storia = [{"role": "user", "content": f"Estratti:\n{TESTI[0]}\n\nDomanda: uno"}, {"role": "assistant", "content": "ok"}]
    crea(messages=storia)
    classifica = _indicizza_e_cerca([0.0, 1.0, 0.0])  # seconda domanda: B; A resta solo nella storia
    crea(messages=storia + [{"role": "user", "content": f"Estratti:\n{TESTI[1]}\n\nDomanda: due"}])
    assert {c["titolo"]: c["passato"] for c in classifica} == {"A": False, "B": True, "C": False}


def test_passati_anche_dentro_un_risultato_json():
    classifica = _indicizza_e_cerca([0.0, 1.0, 0.0])
    crea = traccia._avvolgi_modello(lambda **_: _risposta(contenuto="ok"))
    risultato = json.dumps([TESTI[1], TESTI[2]], ensure_ascii=False)  # come cerca_documenti in 07_assistente.py
    crea(messages=[{"role": "user", "content": "ritardo?"},
                   {"role": "assistant", "content": None, "tool_calls": []},
                   {"role": "tool", "tool_call_id": "c1", "content": risultato}])
    assert {c["titolo"]: c["passato"] for c in classifica} == {"A": False, "B": True, "C": True}


def _errore_api(classe, codice):
    """Un errore dell'API della libreria openai, con la risposta HTTP che lo accompagna."""
    import httpx2

    richiesta = httpx2.Request("POST", "http://modello")
    return classe("rifiutato", response=httpx2.Response(codice, request=richiesta), body=None)


def test_provider_che_rifiuta_i_logprobs_con_422():
    import openai

    def crea_finta(**opzioni):
        if "logprobs" in opzioni:
            raise _errore_api(openai.UnprocessableEntityError, 422)
        return _risposta(contenuto="ok")

    crea = traccia._avvolgi_modello(crea_finta)
    traccia.nuovo_turno("ciao")
    assert crea(messages=[{"role": "user", "content": "ciao"}]).choices[0].message.content == "ok"
    assert traccia._stato["logprobs"] is False


def test_errore_che_non_dipende_dai_logprobs():
    import openai

    def crea_finta(**_):
        raise _errore_api(openai.BadRequestError, 400)  # per esempio un contesto troppo lungo

    crea = traccia._avvolgi_modello(crea_finta)
    traccia.nuovo_turno("ciao")
    with pytest.raises(openai.BadRequestError):
        crea(messages=[{"role": "user", "content": "ciao"}])
    assert traccia._stato["logprobs"] is True


def test_logprob_mancante_non_rompe_la_chiamata():
    risposta = _risposta(contenuto="ok")
    risposta.choices[0].logprobs = NS(content=[NS(token="ok", logprob=None, top_logprobs=[])])
    crea = traccia._avvolgi_modello(lambda **_: risposta)
    traccia.nuovo_turno("ciao")
    assert crea(messages=[{"role": "user", "content": "ciao"}]) is risposta
    assert traccia.TURNO[-1]["dettaglio"]["probabilita"] is None


class _TokenizzatoreFinto:
    """Divide il testo in un numero fisso di pezzi, per controllare il confronto con il conteggio di Ollama."""

    def __init__(self, quanti):
        self.quanti = quanti
        self.chiamato = False

    def pezzi(self, testo):
        self.chiamato = True
        return [f"t{i}" for i in range(self.quanti)]


def test_token_in_ingresso_quando_il_conteggio_coincide():
    traccia._TOKENIZZATORE = _TokenizzatoreFinto(10)  # la risposta finta dice prompt_tokens=10
    crea = traccia._avvolgi_modello(lambda **_: _risposta(contenuto="ok"))
    traccia.nuovo_turno("ciao")
    crea(messages=[{"role": "user", "content": "ciao"}])
    assert traccia.TURNO[-1]["dettaglio"]["token_ingresso"] == [f"t{i}" for i in range(10)]


def test_niente_token_in_ingresso_se_il_conteggio_non_coincide():
    traccia._TOKENIZZATORE = _TokenizzatoreFinto(9)
    crea = traccia._avvolgi_modello(lambda **_: _risposta(contenuto="ok"))
    traccia.nuovo_turno("ciao")
    crea(messages=[{"role": "user", "content": "ciao"}])
    assert traccia.TURNO[-1]["dettaglio"]["token_ingresso"] is None


def test_niente_token_in_ingresso_con_gli_strumenti():
    finto = _TokenizzatoreFinto(10)
    traccia._TOKENIZZATORE = finto
    crea = traccia._avvolgi_modello(lambda **_: _risposta(contenuto="ok"))
    traccia.nuovo_turno("ciao")
    crea(messages=[{"role": "user", "content": "ciao"}], tools=[{"function": {"name": "voti"}}])
    assert traccia.TURNO[-1]["dettaglio"]["token_ingresso"] is None
    assert finto.chiamato is False
