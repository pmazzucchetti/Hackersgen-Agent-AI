"""Il registro elettronico con il login: la seconda versione di server.py.

Gli strumenti sono gli stessi, ma nessuno ha più l'argomento `utente`: chi sei non lo scrive
il modello, lo dice il token che il programma ha ricevuto dal servizio di accesso
(accesso.py) e che passa al server quando lo avvia, nella variabile d'ambiente
REGISTRO_TOKEN. È lo stesso modo in cui i server MCP che girano in locale ricevono una
chiave; quelli raggiungibili in rete la ricevono con OAuth, a ogni richiesta.

Per ogni strumento: chi sei (il token) → cosa puoi fare (la tabella PERMESSI di server.py)
→ la stessa operazione del server aperto. Se il token manca o non vale, non si esegue niente.
"""

import os

from mcp.server.mcpserver import MCPServer

import accesso
import dati
import server as aperto

server = MCPServer("registro", instructions="Registro elettronico della classe 4B.")

ACCESSO_NON_VALIDO = {"errore": "Accesso non valido o scaduto: rifai il login"}


def _chi_sei() -> tuple[str, str] | None:
    """Nome e ruolo di chi ha fatto il login, letti dal token; None se il token manca o non vale."""
    nome = accesso.verifica(os.environ.get("REGISTRO_TOKEN"))
    if nome is None:
        return None
    return nome, dati.UTENTI[nome]


ARTICOLO = {"studente": "uno", "professore": "un"}


def _negato(azione: str, ruolo: str) -> dict:
    return {"errore": f"Permesso negato: {azione} non è consentita a {ARTICOLO[ruolo]} {ruolo}"}


@server.tool()
def verifiche() -> list[dict] | dict:
    """Elenca le prossime verifiche della classe, con data e argomenti."""
    if (chi := _chi_sei()) is None:
        return ACCESSO_NON_VALIDO
    nome, ruolo = chi
    if not aperto.puo(ruolo, "verifiche"):
        return _negato("verifiche", ruolo)
    return aperto.verifiche(utente=nome)


@server.tool()
def compiti(data: str) -> list[dict] | dict:
    """Elenca i compiti da fare per una certa data (formato AAAA-MM-GG)."""
    if (chi := _chi_sei()) is None:
        return ACCESSO_NON_VALIDO
    nome, ruolo = chi
    if not aperto.puo(ruolo, "compiti"):
        return _negato("compiti", ruolo)
    return aperto.compiti(utente=nome, data=data)


@server.tool()
def voti(studente: str = "") -> list[dict] | dict:
    """Mostra i voti di uno studente; senza studente, i tuoi."""
    if (chi := _chi_sei()) is None:
        return ACCESSO_NON_VALIDO
    nome, ruolo = chi
    studente = studente.strip().lower() or nome
    azione = "voti_propri" if studente == nome else "voti_di_tutti"
    if not aperto.puo(ruolo, azione):
        return _negato(azione, ruolo)
    return aperto.voti(utente=nome, studente=studente)


@server.tool()
def cambia_voto(studente: str, materia: str, voto: float) -> dict:
    """Inserisce o cambia il voto di uno studente in una materia."""
    if (chi := _chi_sei()) is None:
        return ACCESSO_NON_VALIDO
    nome, ruolo = chi
    if not aperto.puo(ruolo, "cambia_voto"):  # il permesso dipende dal token, non da quello che scrive il modello
        return _negato("cambia_voto", ruolo)
    return aperto.cambia_voto(utente=nome, studente=studente, materia=materia, voto=voto)


@server.tool()
def sportelli(materia: str = "") -> list[dict] | dict:
    """Elenca gli sportelli di recupero di una materia (o di tutte), con i posti liberi."""
    if (chi := _chi_sei()) is None:
        return ACCESSO_NON_VALIDO
    nome, ruolo = chi
    if not aperto.puo(ruolo, "sportelli"):
        return _negato("sportelli", ruolo)
    return aperto.sportelli(utente=nome, materia=materia)


@server.tool()
def prenota_sportello(materia: str, data: str) -> dict:
    """Prenota un posto allo sportello di recupero di una materia in una data (formato AAAA-MM-GG)."""
    if (chi := _chi_sei()) is None:
        return ACCESSO_NON_VALIDO
    nome, ruolo = chi
    if not aperto.puo(ruolo, "prenota_sportello"):
        return _negato("prenota_sportello", ruolo)
    return aperto.prenota_sportello(utente=nome, materia=materia, data=data)


if __name__ == "__main__":
    server.run()  # resta in ascolto su standard input e standard output
