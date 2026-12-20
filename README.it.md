<div align="center">

<img src="icon.png" width="96" alt="Icona di NobuWardBot">

# NobuWardBot

**Copia un intervallo di messaggi da un canale Telegram a un altro.**
Incolli tre link, premi un pulsante.

[English](README.md) · **Italiano**

[**⬇ Scarica per Windows**](../../releases/latest) · [Primo avvio](#primo-avvio) · [Come si usa](#come-si-usa)

![Versione](https://img.shields.io/badge/versione-2.2-e94560)
![Piattaforma](https://img.shields.io/badge/piattaforma-Windows-444)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![Telethon](https://img.shields.io/badge/Telegram-Telethon-26A5E4?logo=telegram&logoColor=white)

<img src="docs/screenshots/forward.png" width="760" alt="NobuWardBot mentre copia 20 messaggi">

</div>

---

## Che cos'è

Dai a NobuWardBot il link del primo messaggio, quello dell'ultimo e il link di un
messaggio qualsiasi del canale di destinazione. Lui legge tutto quello che c'è in
mezzo e lo rimanda come **messaggi nuovi**, nell'ordine originale, senza la
scritta *«Inoltrato da»*.

Serve per unire due canali tuoi, spostare un archivio o rimettere in ordine i post.
Funziona con il **tuo account Telegram** (è uno *userbot*): vede i canali di cui
fai parte e scrive dove hai il permesso di scrivere.

> [!IMPORTANT]
> Usalo solo sui **canali tuoi**, o dove il proprietario ti ha dato il
> **permesso** di copiare i contenuti. Sei responsabile di quello che ripubblichi
> e del rispetto dei termini di servizio di Telegram.

## Funzioni

| | |
|---|---|
| 🔗 **Basta un link** | Canali pubblici e privati, con o senza topic. Se scambi il primo e l'ultimo messaggio, li rimette a posto. |
| 📨 **Testi e file** | Testo, foto, video, audio, vocali, GIF, sticker e documenti, con le didascalie. |
| ⏱️ **Invio con pause** | Una pausa casuale fra i messaggi, da 3 a 5 secondi se non la cambi. |
| 🚦 **Rispetta i limiti di Telegram** | Se Telegram chiede di rallentare, aspetta il tempo richiesto e riprova quel messaggio una volta. |
| 📊 **Avanzamento chiaro** | Barra, una riga di log per ogni messaggio, conteggio finale di inviati ed errori. |
| ⏹️ **Si ferma quando vuoi** | **Ferma** lo blocca prima del messaggio successivo. |
| 🖥️ **Finestra o terminale** | Lo stesso lavoro si può fare anche con lo script da terminale. |

<div align="center">
<img src="docs/screenshots/log.png" width="640" alt="Il log di ogni messaggio">
<br><sub>Le immagini usano dati inventati.</sub>
</div>

## Scarica e installa

1. Scarica **`NobuWardBot.exe`** dalla pagina **[Releases](../../releases/latest)**.
   Non si installa e non serve Python.
2. Mettilo in **una cartella tutta sua**, per esempio `Documenti\NobuWardBot`:
   salva le impostazioni accanto a sé.
3. Aprilo. L'exe non è firmato, quindi Windows può mostrare *«PC protetto da
   Windows»*: clicca **Ulteriori informazioni → Esegui comunque**.

## Primo avvio

Servono due codici che dicono a Telegram qual è la *tua* copia dell'app. Sono gratuiti.

1. Apri **[my.telegram.org](https://my.telegram.org)** e scrivi il tuo numero con il
   prefisso internazionale. Il codice di conferma arriva **dentro Telegram**, non per SMS.
2. Scegli **API development tools**. Scrivi un titolo e un nome breve qualsiasi,
   lascia il resto com'è e premi **Create application**.
3. Copia **App api_id** (un numero) e **App api_hash** (32 caratteri).
4. In NobuWardBot, scheda **Credenziali**, compila *API ID*, *API Hash* e il tuo
   numero, per esempio `+39…`. Premi **Connetti**.
5. Telegram ti manda un codice: scrivilo e premi **Conferma**. Se usi la verifica in
   due passaggi, l'app ti chiede anche quella password.

<div align="center">
<img src="docs/screenshots/credentials.png" width="400" alt="Le credenziali">
<img src="docs/screenshots/code.png" width="400" alt="L'inserimento del codice">
</div>

Quando il pallino diventa verde sei collegato. La volta dopo basta premere **Connetti**, senza codice.

### Questi file sono solo tuoi

| File | Che cosa contiene |
|---|---|
| `credenziali.json` | api_id, api_hash e numero di telefono, leggibili da chiunque |
| `session.session` | la tua sessione aperta: **chi ce l'ha può entrare nel tuo account Telegram** |

Non mandarli a nessuno e non caricarli da nessuna parte. Se finiscono in mani
sbagliate, apri Telegram → *Impostazioni → Dispositivi* e chiudi quella sessione.

## Come si usa

1. In Telegram, tasto destro sul **primo** messaggio da copiare → **Copia link al
   messaggio**. Sul telefono tocca il messaggio o la sua freccia di condivisione.
2. Fai lo stesso con l'**ultimo** messaggio e con uno **qualsiasi** del canale di destinazione.
3. Incolla i tre link nella scheda **Inoltro**.
4. Premi **▶ Avvia inoltro**. Con **■ Ferma** si interrompe.

**Esempio.** Per copiare i messaggi dal 42 al 61:

| Campo | Link |
|---|---|
| Link INIZIALE | `https://t.me/c/1234567890/42` |
| Link FINALE | `https://t.me/c/1234567890/61` |
| Link DESTINAZIONE | `https://t.me/c/9876543210/3` |

I link possono essere così: `t.me/nome/42` (pubblico), `t.me/c/ID/42` (privato),
`t.me/c/ID/TOPIC/42` (con topic). La prima volta prova con due o tre messaggi.

## Problemi comuni

| | |
|---|---|
| *Canale sorgente / destinazione non trovato* | Il tuo account non è in quel canale, o il link è sbagliato. Apri una volta il canale in Telegram e riprova. |
| *Nessun permesso di scrittura* | Nel canale di destinazione devi essere un amministratore che può pubblicare. |
| *Flood wait 120s* | Telegram ha chiesto una pausa. L'app aspetta da sola. Se capita spesso, allunga le pause. |
| *Errore: …* sotto i pulsanti | Di solito api_id o api_hash sbagliati, o manca la connessione. |
| Contatti, posizioni, sondaggi | Non si possono rimandare: al loro posto viene scritto un breve avviso. |
| Album | Le foto di un album vengono mandate una alla volta. |
| Video molto grandi | Ogni file viene caricato in memoria e poi rimandato: ci vogliono tempo e RAM. |
| Destinazione con i topic | I messaggi finiscono nel topic generale. |

## Avviarlo dal sorgente

```powershell
pip install -r requirements.txt
python nobuWardBot_gui.py     # finestra
python nobuWardBot.py         # terminale: Q + Invio per fermarlo
```

Per creare l'exe, in una cartella pulita **senza** `credenziali.json` e `session.session`:

```powershell
pip install pyinstaller telethon cryptg
pyinstaller --onefile --windowed --name NobuWardBot --icon icon.ico --add-data "icon.png;." nobuWardBot_gui.py
```

| File | Che cosa fa |
|---|---|
| `nobuWardBot_gui.py` | la versione con finestra, quella della release |
| `nobuWardBot.py` | la versione da terminale (v3.2) |

## Note

NobuWardBot è uno strumento indipendente, non affiliato a Telegram. Automatizzare
un account in modo abusivo può portare Telegram a limitarlo: lascia le pause.

---

<div align="center">
<sub>© 2026 Nobuscimmia. Tutti i diritti riservati.</sub>
</div>
