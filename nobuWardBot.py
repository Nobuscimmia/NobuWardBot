
# nobuWardBot.py — Userbot Telegram per inoltro messaggi tra canali
# Usa Telethon (ultima versione) con asyncio

import asyncio
import io
import json
import mimetypes
import os
import random
import re
import sys
import threading

from telethon import TelegramClient
from telethon.errors import (
    SessionPasswordNeededError,
    ChannelPrivateError,
    ChatWriteForbiddenError,
    FloodWaitError,
)
from telethon.tl.functions.channels import GetChannelsRequest
from telethon.tl.types import (
    InputChannel,
    MessageMediaPhoto,
    MessageMediaDocument,
    MessageMediaWebPage,
    MessageMediaContact,
    MessageMediaGeo,
    MessageMediaPoll,
)

# --- Percorso file credenziali ---
CREDENZIALI_FILE = "credenziali.json"
SESSIONE_FILE = "session"

# --- Flag globale per interruzione ---
interruzione_richiesta = False


def salva_credenziali(api_id, api_hash, telefono):
    dati = {"api_id": api_id, "api_hash": api_hash, "telefono": telefono}
    with open(CREDENZIALI_FILE, "w", encoding="utf-8") as f:
        json.dump(dati, f, indent=2)
    print("[OK] Credenziali salvate per il prossimo accesso.\n")


def carica_credenziali():
    if os.path.exists(CREDENZIALI_FILE):
        with open(CREDENZIALI_FILE, "r", encoding="utf-8") as f:
            dati = json.load(f)
        return dati.get("api_id"), dati.get("api_hash"), dati.get("telefono")
    return None, None, None


def chiedi_credenziali():
    print("=" * 55)
    print("  CONFIGURAZIONE CREDENZIALI TELEGRAM")
    print("  (Ottienile da https://my.telegram.org)")
    print("=" * 55)

    api_id_salvato, api_hash_salvato, telefono_salvato = carica_credenziali()

    if api_id_salvato and api_hash_salvato and telefono_salvato:
        print(f"\n[INFO] Credenziali trovate:")
        print(f"  API ID:   {api_id_salvato}")
        print(f"  API Hash: {api_hash_salvato[:8]}...")
        print(f"  Telefono: {telefono_salvato}")
        scelta = input("\nVuoi usare queste credenziali? (S/n): ").strip().lower()
        if scelta != "n":
            return int(api_id_salvato), api_hash_salvato, telefono_salvato

    while True:
        try:
            api_id = int(input("\nInserisci API ID: ").strip())
            break
        except ValueError:
            print("[ERRORE] L'API ID deve essere un numero intero.")

    api_hash = input("Inserisci API Hash: ").strip()
    if not api_hash:
        print("[ERRORE] L'API Hash non può essere vuoto.")
        sys.exit(1)

    telefono = input("Inserisci numero di telefono (es. +393331234567): ").strip()
    if not telefono.startswith("+"):
        print("[ERRORE] Il numero deve iniziare con '+' (formato internazionale).")
        sys.exit(1)

    salva_credenziali(api_id, api_hash, telefono)
    return api_id, api_hash, telefono


def parse_link_privato(link):
    """
    Estrae channel_ref e msg_id da link privati e pubblici.

    Formati supportati:
      https://t.me/c/ID/MSG_ID            → privato normale
      https://t.me/c/ID/THREAD_ID/MSG_ID  → privato con topic/forum
      https://t.me/username/MSG_ID         → pubblico normale
      https://t.me/username/THREAD/MSG_ID  → pubblico con topic/forum
    """
    link = link.strip()

    # Canale privato con topic: t.me/c/CHANNEL_ID/THREAD_ID/MSG_ID
    m = re.search(r"t\.me/c/(\d+)/\d+/(\d+)", link)
    if m:
        return int(m.group(1)), int(m.group(2)), True

    # Canale privato normale: t.me/c/CHANNEL_ID/MSG_ID
    m = re.search(r"t\.me/c/(\d+)/(\d+)", link)
    if m:
        return int(m.group(1)), int(m.group(2)), True

    # Canale pubblico con topic: t.me/USERNAME/THREAD_ID/MSG_ID
    m = re.search(r"t\.me/([^/?]+)/\d+/(\d+)", link)
    if m:
        return m.group(1), int(m.group(2)), False

    # Canale pubblico normale: t.me/USERNAME/MSG_ID
    m = re.search(r"t\.me/([^/?]+)/(\d+)", link)
    if m:
        return m.group(1), int(m.group(2)), False

    return None, None, None


async def risolvi_canale_da_link(client, link):
    """
    Restituisce (entita, msg_id) da un link Telegram, pubblico o privato.
    Per i canali privati usa il channel_id numerico (già nella sessione).
    """
    channel_ref, msg_id, privato = parse_link_privato(link)

    if channel_ref is None:
        return None, None

    if privato:
        # Telethon vuole l'ID in formato -100XXXXXXXXXX
        channel_id_full = int(f"-100{channel_ref}")
        try:
            entita = await client.get_entity(channel_id_full)
        except Exception:
            try:
                result = await client(GetChannelsRequest([InputChannel(channel_ref, access_hash=0)]))
                entita = result.chats[0] if result.chats else None
            except Exception as e:
                print(f"[ERRORE] Impossibile risolvere il canale privato: {e}")
                print("[INFO] Assicurati di far parte del canale e di averlo già aperto in Telegram.")
                return None, None
    else:
        try:
            entita = await client.get_entity(channel_ref)
        except Exception as e:
            print(f"[ERRORE] Impossibile risolvere il canale pubblico '{channel_ref}': {e}")
            return None, None

    return entita, msg_id


def tipo_messaggio(msg):
    if msg.media is None:
        return "Testo"
    if isinstance(msg.media, MessageMediaPhoto):
        return "Foto"
    if isinstance(msg.media, MessageMediaDocument):
        doc = msg.media.document
        if doc:
            for attr in doc.attributes:
                nome_classe = type(attr).__name__
                if nome_classe == "DocumentAttributeVideo":
                    return "Video"
                if nome_classe == "DocumentAttributeAudio":
                    return "Vocale" if getattr(attr, "voice", False) else "Audio"
                if nome_classe == "DocumentAttributeSticker":
                    return "Sticker"
                if nome_classe == "DocumentAttributeAnimated":
                    return "GIF"
        return "Documento"
    if isinstance(msg.media, MessageMediaWebPage):
        return "Link"
    if isinstance(msg.media, MessageMediaContact):
        return "Contatto"
    if isinstance(msg.media, MessageMediaGeo):
        return "Posizione"
    if isinstance(msg.media, MessageMediaPoll):
        return "Sondaggio"
    return "Altro"


def ascolta_tastiera():
    global interruzione_richiesta
    print("[INFO] Premi 'Q' + Invio in qualsiasi momento per interrompere.\n")
    while not interruzione_richiesta:
        try:
            tasto = input()
            if tasto.strip().lower() == "q":
                interruzione_richiesta = True
                print("\n[!] Interruzione richiesta... attendi la chiusura pulita.")
                break
        except EOFError:
            break


def barra_progresso(corrente, totale, larghezza=30):
    percentuale = corrente / totale if totale > 0 else 0
    riempimento = int(larghezza * percentuale)
    barra = "█" * riempimento + "░" * (larghezza - riempimento)
    return f"[{barra}] {percentuale * 100:.1f}%"


async def login(client, telefono):
    if not await client.is_user_authorized():
        print(f"\n[LOGIN] Invio codice di verifica a {telefono}...")
        await client.send_code_request(telefono)
        codice = input("[LOGIN] Inserisci il codice ricevuto su Telegram: ").strip()
        try:
            await client.sign_in(telefono, codice)
        except SessionPasswordNeededError:
            password = input("[LOGIN] Password 2FA richiesta: ").strip()
            await client.sign_in(password=password)
        print("[OK] Login effettuato con successo!\n")
    else:
        print("[OK] Sessione già attiva, nessun login necessario.\n")


async def chiedi_parametri_inoltro():
    print("=" * 55)
    print("  CONFIGURAZIONE INOLTRO MESSAGGI")
    print("=" * 55)
    print()
    print("  Incolla il link diretto al messaggio.")
    print("  Funziona sia per canali pubblici che privati")
    print("  (basta che tu ne faccia parte).")
    print()
    print("  Privato:        https://t.me/c/1234567890/42")
    print("  Privato+topic:  https://t.me/c/1234567890/38/4863")
    print("  Pubblico:       https://t.me/nomecanale/42")
    print()

    link_inizio = input("Link messaggio INIZIALE (sorgente): ").strip()
    link_fine   = input("Link messaggio FINALE   (sorgente): ").strip()

    ch_inizio, msg_inizio, _ = parse_link_privato(link_inizio)
    ch_fine,   msg_fine,   _ = parse_link_privato(link_fine)

    if ch_inizio is None or ch_fine is None:
        print("[ERRORE] Formato link non valido.")
        return None

    if str(ch_inizio) != str(ch_fine):
        print(f"[ERRORE] I due link puntano a canali diversi: '{ch_inizio}' vs '{ch_fine}'")
        return None

    if msg_inizio > msg_fine:
        msg_inizio, msg_fine = msg_fine, msg_inizio
        print("[INFO] Intervallo invertito automaticamente.")

    print()
    link_dest = input("Link di UN messaggio qualsiasi del canale DESTINAZIONE: ").strip()
    ch_dest, _, _ = parse_link_privato(link_dest)

    if ch_dest is None:
        print("[ERRORE] Formato link destinazione non valido.")
        return None

    return {
        "link_sorgente":    link_inizio,
        "link_destinazione": link_dest,
        "ch_sorgente":      ch_inizio,
        "ch_dest":          ch_dest,
        "msg_inizio":       msg_inizio,
        "msg_fine":         msg_fine,
    }


def file_con_nome(msg, dati):
    """I byte da soli arriverebbero come file "unnamed": servono nome e tipo."""
    doc = msg.media.document if isinstance(msg.media, MessageMediaDocument) else None
    nome = "foto.jpg"
    if doc:
        nome = next((a.file_name for a in doc.attributes if getattr(a, "file_name", None)), None) \
            or "file" + (mimetypes.guess_extension(doc.mime_type or "") or "")
    f = io.BytesIO(dati)
    f.name = nome
    return f, (doc.mime_type if doc else None)


async def invia_come_nuovo(client, entita_dest, msg):
    """Invia il messaggio senza la dicitura 'Inoltrato da'."""
    testo = msg.text or ""

    if msg.media is None:
        await client.send_message(entita_dest, testo)
        return

    if isinstance(msg.media, MessageMediaWebPage):
        if testo:
            await client.send_message(entita_dest, testo, link_preview=True)
        return

    if isinstance(msg.media, (MessageMediaContact, MessageMediaGeo, MessageMediaPoll)):
        avviso = f"[Contenuto non re-inviabile automaticamente]\n{testo}" if testo else "[Tipo non supportato]"
        await client.send_message(entita_dest, avviso)
        return

    # Foto, Video, Audio, Documento, GIF, Sticker, Vocale
    file_scaricato = await client.download_media(msg, file=bytes)
    if file_scaricato is None:
        if testo:
            await client.send_message(entita_dest, testo)
        return

    is_doc = isinstance(msg.media, MessageMediaDocument)
    force_doc = is_doc and not any(
        type(a).__name__ in ("DocumentAttributeVideo", "DocumentAttributeAudio", "DocumentAttributeAnimated", "DocumentAttributeSticker")
        for a in msg.media.document.attributes
    )

    f, mime = file_con_nome(msg, file_scaricato)
    await client.send_file(
        entita_dest,
        file=f, mime_type=mime,
        caption=testo or None,
        attributes=msg.media.document.attributes if is_doc else [],
        force_document=force_doc,
    )


async def inoltra_messaggi(client, parametri):
    global interruzione_richiesta
    interruzione_richiesta = False

    entita_sorgente, _ = await risolvi_canale_da_link(client, parametri["link_sorgente"])
    if entita_sorgente is None:
        return
    print(f"[OK] Canale sorgente: {getattr(entita_sorgente, 'title', parametri['ch_sorgente'])}")

    entita_dest, _ = await risolvi_canale_da_link(client, parametri["link_destinazione"])
    if entita_dest is None:
        return
    print(f"[OK] Canale destinazione: {getattr(entita_dest, 'title', parametri['ch_dest'])}")

    msg_inizio = parametri["msg_inizio"]
    msg_fine   = parametri["msg_fine"]

    ids_richiesti = list(range(msg_inizio, msg_fine + 1))
    print(f"\n[INFO] Recupero messaggi da ID {msg_inizio} a {msg_fine}...")
    print(f"[INFO] Totale ID da verificare: {len(ids_richiesti)}")

    messaggi_validi = []
    for i in range(0, len(ids_richiesti), 100):
        blocco = ids_richiesti[i : i + 100]
        try:
            risultati = await client.get_messages(entita_sorgente, ids=blocco)
            for msg in risultati:
                if msg is not None:
                    messaggi_validi.append(msg)
        except Exception as e:
            print(f"[ERRORE] Errore nel recupero messaggi (blocco {i}): {e}")

    if not messaggi_validi:
        print("[ERRORE] Nessun messaggio trovato nell'intervallo specificato.")
        return

    messaggi_validi.sort(key=lambda m: m.id)
    totale = len(messaggi_validi)
    print(f"[OK] Trovati {totale} messaggi validi da inviare.\n")

    thread_tastiera = threading.Thread(target=ascolta_tastiera, daemon=True)
    thread_tastiera.start()

    inoltrati = 0
    errori = 0

    for idx, msg in enumerate(messaggi_validi, 1):
        if interruzione_richiesta:
            print(f"\n{'=' * 55}")
            print(f"  PROCESSO INTERROTTO DALL'UTENTE")
            print(f"  Inviati: {inoltrati}/{totale} | Errori: {errori}")
            print(f"{'=' * 55}")
            return

        tipo = tipo_messaggio(msg)
        data_msg = msg.date.strftime("%d/%m/%Y %H:%M") if msg.date else "N/D"
        progresso = barra_progresso(idx, totale)

        print(f"Invio {idx}/{totale} (ID: {msg.id}) - {tipo} del {data_msg} ... ", end="", flush=True)

        try:
            await invia_come_nuovo(client, entita_dest, msg)
            inoltrati += 1
            print(f"OK  {progresso}")
        except FloodWaitError as e:
            attesa = e.seconds
            print(f"FLOOD WAIT ({attesa}s)")
            await asyncio.sleep(attesa)
            try:
                await invia_come_nuovo(client, entita_dest, msg)
                inoltrati += 1
                print(f"  -> Riprovato: OK  {progresso}")
            except Exception as e2:
                errori += 1
                print(f"  -> Riprovato: ERRORE - {e2}")
        except ChatWriteForbiddenError:
            errori += 1
            print("ERRORE - Non hai i permessi di scrittura nel canale destinazione.")
            break
        except Exception as e:
            errori += 1
            print(f"ERRORE - {e}")

        if idx < totale and not interruzione_richiesta:
            ritardo = random.uniform(3.0, 5.0)
            await asyncio.sleep(ritardo)

    print(f"\n{'=' * 55}")
    print(f"  COMPLETATO!")
    print(f"  Inviati: {inoltrati}/{totale} | Errori: {errori}")
    print(f"{'=' * 55}")


async def main():
    print()
    print("╔═══════════════════════════════════════════════════════╗")
    print("║         nobuWardBot v3.2 — Telegram Forwarder       ║")
    print("║    Supporto canali privati via link al messaggio      ║")
    print("╚═══════════════════════════════════════════════════════╝")
    print()

    api_id, api_hash, telefono = chiedi_credenziali()
    client = TelegramClient(SESSIONE_FILE, api_id, api_hash)

    try:
        await client.start(phone=telefono)
        await login(client, telefono)

        utente = await client.get_me()
        print(f"[OK] Connesso come: {utente.first_name} (@{utente.username or 'N/D'})\n")

        while True:
            parametri = await chiedi_parametri_inoltro()
            if parametri is None:
                continua = input("\nVuoi riprovare? (S/n): ").strip().lower()
                if continua == "n":
                    break
                continue

            await inoltra_messaggi(client, parametri)

            print()
            scelta = input("Vuoi fare un altro inoltro? (S/n): ").strip().lower()
            if scelta == "n":
                print("\n[INFO] Chiusura del programma. Arrivederci!")
                break
            print("\n[INFO] Riavvio selezione...\n")

    except KeyboardInterrupt:
        print("\n\n[!] Interruzione manuale (Ctrl+C). Chiusura...")
    except Exception as e:
        print(f"\n[ERRORE CRITICO] {e}")
    finally:
        await client.disconnect()
        print("[OK] Disconnesso da Telegram.")


if __name__ == "__main__":
    asyncio.run(main())
