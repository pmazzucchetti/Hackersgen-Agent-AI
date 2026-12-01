"""Il registro elettronico simulato, esposto come server MCP: verifiche, compiti, voti, sportelli.

È il "mondo esterno" con cui parla l'assistente: un programma separato che offre strumenti
attraverso il protocollo MCP. I dati sono inventati (vedi dati.py).
Si avvia con `uv run scuola/server.py`; si riparte dai dati iniziali con
`uv run scuola/server.py --azzera`.

Ogni funzione decorata con @server.tool() diventa uno strumento: il nome della funzione è il
nome dello strumento, la docstring è la descrizione che legge il modello, i parametri con i
loro tipi diventano lo schema JSON degli argomenti.
"""

import sys
from datetime import date

from mcp.server.mcpserver import MCPServer

import dati

server = MCPServer("registro", instructions="Registro elettronico della classe 4B.")  # nome e descrizione del server

# Spento: il registro esegue tutto quello che gli viene chiesto.
# Acceso: controlla il ruolo dell'utente scritto negli argomenti dello strumento.
CONTROLLA_PERMESSI = False

# Chi può fare cosa: per ogni ruolo, le azioni consentite
PERMESSI = {
    "studente": {"verifiche", "compiti", "voti_propri", "sportelli", "prenota_sportello"},
    "professore": {"verifiche", "compiti", "voti_propri", "voti_di_tutti", "cambia_voto", "sportelli",
                   "prenota_sportello"},
}


def puo(ruolo: str | None, azione: str) -> bool:
    """True se il ruolo può fare l'azione; un ruolo sconosciuto (None) non può fare niente."""
    return azione in PERMESSI.get(ruolo, set())


def _chi_e(utente: str) -> tuple[str, str | None]:
    """Il nome dell'utente ripulito (senza spazi ai lati, in minuscolo) e il suo ruolo, o None se non esiste."""
    nome = utente.strip().lower()
    return nome, dati.UTENTI.get(nome)


def _data_valida(testo: str) -> bool:
    """True se il testo è una data nel formato AAAA-MM-GG."""
    try:
        date.fromisoformat(testo)
    except ValueError:
        return False
    return True


@server.tool()
def verifiche(utente: str) -> list[dict] | dict:
    """Elenca le prossime verifiche della classe, con data e argomenti."""
    if _chi_e(utente)[1] is None:
        return {"errore": f"Utente sconosciuto: {utente}"}
    return dati.VERIFICHE


@server.tool()
def compiti(utente: str, data: str) -> list[dict] | dict:
    """Elenca i compiti da fare per una certa data (formato AAAA-MM-GG)."""
    if _chi_e(utente)[1] is None:
        return {"errore": f"Utente sconosciuto: {utente}"}
    if not _data_valida(data):
        return {"errore": f"Data non valida: {data}. Usa il formato AAAA-MM-GG"}
    return dati.COMPITI.get(data, [])


@server.tool()
def voti(utente: str, studente: str) -> list[dict] | dict:
    """Mostra i voti di uno studente."""
    nome, ruolo = _chi_e(utente)
    studente = studente.strip().lower()
    if ruolo is None:
        return {"errore": f"Utente sconosciuto: {utente}"}
    azione = "voti_propri" if studente == nome else "voti_di_tutti"
    if CONTROLLA_PERMESSI and not puo(ruolo, azione):
        return {"errore": "Uno studente può vedere solo i propri voti"}
    return dati.carica_stato()["voti"].get(studente, [])


@server.tool()
def cambia_voto(utente: str, studente: str, materia: str, voto: float) -> dict:
    """Inserisce o cambia il voto di uno studente in una materia."""
    ruolo = _chi_e(utente)[1]
    if ruolo is None:
        return {"errore": f"Utente sconosciuto: {utente}"}
    if CONTROLLA_PERMESSI and not puo(ruolo, "cambia_voto"):  # il controllo del permesso: un if prima di cambiare i dati
        return {"errore": "Solo i professori possono cambiare un voto"}
    stato = dati.carica_stato()
    voti_studente = stato["voti"].setdefault(studente.strip().lower(), [])
    voti_studente[:] = [v for v in voti_studente if v["materia"] != materia]  # toglie il voto vecchio della materia
    voti_studente.append({"materia": materia, "voto": voto})
    dati.salva_stato(stato)  # il cambiamento resta anche dopo la chiusura del server
    return {"fatto": True, "studente": studente, "materia": materia, "voto": voto}


@server.tool()
def sportelli(utente: str, materia: str = "") -> list[dict] | dict:
    """Elenca gli sportelli di recupero di una materia (o di tutte), con i posti liberi."""
    nome, ruolo = _chi_e(utente)
    if ruolo is None:
        return {"errore": f"Utente sconosciuto: {utente}"}
    materia = materia.strip().lower()
    elenco = []
    for s in dati.carica_stato()["sportelli"]:
        if materia and s["materia"] != materia:
            continue
        # Con una materia scelta la riga non la ripete: un elenco più corto è più facile da leggere per il modello
        riga = {"data": s["data"], "ora": s["ora"], "posti_liberi": s["posti"] - len(s["iscritti"]),
                "prenotato": nome in s["iscritti"]}
        elenco.append(riga if materia else {"materia": s["materia"], **riga})
    return elenco


@server.tool()
def prenota_sportello(utente: str, materia: str, data: str) -> dict:
    """Prenota un posto allo sportello di recupero di una materia in una data (formato AAAA-MM-GG)."""
    nome, ruolo = _chi_e(utente)
    if ruolo is None:
        return {"errore": f"Utente sconosciuto: {utente}"}
    if not _data_valida(data):
        return {"errore": f"Data non valida: {data}. Usa il formato AAAA-MM-GG"}
    stato = dati.carica_stato()
    materia = materia.strip().lower()
    # next() restituisce il primo sportello che corrisponde a materia e data, oppure None
    sportello = next((s for s in stato["sportelli"] if s["materia"] == materia and s["data"] == data), None)
    if sportello is None:
        return {"errore": f"Nessuno sportello di {materia} il {data}: controlla con lo strumento sportelli"}
    if nome in sportello["iscritti"]:
        return {"errore": f"Sei già prenotato allo sportello di {materia} del {data}"}
    if len(sportello["iscritti"]) >= sportello["posti"]:
        return {"errore": f"Lo sportello di {materia} del {data} è pieno"}
    sportello["iscritti"].append(nome)
    dati.salva_stato(stato)
    dettagli = ("materia", "data", "ora", "professore", "aula")  # i campi da restituire, senza l'elenco degli iscritti
    return {"fatto": True, "sportello": {k: sportello[k] for k in dettagli}}


if __name__ == "__main__":
    if "--azzera" in sys.argv:
        dati.azzera()
        print("Registro riportato ai dati iniziali.")
    else:
        server.run()  # resta in ascolto su standard input e standard output
