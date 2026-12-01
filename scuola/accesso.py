"""Il servizio di accesso della scuola: controlla utente e password e rilascia un token.

È la parte che nei sistemi veri fa un servizio di identità (con OAuth, per esempio): chi
vuole usare il registro prima fa il login qui, riceve un token e lo presenta al registro.
Il registro non vede mai la password: chiede a questo servizio di chi è il token.

    login(utente, password) -> token, oppure None se le credenziali sono sbagliate
    verifica(token)         -> il nome dell'utente, oppure None se il token non vale
"""

import hashlib
import hmac
import secrets
import time

try:
    from . import dati  # importato come scuola.accesso, dai file delle lezioni
except ImportError:
    import dati  # importato dal server, che gira con scuola/ come cartella dello script

DURATA = 4 * 3600  # secondi di validità di un token: una lezione e i compiti, poi si rifà il login


def _impronta_password(password: str, sale_hex: str) -> str:
    """L'impronta scrypt della password con il sale dell'utente, in esadecimale."""
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(sale_hex), n=2**14, r=8, p=1).hex()


def _impronta_token(token: str) -> str:
    """Il token non si salva: si salva la sua impronta SHA-256."""
    return hashlib.sha256(token.encode()).hexdigest()


def login(utente: str, password: str) -> str | None:
    """Controlla le credenziali; se sono giuste apre una sessione e restituisce un token nuovo."""
    nome = utente.strip().lower()
    credenziali = dati.CREDENZIALI.get(nome)
    if credenziali is None:
        return None
    # compare_digest confronta in tempo costante: il tempo di risposta non rivela quanti caratteri sono giusti
    if not hmac.compare_digest(_impronta_password(password, credenziali["sale"]), credenziali["hash"]):
        return None
    token = secrets.token_urlsafe(32)  # 32 byte casuali, generati per uso crittografico
    stato = dati.carica_stato()
    stato["sessioni"][_impronta_token(token)] = {"utente": nome, "scade": time.time() + DURATA}
    dati.salva_stato(stato)
    return token


def verifica(token: str | None) -> str | None:
    """Di chi è il token, se esiste e non è scaduto; altrimenti None."""
    if not token:
        return None
    sessione = dati.carica_stato()["sessioni"].get(_impronta_token(token))
    if sessione is None or sessione["scade"] < time.time():
        return None
    return sessione["utente"]
