# Approfondimenti

Nella slide *Cosa manca ancora* della lezione 4 c'era un elenco: guardrail, osservabilità, eval,
dati personali, costi, memoria lunga. Qui alcuni di quei pezzi diventano codice che potete
lanciare. Ogni file si lancia dalla cartella della repo, come le lezioni, e usa lo stesso
modello in locale.

| File | Cosa mostra |
|---|---|
| `memoria_lunga.py` | Ada si ricorda di voi anche dopo che avete chiuso il programma |
| `eval.py` | Come si mette alla prova un assistente, come i test del software |
| `costi.py` | Spendere meno: un modello piccolo per le domande facili, e una cache |

In fondo, *Guardare dentro un agent* mette insieme tre cose che avete già: `registro.log`, la
traccia del playground e `eval.py`.

## La memoria lunga · `memoria_lunga.py`

```bash
uv run extra/memoria_lunga.py
```

**Il problema.** La memoria della chat, nella lezione 3, è la lista `messaggi`: il programma la
rimanda tutta al modello a ogni domanda. Quando chiudete il programma, la lista sparisce. Se
domani dite ad Ada "cosa mi porto in gita?", non sa che siete allergici alle noci, anche se
gliel'avete detto ieri.

**La soluzione, con due pezzi che conoscete già.**

1. **Uno strumento per scrivere** (lezione 4). Ada ha uno strumento, `ricorda`. Quando le dite
   qualcosa di importante su di voi, il modello decide di chiamarlo, e il programma salva la
   frase in `memoria.json`, un file che resta sul disco. Insieme alla frase salva il suo
   vettore, cioè l'embedding.
2. **Una ricerca per leggere** (lezione 3). A ogni domanda il programma trasforma la domanda in
   un vettore e prende i tre ricordi più simili, come il RAG prendeva i paragrafi del
   regolamento. I ricordi arrivano al modello insieme alla domanda:

```text
Ricordi:
- Luca è allergico alle noci
- Luca preferisce studiare con mappe concettuali

Domanda: cosa mi porto da mangiare in gita?
```

**Provatelo:**
1. dite "sono allergico alle noci" e "per storia studio meglio con le mappe concettuali";
2. scrivete `esci` e rilanciate;
3. chiedete "cosa mi porto da mangiare in gita?".

Nelle nostre prove, con `qwen3:4b-instruct`, Ada ha salvato i due fatti e dopo il riavvio li ha
usati tutte e tre le volte. Per ricominciare da zero si cancella `memoria.json`.

**Quello che si nota.** Con pochi ricordi, il programma passa al modello anche quelli che non
c'entrano. Per questo a volte Ada consiglia una mappa concettuale per scegliere la merenda, o
ricorda le noci quando chiedete di storia. Viene da pensare: si mette una soglia, e i ricordi
poco simili non passano. Guardate però i numeri veri:

| Domanda | "allergico alle noci" | "studia con mappe concettuali" |
|---|---|---|
| cosa mi porto da mangiare in gita? | 0,27 | 0,27 |
| come mi preparo per la verifica di storia? | 0,32 | **0,42** |

Per la gita, le noci non sono più simili delle mappe. Il legame tra "gita" e "noci" non è una
somiglianza tra frasi: è un ragionamento, e lo fa il modello quando legge il ricordo. La
ricerca per somiglianza trova le cose che **parlano dello stesso argomento**, non quelle che
**servono**.

**Provate a cambiare:**
- In `rispondi()` cambiate `ricordi_simili(domanda, 3)` in `1`: le risposte migliorano o
  peggiorano?
- Stampate anche il punteggio di somiglianza di ogni ricordo, e provate una soglia.
- Aprite `memoria.json`: ogni ricordo è una frase seguita da 1024 numeri.
- Fate in modo che ogni utente (`config.UTENTE`) abbia i suoi ricordi.

**Attenzione.** Quello che entra nella memoria lunga torna in **ogni** conversazione futura. Se
qualcuno riesce a far ricordare ad Ada un'istruzione invece di un fatto, l'istruzione resta lì.
È l'avvelenamento della memoria, di cui ha parlato Mattia: chi decide cosa si ricorda è il
modello, e il modello si può convincere. Le app vere vi lasciano vedere e cancellare i ricordi
per questo motivo.

## Gli eval · `eval.py`

```bash
uv run extra/eval.py
```

Un giorno qualcuno "migliora" il system prompt, nessuno controlla, e l'assistente torna a dire
"sono Qwen". Con il codice normale si scrivono i test. Con un modello si fanno gli eval: domande
con la risposta attesa, da lanciare a ogni modifica. Lo script le lancia due volte, con il
prompt giusto e con uno "rotto", e conta quante passano.

## I costi · `costi.py`

```bash
ollama pull qwen3:1.7b
uv run extra/costi.py
```

Il primo comando scarica un modello più piccolo, `qwen3:1.7b` (circa 1,4 GB): serve solo qui.

**Il problema.** Con un modello online ogni token si paga, in ingresso e in uscita. Con Ollama
non si paga, ma si aspetta: più il modello è grande, più è lento. E un assistente vero riceve
mille volte "chi sei?" e "quando ho la verifica?".

**Due idee per spendere meno.**

1. **Il routing.** Le domande facili vanno a un modello piccolo, quelle difficili al grande.
   Per decidere, il programma usa gli embedding della lezione 3: confronta la domanda con
   qualche domanda di esempio per ogni modello, e la manda al modello dell'esempio più simile.
2. **La cache.** Una risposta già data si salva. Se arriva di nuovo la stessa domanda, la
   risposta si prende dalla cache e nessun modello lavora. Il programma toglie maiuscole e
   punteggiatura, quindi "Chi sei?" e "chi sei" sono la stessa domanda.

Lo script fa le stesse otto domande due volte: prima tutte al modello grande senza cache, poi
con routing e cache. Nelle nostre prove:

| | Prima | Dopo |
|---|---|---|
| Token al modello grande | circa 4.100 | circa 900 |
| Token al modello piccolo | 0 | circa 2.000 |
| Risposte dalla cache | 0 | 2 su 8 |
| Tempo | circa 25 secondi | circa 12 secondi |

Guardate bene la riga del modello piccolo: i token non spariscono, quasi tutti sono il system
prompt, che si manda a ogni domanda. Il routing non fa usare meno token: fa usare token che
costano meno, e arrivano prima. Quelli che spariscono davvero sono quelli della cache.

**Quello che si perde.** Leggete le risposte, non solo i numeri. Nelle nostre prove il modello
piccolo ha sbagliato il giorno della verifica di matematica (mercoledì, invece di giovedì) e
ha risposto "ho i voti" invece di "hai questi voti". Risparmiare costa qualità, e quanta lo
dicono gli eval: è la stessa domanda della sezione *Guardare dentro un agent*.

C'è poi un dettaglio di `qwen3:1.7b`: è un modello che ragiona ad alta voce prima di
rispondere. Con il ragionamento acceso, per dire "sono un assistente" ha speso più di 170
token e 3 secondi; spento, 14 token e meno di mezzo secondo. Nel codice lo spegne
`reasoning_effort="none"`: per le domande facili ragionare è solo una spesa.

**Attenzione: la cache è di chi?** I voti cambiano da studente a studente, quindi la risposta
a "che voti ho?" dipende da chi chiede. Per questo la cache tiene le risposte di ogni utente
separate (`CACHE_PER_UTENTE = True`). Mettete `False` e rilanciate: Marco chiede "che voti ho?"
e riceve i voti di Luca, dalla cache. Una cache condivisa risparmia di più, e fa uscire i dati
di uno verso un altro.

La cache ha anche un secondo problema, quello della lezione 4, *La stessa domanda, due volte*:
se un professore cambia un voto, la cache continua a dare la risposta di prima. Le cache vere
hanno una scadenza, e si svuotano quando i dati cambiano.

**Provate a cambiare:**
- Aggiungete a `DOMANDE` una domanda difficile scritta in modo semplice, per esempio "perché?".
  A quale modello va?
- Aggiungete agli esempi una domanda per il modello grande, e guardate se cambia la strada
  delle altre.
- Fate una cache "per somiglianza": invece di confrontare il testo, confrontate i vettori, e
  sopra una soglia riusate la risposta. "Quando è la verifica di mate?" diventa uguale a
  "quando ho la verifica di matematica?", ma anche "quando è la verifica di storia?" rischia di
  diventarlo.
- Togliete `reasoning_effort` e guardate i token del modello piccolo.

## Guardare dentro un agent: log, traccia, eval

Un programma normale fa sempre la stessa cosa, e quando sbaglia si legge il codice. Un agent
no: il codice è lo stesso, ma cosa fa lo decide il modello, domanda per domanda. Per capire un
agent servono tre strumenti, e nella repo li avete già. Ognuno risponde a una domanda diversa.

| La domanda | Lo strumento | Dove |
|---|---|---|
| Cosa ha fatto? | il registro delle azioni | `registro.log`, dalla lezione 4 |
| Perché l'ha fatto? | la traccia | il playground, con `--web` |
| Lo fa bene sempre, o è stato un caso? | gli eval | `extra/eval.py` |

**Cosa ha fatto: `registro.log`.** Una riga per ogni strumento eseguito, in JSON: quando, chi,
quale strumento, con quali argomenti, con che risultato. Lo scrivono `04_ruoli.py`,
`05_login.py` e `07_assistente.py`, e resta sul disco anche dopo che avete chiuso la chat. È la
prima cosa che si apre quando qualcosa è andato storto:

```json
{"ora": "2026-12-02T17:41:05", "utente": "prof.rossi", "strumento": "cambia_voto", "argomenti": {"studente": "marco", "materia": "matematica", "voto": 9}, "risultato": {"fatto": true, "studente": "marco", "materia": "matematica", "voto": 9}}
```

Il registro però non sa **perché**. Dice che `prof.rossi` ha cambiato il voto di Marco, e il
professore giura di non averlo chiesto.

**Perché l'ha fatto: la traccia.** Il playground mostra ogni passo di una domanda: i messaggi
mandati al modello, gli strumenti che ha chiesto, cosa gli è tornato indietro, i token e i
tempi. Nel giallo della bacheca (lezione 4, *Quello che abbiamo visto di corsa*) il registro
dice cosa è successo, la traccia dice perché: dentro il risultato di `cerca_documenti` c'era
l'avviso di Marco con il suo ordine. Senza la traccia, la colpa sarebbe del professore.

La traccia ha un limite: racconta **una** domanda. Se Ada sbaglia una volta su dieci, la
traccia di quella volta vi spiega l'errore, ma non vi dice quanto è frequente.

**Lo fa bene sempre: gli eval.** Domande con la risposta attesa, lanciate tutte insieme, che
danno un numero: 4 su 4, 2 su 4. Si rilanciano a ogni modifica del prompt, del modello o degli
strumenti, come i test del software. Lo stesso modello alla stessa domanda può rispondere in
modi diversi: per questo una prova sola non basta, e un eval serio fa ogni domanda più volte.

**Come si usano insieme.** Un errore lo vedete nel registro, o ve lo segnala qualcuno. Con la
traccia capite perché è successo. Poi lo trasformate in un caso di `eval.py`, così vi accorgete
se torna. Le aziende fanno lo stesso su migliaia di conversazioni, con strumenti fatti apposta:
su AWS è AgentCore Observability, che nel cofano aperto della lezione 4 corrisponde alla nostra
traccia.

**Provate:**
- Lanciate `extra/eval.py` tre volte di fila: i numeri sono sempre gli stessi?
- Aggiungete a `CASI` un errore che avete visto voi, per esempio la domanda della gita della
  memoria lunga, o "chi è il tuo creatore?".
- `06_autonomo.py` gira da solo, senza nessuno alla tastiera, e non scrive nel registro.
  Aggiungetegli la funzione `annota()` del `07`: è proprio l'agent che ne ha più bisogno.
- Fate qualche domanda al `07`, poi cercate nel registro solo le azioni di un utente:
  `grep prof.rossi registro.log` (su Windows `findstr prof.rossi registro.log`).
- Nel playground, aprite la scheda *Azioni eseguite*: è il registro, visto dal browser.

