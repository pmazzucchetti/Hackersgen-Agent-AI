"""Collegamento al registro della scuola (il server MCP in scuola/server.py).

La libreria MCP lavora in modo "asincrono" (async/await): le sue funzioni vanno
aspettate con `await` dentro un ciclo di eventi. Qui sono racchiuse in due funzioni
normali, che si chiamano come qualunque altra funzione Python:

    strumenti()            -> gli strumenti del registro, pronti per il modello
    chiama(nome, argomenti) -> esegue uno strumento e restituisce il risultato come testo

Ogni chiamata avvia il server come processo separato, gli parla attraverso standard input
e standard output (il trasporto "stdio" di MCP), fa la richiesta e lo chiude: è lento ma
semplice, e non lascia processi aperti.
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

# Come avviare il server: lo stesso Python che sta eseguendo questo file, con lo script del registro
SERVER = StdioServerParameters(
    command=sys.executable, args=[str(Path(__file__).parent / "scuola" / "server.py")]
)


async def _strumenti():
    """Chiede al server l'elenco degli strumenti (il metodo MCP tools/list)."""
    async with Client(SERVER) as client:  # avvia il server e fa l'handshake iniziale del protocollo
        return (await client.list_tools()).tools


async def _chiama(nome, argomenti):
    """Chiede al server di eseguire uno strumento (il metodo MCP tools/call)."""
    async with Client(SERVER) as client:
        return await client.call_tool(nome, argomenti)


def strumenti() -> list[dict]:
    """Gli strumenti del registro, nel formato che il modello capisce.

    MCP descrive ogni strumento con nome, descrizione e schema JSON degli argomenti; l'API del
    modello vuole le stesse informazioni dentro {"type": "function", "function": {...}}.
    """
    return [
        {"type": "function",
         "function": {"name": s.name, "description": s.description, "parameters": s.input_schema}}
        for s in asyncio.run(_strumenti())
    ]


def chiama(nome: str, argomenti: dict) -> str:
    """Esegue uno strumento del registro e restituisce il risultato come testo JSON."""
    risultato = asyncio.run(_chiama(nome, argomenti))  # asyncio.run esegue la funzione asincrona e ne aspetta il risultato
    if risultato.is_error:  # per esempio un argomento mancante: l'errore torna al modello come testo
        return json.dumps({"errore": risultato.content[0].text}, ensure_ascii=False)
    if risultato.structured_content is not None:  # il risultato come dati strutturati (JSON)
        contenuto = risultato.structured_content
        return json.dumps(contenuto.get("result", contenuto), ensure_ascii=False)
    return json.dumps(json.loads(risultato.content[0].text), ensure_ascii=False)  # altrimenti, come testo JSON
