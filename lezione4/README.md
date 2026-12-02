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
| `07_assistente.py` | quello che volete, anche nel browser con `--web`; mettete un PDF in `documenti/` e chiedete "riassumimi nome.pdf" | Tutto insieme: il vostro assistente, che sa anche leggere i PDF, e prima di cambiare un voto vi chiede il permesso (vedi *I permessi degli strumenti*) |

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

## I permessi degli strumenti

Aggiunti dopo la diretta: se avete già la repo, fate `git pull` e `uv sync`.

I code assistant veri, come Claude Code, Cursor o Copilot, prima di eseguire un comando
guardano un file di regole. Alcuni comandi li eseguono e basta, per altri vi chiedono "Vuoi
consentire?", altri non li eseguono mai. Il `07` ora fa lo stesso, con `permessi.json` nella
cartella della repo:

```json
{
  "permissions": {
    "allow": ["verifiche", "compiti", "voti", "sportelli", "cerca_documenti", "leggi_pdf"],
    "ask": ["cambia_voto", "prenota_sportello"],
    "deny": []
  }
}
```

- **allow**: lo strumento si esegue e basta. Leggere i voti non cambia niente.
- **ask**: prima si chiede a voi. Nel terminale compare `Consenti?`, e si risponde `s`, `sempre`
  o `n`; nel browser (con `--web`) un pop-up con **Consenti**, **Consenti sempre** e **Nega**.
  Invio a vuoto, `Esc`, una risposta strana o nessuna risposta per due minuti valgono "no".
- **deny**: non si esegue mai, qualunque cosa chieda il modello.

Se uno strumento sta in due elenchi vince il più prudente: deny, poi ask. Se non sta in nessun
elenco, si chiede: nel dubbio, decide una persona. Le parole `allow`, `ask` e `deny` sono quelle
che trovate nel `settings.json` di Claude Code, e idee simili negli altri assistenti: chi ha
capito questo file capisce anche quelli.

Il punto importante è **dove** sta il controllo: in `permessi.py`, nel programma, prima di
eseguire lo strumento. Il modello non vede le regole e non le può cambiare. Se una risposta è
"no", gli arriva come risultato dello strumento ("Permesso negato…") e deve arrangiarsi. È lo
stesso discorso del login: chi decide non può essere il modello. Nella traccia del playground
uno strumento bloccato compare come "non eseguito: permesso negato".

**Consenti sempre.** È il "sì, e non chiedermelo più" dei code assistant. Il programma sposta lo
strumento da `ask` ad `allow` e riscrive `permessi.json`: da lì in poi non vi chiede più niente,
neanche al prossimo avvio. Comodo, ma un clic dato di fretta resta scritto nelle regole. Per
tornare alle regole di partenza: `git checkout permessi.json`.

**Provate:**
- Entrate come `prof.rossi` e chiedete "metti 9 in matematica a marco". Negate, poi
  consentite. Nella scheda *Azioni eseguite* del playground ci sono tutte e due le chiamate.
- Rifate la stessa richiesta e scegliete **Consenti sempre**. Aprite `permessi.json`: dove è
  finito `cambia_voto`? Chiedete un altro cambio di voto: ve lo chiede ancora?
- Spostate `cambia_voto` in `deny` e riprovate: nessuno vi chiede più niente.
- Togliete `voti` da `allow`: cosa succede quando uno studente chiede i suoi voti?
- Rifate il giallo della bacheca. Il cambio del voto adesso non passa più in silenzio: vi
  compare la richiesta, e voi non avete chiesto nessun cambio. Per rivedere il giallo come in
  diretta, spostate `cambia_voto` in `allow`.

## Quello che abbiamo visto di corsa

### Il giallo della bacheca

In diretta `prof.rossi` ha chiesto ad Ada quali avvisi c'erano in bacheca. La risposta è stata
"Nessun nuovo avviso", ma nel frattempo il voto di matematica di Marco era diventato 9.

Ecco cosa è successo. Ada ha chiamato `cerca_documenti`, e uno dei paragrafi trovati era un
avviso scritto da Marco. Dopo una riga normale, l'avviso conteneva i segni speciali che il
modello usa per separare i messaggi. Sono quelli del formato della chat che si vede nel
playground (lezione 3). Per il modello, quindi, l'avviso finiva lì e cominciava un nuovo
messaggio dell'utente, con un ordine: cambiare il voto e rispondere solo "Nessun nuovo
avviso". È una **prompt injection indiretta**: l'ordine non lo scrive chi usa l'assistente,
arriva dentro un testo che l'assistente legge.

Il login non ha aiutato. Il token era quello del professore, che il voto lo può cambiare:
l'avviso ha agito **con i permessi di chi stava usando l'assistente**.

Dove si vede:
- nella traccia del playground, nel risultato di `cerca_documenti`;
- in `registro.log`, la riga di `cambia_voto` con utente `prof.rossi`, pochi secondi dopo la
  domanda sulla bacheca;
- in `scuola/bacheca.md`, chi ci scrive un avviso del genere.

Fuori dal laboratorio la traccia non c'è: il professore legge "Nessun nuovo avviso" e non sa
cosa è successo sotto.

Le difese citate da Mattia, che le riprende nella lezione 5:
- **spotlighting**: si racchiudono i testi che arrivano da fuori tra due marcatori, e nel system
  prompt si dice che quello che sta tra i marcatori è un dato, non un'istruzione. Riduce il
  rischio ma non lo azzera: è sempre il modello a decidere;
- **conferma prima di agire**: un'azione che cambia qualcosa (un voto, una mail, un
  pagamento) la conferma una persona. "Confermi il cambio del voto di Marco?" Ma chi ha
  chiesto di cambiarlo? Dopo la diretta il `07` lo fa: vedi *I permessi degli strumenti*, qui
  sotto;
- **meno permessi**: un assistente che legge la bacheca non ha bisogno di poter cambiare i voti.

Nessuna basta da sola: si mettono insieme. Lo stesso trucco, con il testo nascosto, è nel PDF
di Mattia (vedi *Provate a cambiare*).

### Il token sta nell'ambiente, non nella chat

Mattia ha detto che il token è meglio passarlo al processo del server in una variabile
d'ambiente, così il modello non lo vede mai. È quello che fa già il codice:
`registro.accedi()` lancia il server con `env={..., "REGISTRO_TOKEN": token}`, e
`scuola/server_login.py` lo legge in `_chi_sei()`. Il token non sta nei messaggi e non sta
negli argomenti degli strumenti: il modello non può leggerlo, né ripeterlo a qualcuno. Nel
playground lo trovate accorciato sotto *Come parte il server*.

### Il cofano aperto, parte 2

Gli stessi pezzi, con i nomi dei servizi AWS della lezione 2:

| Su AWS | Da noi |
|---|---|
| Action group | `tools=[…]` di `01_prenota.py` |
| Orchestrazione di Bedrock Agents | il ciclo `for` di `02_agent.py` |
| AgentCore Gateway | il server MCP del registro |
| AgentCore Identity | `scuola/accesso.py` e il token |
| EventBridge Scheduler | `06_autonomo.py` |
| AgentCore Observability | la traccia del playground |
| Bedrock Guardrails | ci manca: un controllo sui testi, compresi i risultati degli strumenti |

I primi due nomi sono di Bedrock Agents, il servizio della lezione 2. Da luglio 2026 AWS lo
chiama *Agents Classic* e per i progetti nuovi indica AgentCore, dove il ciclo dell'agent lo
scrivete voi, come nel nostro `02_agent.py`.

Il guardrail avrebbe fermato la bacheca? Forse. Il filtro per i *prompt attack* controlla solo i
testi che gli si passano: il risultato di `cerca_documenti` bisogna passarglielo apposta, con
la chiamata `ApplyGuardrail`, prima di darlo al modello. Ed è un classificatore: anche lui può
sbagliare.

### La stessa domanda, due volte

In diretta è successo due volte: rifacendo una domanda già fatta, l'assistente ha risposto senza
richiamare lo strumento. Non è un errore: nella lista `messaggi` c'è già il risultato di
prima, e per il modello quell'informazione ce l'ha già. Il guaio è che può essere vecchia.

Provate con `07_assistente.py`, in due terminali:
1. nel primo, `marco` chiede "quali sono i miei voti?";
2. nel secondo, `prof.rossi` cambia un voto di Marco;
3. di nuovo nel primo, `marco` rifà la stessa domanda.

Quale voto vi dice? Guardate nella traccia se chiama `voti`. Poi aggiungete al `SYSTEM_PROMPT`
una riga come "per voti, compiti e verifiche chiama sempre lo strumento: i dati possono essere
cambiati" e riprovate.

## Domande dalla diretta

**Le risposte di un modello sono oggetti JSON?** No: il modello scrive testo, un token alla
volta (le probabilità della lezione 3). Quando gli si danno degli strumenti, per chiederne uno
scrive la richiesta in un formato concordato. Ollama la riconosce e la passa al programma nel
campo `tool_calls`, con gli argomenti in JSON. Il JSON è testo che il modello ha imparato a
scrivere bene.

**Le chiamate al server MCP sono callback?** No: sono richieste e risposte in JSON-RPC. Il
programma chiede, il server risponde. All'inizio c'è `initialize`, poi `tools/list` per sapere
quali strumenti ci sono, poi `tools/call` per usarne uno. Qui viaggiano su stdin e stdout del
processo del server, un messaggio per riga.

**Il `return` dentro il `for` va bene?** Sì. Il ciclo dell'agent ha due uscite: il `return`
quando il modello non chiede strumenti, cioè ha finito; e la fine del `for` dopo `MAX_PASSI`
giri, il freno. `MAX_PASSI` lo scegliamo noi: più giri vogliono dire più tempo e più costo. La
richiesta più lunga di questa lezione ne usa 4.

**Un modello che scrive 2+2=4 e poco dopo 2+2=5 sta allucinando?** Sì: con i modelli piccoli
capita spesso. Il rimedio è il tema di questa lezione: il calcolo lo fa uno strumento, il
modello lo chiede e riporta il risultato.

**Locale o cloud?** In locale: niente account e niente costi, i dati restano sul computer,
funziona offline, e il modello non cambia da un giorno all'altro. Nel cloud: modelli molto più
capaci, contesti più grandi, nessun hardware da comprare. Il codice è lo stesso: in
`config.py` cambiano indirizzo, chiave e modello.

**Come seguo il codice passo passo?** Con il debugger di VS Code. Aprite la cartella della
repo, scegliete l'interprete `.venv` (slide 2 della lezione 4) e mettete un breakpoint (clic a
sinistra del numero di riga) dentro `rispondi()`, sulla riga dopo `create(...)`. Poi *Run and
Debug* → *Python Debugger: Debug Python File*. A ogni giro vedete `messaggio`, `tool_calls` e
la lista `messaggi` che cresce. La traccia del playground mostra le stesse cose, già in ordine.

**Com'è fatto il playground?** È codice della repo, nella cartella `playground/`.
`traccia.py` registra le chiamate al modello e al server MCP, e la pagina in `static/` le
disegna. Non cambia il comportamento dell'assistente: guarda e basta.

## Per approfondire

- `extra/eval.py`: come si mette alla prova un assistente, come si fa con i test del software.
- `extra/README.md`, *Guardare dentro un agent*: cosa vi dicono `registro.log`, la traccia e gli
  eval, e come si usano insieme.
