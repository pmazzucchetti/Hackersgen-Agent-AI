# Approfondimenti

Nella slide *Cosa manca ancora* della lezione 4 c'era un elenco: guardrail, osservabilità, eval,
dati personali, costi, memoria lunga. Qui alcuni di quei pezzi diventano codice che potete
lanciare. Ogni file si lancia dalla cartella della repo, come le lezioni, e usa lo stesso
modello in locale.

| File | Cosa mostra |
|---|---|
| `memoria_lunga.py` | Ada si ricorda di voi anche dopo che avete chiuso il programma |
| `eval.py` | Come si mette alla prova un assistente, come i test del software |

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
