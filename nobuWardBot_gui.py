"""
nobuWardBot GUI v1.0
Interfaccia grafica per l'inoltro messaggi Telegram senza "Inoltrato da".
Dipendenze: pip install telethon
"""

import asyncio
import io
import json
import mimetypes
import os
import random
import re
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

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

CREDENZIALI_FILE = "credenziali.json"
SESSIONE_FILE    = "session"

# ── colori ──────────────────────────────────────────────────────────────────
BG        = "#1a1a2e"
BG2       = "#16213e"
BG3       = "#0f3460"
ACCENT    = "#e94560"
ACCENT2   = "#53d8fb"
FG        = "#e0e0e0"
FG_DIM    = "#8888aa"
GREEN     = "#4ade80"
RED_ERR   = "#f87171"
YELLOW    = "#fbbf24"
FONT_MAIN = ("Segoe UI", 10)
FONT_MONO = ("Consolas", 9)
FONT_HEAD = ("Segoe UI", 12, "bold")


# ════════════════════════════════════════════════════════════════════════════
# Logica Telegram (asincrona)
# ════════════════════════════════════════════════════════════════════════════

def parse_link(link):
    link = link.strip()
    m = re.search(r"t\.me/c/(\d+)/\d+/(\d+)", link)
    if m:
        return int(m.group(1)), int(m.group(2)), True
    m = re.search(r"t\.me/c/(\d+)/(\d+)", link)
    if m:
        return int(m.group(1)), int(m.group(2)), True
    m = re.search(r"t\.me/([^/?]+)/\d+/(\d+)", link)
    if m:
        return m.group(1), int(m.group(2)), False
    m = re.search(r"t\.me/([^/?]+)/(\d+)", link)
    if m:
        return m.group(1), int(m.group(2)), False
    return None, None, None


async def risolvi_canale(client, link):
    ref, msg_id, privato = parse_link(link)
    if ref is None:
        return None, None
    if privato:
        try:
            entita = await client.get_entity(int(f"-100{ref}"))
        except Exception:
            try:
                r = await client(GetChannelsRequest([InputChannel(ref, access_hash=0)]))
                entita = r.chats[0] if r.chats else None
            except Exception:
                return None, None
    else:
        try:
            entita = await client.get_entity(ref)
        except Exception:
            return None, None
    return entita, msg_id


def tipo_msg(msg):
    if msg.media is None:
        return "Testo"
    if isinstance(msg.media, MessageMediaPhoto):
        return "Foto"
    if isinstance(msg.media, MessageMediaDocument):
        doc = msg.media.document
        if doc:
            for a in doc.attributes:
                n = type(a).__name__
                if n == "DocumentAttributeVideo":   return "Video"
                if n == "DocumentAttributeAudio":   return "Vocale" if getattr(a, "voice", False) else "Audio"
                if n == "DocumentAttributeSticker": return "Sticker"
                if n == "DocumentAttributeAnimated":return "GIF"
        return "Documento"
    if isinstance(msg.media, MessageMediaWebPage):  return "Link"
    if isinstance(msg.media, MessageMediaContact):  return "Contatto"
    if isinstance(msg.media, MessageMediaGeo):      return "Posizione"
    if isinstance(msg.media, MessageMediaPoll):     return "Sondaggio"
    return "Altro"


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


async def invia_come_nuovo(client, dest, msg):
    testo = msg.text or ""
    if msg.media is None:
        await client.send_message(dest, testo)
        return
    if isinstance(msg.media, MessageMediaWebPage):
        if testo:
            await client.send_message(dest, testo, link_preview=True)
        return
    if isinstance(msg.media, (MessageMediaContact, MessageMediaGeo, MessageMediaPoll)):
        await client.send_message(dest, f"[Tipo non re-inviabile]\n{testo}" if testo else "[Tipo non supportato]")
        return
    raw = await client.download_media(msg, file=bytes)
    if raw is None:
        if testo:
            await client.send_message(dest, testo)
        return
    is_doc   = isinstance(msg.media, MessageMediaDocument)
    force_doc = is_doc and not any(
        type(a).__name__ in ("DocumentAttributeVideo","DocumentAttributeAudio","DocumentAttributeAnimated", "DocumentAttributeSticker")
        for a in msg.media.document.attributes
    )
    f, mime = file_con_nome(msg, raw)
    await client.send_file(
        dest, file=f, mime_type=mime, caption=testo or None,
        attributes=msg.media.document.attributes if is_doc else [],
        force_document=force_doc,
    )


# ════════════════════════════════════════════════════════════════════════════
# App GUI
# ════════════════════════════════════════════════════════════════════════════

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("nobuWardBot")
        self.geometry("780x640")
        self.minsize(680, 560)
        self.configure(bg=BG)

        # Icona della finestra (accanto allo script o dentro l'exe)
        try:
            self.iconphoto(True, tk.PhotoImage(
                file=os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")))
        except Exception:
            pass

        self.client        = None
        self.loop          = asyncio.new_event_loop()
        self.stop_flag     = threading.Event()
        self.worker_thread = None

        self._load_creds()
        self._build_ui()

    # ── credenziali ──────────────────────────────────────────────────────────

    def _load_creds(self):
        self.api_id   = tk.StringVar()
        self.api_hash = tk.StringVar()
        self.telefono = tk.StringVar()
        if os.path.exists(CREDENZIALI_FILE):
            try:
                with open(CREDENZIALI_FILE) as f:
                    d = json.load(f)
                self.api_id.set(d.get("api_id", ""))
                self.api_hash.set(d.get("api_hash", ""))
                self.telefono.set(d.get("telefono", ""))
            except Exception:
                pass

    def _save_creds(self):
        try:
            with open(CREDENZIALI_FILE, "w") as f:
                json.dump({
                    "api_id":   self.api_id.get(),
                    "api_hash": self.api_hash.get(),
                    "telefono": self.telefono.get(),
                }, f, indent=2)
        except Exception:
            pass

    # ── costruzione interfaccia ───────────────────────────────────────────────

    def _build_ui(self):
        # ── header ──
        hdr = tk.Frame(self, bg=BG2, pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="nobuWardBot", font=("Segoe UI", 18, "bold"),
                 fg=ACCENT, bg=BG2).pack(side="left", padx=20)
        tk.Label(hdr, text="v2.2 — inoltro senza 'Inoltrato da'",
                 font=("Segoe UI", 9), fg=FG_DIM, bg=BG2).pack(side="left")

        # ── notebook (schede) ──
        style = ttk.Style(self)
        style.theme_use("default")
        style.configure("TNotebook",          background=BG,  borderwidth=0)
        style.configure("TNotebook.Tab",      background=BG2, foreground=FG_DIM,
                        padding=[14, 6], font=("Segoe UI", 9))
        style.map("TNotebook.Tab",
                  background=[("selected", BG3)],
                  foreground=[("selected", ACCENT2)])

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=16, pady=12)

        self._tab_creds(nb)
        self._tab_forward(nb)
        self._tab_log(nb)

    # ── scheda Credenziali ────────────────────────────────────────────────────

    def _tab_creds(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="  Credenziali  ")

        self._section(f, "Credenziali Telegram API").pack(fill="x", pady=(16,4))
        tk.Label(f, text="Ottienile su  https://my.telegram.org",
                 fg=FG_DIM, bg=BG, font=FONT_MAIN).pack(anchor="w", padx=24)

        box = tk.Frame(f, bg=BG2, bd=0)
        box.pack(fill="x", padx=20, pady=12)

        entries = [
            ("API ID",        self.api_id,   False),
            ("API Hash",      self.api_hash, True),
            ("Numero (es. +39...)", self.telefono, False),
        ]
        for label, var, hide in entries:
            row = tk.Frame(box, bg=BG2)
            row.pack(fill="x", padx=16, pady=6)
            tk.Label(row, text=label, fg=FG_DIM, bg=BG2,
                     font=FONT_MAIN, width=22, anchor="w").pack(side="left")
            e = tk.Entry(row, textvariable=var, bg=BG3, fg=FG,
                         insertbackground=FG, relief="flat",
                         font=FONT_MAIN, bd=4,
                         show="•" if hide else "")
            e.pack(side="left", fill="x", expand=True)

        # pulsanti
        btn_row = tk.Frame(f, bg=BG)
        btn_row.pack(pady=8)
        self._btn(btn_row, "Salva credenziali", self._salva_creds, ACCENT).pack(side="left", padx=6)
        self._btn(btn_row, "Connetti", self._connetti, ACCENT2).pack(side="left", padx=6)

        # stato connessione
        self.lbl_stato = tk.Label(f, text="● Non connesso", fg=RED_ERR,
                                  bg=BG, font=FONT_MAIN)
        self.lbl_stato.pack(pady=4)

        # frame codice OTP (nascosto inizialmente)
        self.frame_otp = tk.Frame(f, bg=BG)
        tk.Label(self.frame_otp, text="Codice OTP ricevuto su Telegram:",
                 fg=FG, bg=BG, font=FONT_MAIN).pack(side="left", padx=(0,8))
        self.otp_var = tk.StringVar()
        tk.Entry(self.frame_otp, textvariable=self.otp_var, width=12,
                 bg=BG3, fg=FG, insertbackground=FG,
                 relief="flat", font=FONT_MAIN, bd=4).pack(side="left")
        self._btn(self.frame_otp, "Conferma", self._conferma_otp, ACCENT2).pack(side="left", padx=6)

        self.frame_2fa = tk.Frame(f, bg=BG)
        tk.Label(self.frame_2fa, text="Password 2FA:", fg=FG, bg=BG,
                 font=FONT_MAIN).pack(side="left", padx=(0,8))
        self.pwd_var = tk.StringVar()
        tk.Entry(self.frame_2fa, textvariable=self.pwd_var, show="•", width=20,
                 bg=BG3, fg=FG, insertbackground=FG,
                 relief="flat", font=FONT_MAIN, bd=4).pack(side="left")
        self._btn(self.frame_2fa, "Conferma", self._conferma_2fa, ACCENT2).pack(side="left", padx=6)

        self._otp_event  = threading.Event()
        self._pwd_event  = threading.Event()

    def _salva_creds(self):
        self._save_creds()
        self._log("Credenziali salvate.")

    def _connetti(self):
        self._save_creds()
        self.lbl_stato.config(text="● Connessione in corso…", fg=YELLOW)
        threading.Thread(target=self._run_connetti, daemon=True).start()

    def _run_connetti(self):
        try:
            self.client = TelegramClient(SESSIONE_FILE,
                                         int(self.api_id.get()),
                                         self.api_hash.get())
            self.loop.run_until_complete(self._async_connetti())
        except Exception as e:
            errore = str(e)   # "e" non esiste piu' quando la lambda viene eseguita
            self.after(0, lambda: self.lbl_stato.config(
                text=f"● Errore: {errore}", fg=RED_ERR))

    async def _async_connetti(self):
        await self.client.connect()
        if not await self.client.is_user_authorized():
            await self.client.send_code_request(self.telefono.get())
            self.after(0, lambda: self.frame_otp.pack(pady=8))
            self._otp_event.clear()
            self._otp_event.wait()
            codice = self.otp_var.get().strip()
            self.after(0, lambda: self.frame_otp.pack_forget())
            try:
                await self.client.sign_in(self.telefono.get(), codice)
            except SessionPasswordNeededError:
                self.after(0, lambda: self.frame_2fa.pack(pady=8))
                self._pwd_event.clear()
                self._pwd_event.wait()
                pwd = self.pwd_var.get().strip()
                self.after(0, lambda: self.frame_2fa.pack_forget())
                await self.client.sign_in(password=pwd)

        me = await self.client.get_me()
        nome = f"{me.first_name} (@{me.username or 'N/D'})"
        self.after(0, lambda: self.lbl_stato.config(
            text=f"● Connesso come {nome}", fg=GREEN))
        self._log(f"Connesso come {nome}")

    def _conferma_otp(self):
        self._otp_event.set()

    def _conferma_2fa(self):
        self._pwd_event.set()

    # ── scheda Inoltro ────────────────────────────────────────────────────────

    def _tab_forward(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="  Inoltro  ")

        self._section(f, "Link messaggi").pack(fill="x", pady=(16,4))

        hint = ("Incolla i link ai messaggi di Telegram.\n"
                "Privato: https://t.me/c/ID/MSG   •   "
                "Con topic: https://t.me/c/ID/THREAD/MSG")
        tk.Label(f, text=hint, fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                 justify="left").pack(anchor="w", padx=24)

        box = tk.Frame(f, bg=BG2)
        box.pack(fill="x", padx=20, pady=10)

        self.link_start  = tk.StringVar()
        self.link_end    = tk.StringVar()
        self.link_dest   = tk.StringVar()

        fields = [
            ("Link INIZIALE (sorgente)", self.link_start),
            ("Link FINALE   (sorgente)", self.link_end),
            ("Link DESTINAZIONE (un qualsiasi messaggio)", self.link_dest),
        ]
        for label, var in fields:
            row = tk.Frame(box, bg=BG2)
            row.pack(fill="x", padx=16, pady=6)
            tk.Label(row, text=label, fg=FG_DIM, bg=BG2,
                     font=FONT_MAIN, width=38, anchor="w").pack(side="left")
            tk.Entry(row, textvariable=var, bg=BG3, fg=FG,
                     insertbackground=FG, relief="flat",
                     font=FONT_MAIN, bd=4).pack(side="left", fill="x", expand=True)

        # delay
        delay_row = tk.Frame(f, bg=BG)
        delay_row.pack(fill="x", padx=24, pady=4)
        tk.Label(delay_row, text="Ritardo tra messaggi (secondi):",
                 fg=FG_DIM, bg=BG, font=FONT_MAIN).pack(side="left")
        self.delay_min = tk.DoubleVar(value=3.0)
        self.delay_max = tk.DoubleVar(value=5.0)
        tk.Label(delay_row, text=" min:", fg=FG_DIM, bg=BG, font=FONT_MAIN).pack(side="left")
        tk.Spinbox(delay_row, from_=1, to=30, textvariable=self.delay_min,
                   width=5, bg=BG3, fg=FG, buttonbackground=BG3,
                   relief="flat", font=FONT_MAIN).pack(side="left", padx=4)
        tk.Label(delay_row, text="max:", fg=FG_DIM, bg=BG, font=FONT_MAIN).pack(side="left")
        tk.Spinbox(delay_row, from_=1, to=60, textvariable=self.delay_max,
                   width=5, bg=BG3, fg=FG, buttonbackground=BG3,
                   relief="flat", font=FONT_MAIN).pack(side="left", padx=4)

        # barra progresso
        prog_frame = tk.Frame(f, bg=BG)
        prog_frame.pack(fill="x", padx=24, pady=8)
        self.progress_var = tk.DoubleVar(value=0)
        style = ttk.Style()
        style.configure("custom.Horizontal.TProgressbar",
                        troughcolor=BG2, background=ACCENT2, thickness=14)
        self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var,
                                            maximum=100,
                                            style="custom.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x", expand=True)
        self.lbl_progress = tk.Label(prog_frame, text="In attesa…",
                                     fg=FG_DIM, bg=BG, font=FONT_MAIN)
        self.lbl_progress.pack(anchor="w", pady=2)

        # pulsanti azione
        act = tk.Frame(f, bg=BG)
        act.pack(pady=8)
        self.btn_avvia = self._btn(act, "▶  Avvia inoltro", self._avvia, ACCENT)
        self.btn_avvia.pack(side="left", padx=8)
        self.btn_stop = self._btn(act, "■  Ferma", self._ferma, RED_ERR)
        self.btn_stop.pack(side="left", padx=8)
        self.btn_stop.config(state="disabled")

    # ── scheda Log ───────────────────────────────────────────────────────────

    def _tab_log(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="  Log  ")
        self._section(f, "Output").pack(fill="x", pady=(16,4))
        self.log_box = scrolledtext.ScrolledText(
            f, bg=BG2, fg=FG, font=FONT_MONO,
            insertbackground=FG, relief="flat",
            state="disabled", wrap="word",
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(0,12))
        self.log_box.tag_config("ok",    foreground=GREEN)
        self.log_box.tag_config("err",   foreground=RED_ERR)
        self.log_box.tag_config("warn",  foreground=YELLOW)
        self.log_box.tag_config("info",  foreground=ACCENT2)
        self._btn(f, "Pulisci log", self._clear_log, FG_DIM).pack(pady=(0,10))

    # ── helper UI ────────────────────────────────────────────────────────────

    def _section(self, parent, title):
        frame = tk.Frame(parent, bg=BG)
        tk.Label(frame, text=title, font=FONT_HEAD, fg=ACCENT2, bg=BG).pack(
            side="left", padx=24)
        tk.Frame(frame, bg=BG3, height=1).pack(side="left", fill="x", expand=True, padx=8)
        return frame

    def _btn(self, parent, text, cmd, color):
        b = tk.Button(
            parent, text=text, command=cmd,
            bg=BG3, fg=color, activebackground=BG2, activeforeground=color,
            relief="flat", font=("Segoe UI", 9, "bold"),
            padx=14, pady=6, cursor="hand2", bd=0,
        )
        b.bind("<Enter>", lambda e: b.config(bg=BG2))
        b.bind("<Leave>", lambda e: b.config(bg=BG3))
        return b

    def _log(self, msg, tag=""):
        def _do():
            self.log_box.config(state="normal")
            self.log_box.insert("end", msg + "\n", tag)
            self.log_box.see("end")
            self.log_box.config(state="disabled")
        self.after(0, _do)

    def _clear_log(self):
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

    def _set_progress(self, current, total, text=""):
        pct = (current / total * 100) if total > 0 else 0
        self.after(0, lambda: self.progress_var.set(pct))
        self.after(0, lambda: self.lbl_progress.config(
            text=text or f"{current}/{total}  ({pct:.0f}%)"))

    # ── avvio / stop ─────────────────────────────────────────────────────────

    def _avvia(self):
        if self.client is None:
            messagebox.showwarning("Non connesso",
                                   "Prima connettiti dalla scheda Credenziali.")
            return

        ls = self.link_start.get().strip()
        le = self.link_end.get().strip()
        ld = self.link_dest.get().strip()

        ch_s, ms, _ = parse_link(ls)
        ch_e, me, _ = parse_link(le)
        ch_d, _,  _ = parse_link(ld)

        if None in (ch_s, ch_e, ch_d):
            messagebox.showerror("Link non valido",
                                 "Controlla i link inseriti. Formato atteso:\n"
                                 "https://t.me/c/ID/MSG  oppure  https://t.me/c/ID/THREAD/MSG")
            return

        if str(ch_s) != str(ch_e):
            messagebox.showerror("Errore",
                                 "I due link sorgente puntano a canali diversi.")
            return

        if ms > me:
            ms, me = me, ms

        self.stop_flag.clear()
        self.btn_avvia.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._set_progress(0, 1, "Avvio…")

        self.worker_thread = threading.Thread(
            target=self._run_forward,
            args=(ls, ld, ms, me),
            daemon=True,
        )
        self.worker_thread.start()

    def _ferma(self):
        self.stop_flag.set()
        self._log("Interruzione richiesta…", "warn")

    def _run_forward(self, link_src, link_dst, msg_start, msg_end):
        self.loop.run_until_complete(
            self._async_forward(link_src, link_dst, msg_start, msg_end))
        self.after(0, lambda: self.btn_avvia.config(state="normal"))
        self.after(0, lambda: self.btn_stop.config(state="disabled"))

    async def _async_forward(self, link_src, link_dst, msg_start, msg_end):
        entita_src, _ = await risolvi_canale(self.client, link_src)
        if entita_src is None:
            self._log("Canale sorgente non trovato.", "err")
            return
        self._log(f"Sorgente: {getattr(entita_src, 'title', '?')}", "info")

        entita_dst, _ = await risolvi_canale(self.client, link_dst)
        if entita_dst is None:
            self._log("Canale destinazione non trovato.", "err")
            return
        self._log(f"Destinazione: {getattr(entita_dst, 'title', '?')}", "info")

        ids = list(range(msg_start, msg_end + 1))
        self._log(f"Recupero {len(ids)} ID…")
        self._set_progress(0, len(ids), "Recupero messaggi…")

        validi = []
        for i in range(0, len(ids), 100):
            if self.stop_flag.is_set():
                break
            blocco = ids[i:i+100]
            try:
                risultati = await self.client.get_messages(entita_src, ids=blocco)
                validi.extend(m for m in risultati if m is not None)
            except Exception as e:
                self._log(f"Errore blocco {i}: {e}", "err")

        validi.sort(key=lambda m: m.id)
        totale = len(validi)
        self._log(f"Trovati {totale} messaggi validi.", "ok")

        inviati = errori = 0
        for idx, msg in enumerate(validi, 1):
            if self.stop_flag.is_set():
                self._log(f"Interrotto. Inviati {inviati}/{totale}.", "warn")
                break

            tipo   = tipo_msg(msg)
            data   = msg.date.strftime("%d/%m/%Y %H:%M") if msg.date else "?"
            self._log(f"[{idx}/{totale}] {tipo}  {data}  ID:{msg.id}")
            self._set_progress(idx, totale, f"Invio {idx}/{totale}…")

            try:
                await invia_come_nuovo(self.client, entita_dst, msg)
                inviati += 1
                self._log(f"  → OK", "ok")
            except FloodWaitError as e:
                self._log(f"  Flood wait {e.seconds}s…", "warn")
                await asyncio.sleep(e.seconds)
                try:
                    await invia_come_nuovo(self.client, entita_dst, msg)
                    inviati += 1
                    self._log(f"  → Riprovato OK", "ok")
                except Exception as e2:
                    errori += 1
                    self._log(f"  → Errore: {e2}", "err")
            except ChatWriteForbiddenError:
                errori += 1
                self._log("Nessun permesso di scrittura nella destinazione.", "err")
                break
            except Exception as e:
                errori += 1
                self._log(f"  → Errore: {e}", "err")

            if idx < totale and not self.stop_flag.is_set():
                attesa = random.uniform(self.delay_min.get(), self.delay_max.get())
                await asyncio.sleep(attesa)

        self._set_progress(totale, totale, f"Completato — inviati {inviati}/{totale}, errori {errori}")
        self._log(f"\nCompletato. Inviati: {inviati}/{totale}  Errori: {errori}",
                  "ok" if errori == 0 else "warn")


if __name__ == "__main__":
    app = App()
    app.mainloop()
