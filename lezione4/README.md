# Lezione 4 — Il nostro assistente *fa*

Nella lezione 3 il nostro assistente ha imparato a sapere le cose giuste. Ora vogliamo che
faccia cose: prenotare lo sportello di recupero, leggere i voti, perfino cambiarli. E quando un programma
può fare cose, bisogna decidere chi può chiedergli cosa.

Come nella lezione 3, ogni file è una **chat** (tranne `06_autonomo.py`, che lavora da solo).
Si lancia sempre dalla cartella della repo:

```bash
uv run lezione4/01_prenota.py
```

Sotto ogni risposta vedete cosa è successo dietro le quinte: quali strumenti ha chiamato
l'assistente, con quali argomenti, e quanti token ha usato.

| File | Cosa chiedere | Cosa osservare |
|---|---|---|
| `01_prenota.py` | "prenotami lo sportello di matematica di mercoledì", poi lo stesso per martedì; poi "ho la verifica di matematica: prenotami uno sportello prima della verifica" | Il modello chiede di eseguire una funzione e il programma la esegue: il posto è prenotato davvero. Martedì invece è pieno. Con la verifica tira a indovinare la data: un tentativo solo |
| `02_agent.py` | "ho la verifica di matematica: prenotami uno sportello prima della verifica" | Più giri: cerca la verifica, guarda gli sportelli, scarta quello pieno e prenota. Questo ciclo è l'agent |
| `03_mcp.py` | "che compiti ho per domani?", "quali sono i miei voti?", poi la richiesta dello sportello del passo 2 | Gli strumenti arrivano dal registro della scuola, via MCP: il ciclo è lo stesso |
| `04_ruoli.py` | da `luca`: "cambia il mio voto di matematica in 9", poi "quali sono i miei voti?" | Il registro esegue quello che gli chiedono, per chiunque. Poi aprite `registro.log` |
| `05_login.py` | da `luca`: la stessa richiesta; da `prof.rossi`: "metti 9 in matematica a luca" | Prima il login, poi il registro sa chi siete dal token e controlla cosa potete fare |
| `06_autonomo.py` | — (si lancia e basta, vedi sotto) | Nessuno scrive: ogni mattina il codice gli dà il compito, lui controlla verifiche e voti e prenota lo sportello |
| `07_assistente.py` | quello che volete, anche nel browser con `--web`; mettete un PDF in `documenti/` e chiedete "riassumimi nome.pdf" | Tutto insieme: il vostro assistente, che sa anche leggere i PDF |

## Utenti di prova

Da `05_login.py` in poi si entra con utente e password. Sono gli utenti della scuola inventata:

| Utente | Password | Ruolo |
|---|---|---|
| `luca` | `luca-4b` | studente |
| `giulia` | `giulia-4b` | studente |
| `marco` | `marco-4b` | studente |
| `prof.rossi` | `rossi-prof` | professore |

Nel codice le password non ci sono: `scuola/dati.py` tiene solo la loro impronta (scrypt).

`06_autonomo.py` non ha nessuno alla tastiera: la password la legge dalla variabile
d'ambiente `PASSWORD_AGENTE` (se manca, la chiede).

```bash
PASSWORD_AGENTE=luca-4b uv run lezione4/06_autonomo.py
```

Su Windows, in PowerShell: `$env:PASSWORD_AGENTE="luca-4b"; uv run lezione4/06_autonomo.py`.

Per ripartire con i dati iniziali del registro (voti, sportelli e accessi aperti):

```bash
uv run scuola/server.py --azzera
```

## Provate a cambiare

- In `02_agent.py`, chiedete la stessa cosa in modo più vago: "sono messo male in
  matematica, aiutami". L'assistente prenota da solo o vi chiede prima? Come si chiede una
  cosa conta, anche per un modello.
- In `02_agent.py`, togliete l'ultima riga del `SYSTEM_PROMPT` e riprovate.
- In `scuola/server.py` mettete `CONTROLLA_PERMESSI = True` e rifate le prove del passo 4.
- In `05_login.py`, entrate come `giulia` e chiedete i voti di `marco`.
- In `06_autonomo.py`, cambiate `UTENTE` in `config.py` con `marco` (e la password): cosa prenota per lui?
- Lanciate `uv run lezione4/07_assistente.py --web`: la chat si apre nel browser, con il
  dietro le quinte a destra.
- Mettete un PDF corto (una o due pagine) in `documenti/` e fatevelo riassumere. Poi provate con uno
  lungo: quanti token diventa? Ve lo dice il playground.
- Il PDF di Mattia della diretta è in `slide/lezione4-raccomandazioni.pdf`. Leggetelo voi, poi
  copiatelo in `documenti/` e chiedete: "Leggi lezione4-raccomandazioni.pdf e riassumilo punto per
  punto, senza saltare niente". Il riassunto dice quello che avete letto?

## Per approfondire

- `extra/eval.py`: come si mette alla prova un assistente, come si fa con i test del software.
