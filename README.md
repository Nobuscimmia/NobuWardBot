<div align="center">

<img src="icon.png" width="96" alt="NobuWardBot icon">

# NobuWardBot

**Copy a range of messages from one Telegram channel to another.**
Paste three links, press one button.

**English** · [Italiano](README.it.md)

[**⬇ Download for Windows**](../../releases/latest) · [First start](#first-start) · [How to use it](#how-to-use-it)

![Version](https://img.shields.io/badge/version-2.2-e94560)
![Platform](https://img.shields.io/badge/platform-Windows-444)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![Telethon](https://img.shields.io/badge/Telegram-Telethon-26A5E4?logo=telegram&logoColor=white)

<img src="docs/screenshots/forward.png" width="760" alt="NobuWardBot copying 20 messages">

</div>

---

## What it is

You give NobuWardBot the link of the first message, the link of the last one and
the link of any message in the destination channel. It reads everything in between
and sends it again as **new messages**, in the original order, without the
*"Forwarded from"* label.

It is useful to merge two channels of yours, move an archive or tidy up your
posts. It works with **your own Telegram account** (a *userbot*):
it sees the channels you are in, and posts where you are allowed to post.

> [!IMPORTANT]
> Use it only on **channels you own**, or where the owner has given you
> **permission** to copy the content. You are responsible for what you republish
> and for respecting Telegram's terms of service.

## Features

| | |
|---|---|
| 🔗 **Works from links** | Public and private channels, with or without topics. If you swap first and last message, it puts them right. |
| 📨 **Text and media** | Text, photos, videos, audio, voice messages, GIFs, stickers and documents, with their captions. |
| ⏱️ **Paced sending** | A random pause between messages, 3 to 5 seconds unless you change it. |
| 🚦 **Handles Telegram's limits** | If Telegram asks to slow down, it waits as long as requested and tries that message once more. |
| 📊 **Clear progress** | Progress bar, a log line for every message, final count of sent and failed. |
| ⏹️ **Stop at any time** | **Ferma** stops before the next message. |
| 🖥️ **Window or terminal** | The same job can also be done from the terminal script. |

<div align="center">
<img src="docs/screenshots/log.png" width="640" alt="Log of every message">
<br><sub>Screenshots use made-up data. The interface is in Italian: the buttons are translated below.</sub>
</div>

## Download & install

1. Download **`NobuWardBot.exe`** from the **[Releases](../../releases/latest)** page.
   No installation and no Python needed.
2. Put it in **a folder of its own**, for example `Documents\NobuWardBot`: it
   saves your settings next to itself.
3. Open it. The exe is not code-signed, so Windows may show *"Windows protected
   your PC"*: click **More info → Run anyway**.

## First start

You need two codes that identify *your* copy of the app to Telegram. They are free.

1. Open **[my.telegram.org](https://my.telegram.org)** and enter your phone number
   with the country code. The confirmation code arrives **inside Telegram**, not by SMS.
2. Choose **API development tools**. Write any title and short name, leave the rest
   as it is and press **Create application**.
3. Copy **App api_id** (a number) and **App api_hash** (32 characters).
4. In NobuWardBot, tab **Credenziali** (*Credentials*), fill in *API ID*, *API Hash*
   and your phone number, for example `+39…`. Press **Connetti** (*Connect*).
5. Telegram sends you a code: type it and press **Conferma** (*Confirm*). If you use
   two-step verification, the app asks for that password too.

<div align="center">
<img src="docs/screenshots/credentials.png" width="400" alt="Credentials">
<img src="docs/screenshots/code.png" width="400" alt="Typing the code">
</div>

When the dot turns green you are connected. Next time, just press **Connetti**: no code needed.

### Keep these files to yourself

| File | What is inside |
|---|---|
| `credenziali.json` | api_id, api_hash and phone number, readable by anyone |
| `session.session` | your open session: **whoever has it can enter your Telegram account** |

Never send them to anybody and never upload them. If they get out, open Telegram →
*Settings → Devices* and end that session.

## How to use it

1. In Telegram, right-click the **first** message to copy → **Copy Message Link**.
   On a phone, tap the message or its share arrow.
2. Do the same with the **last** message, and with **any** message of the destination channel.
3. Paste the three links in the **Inoltro** (*Forward*) tab: *INIZIALE* is the first,
   *FINALE* the last, *DESTINAZIONE* the destination.
4. Press **▶ Avvia inoltro** (*Start*). **■ Ferma** stops.

**Example.** To copy messages 42 to 61:

| Field | Link |
|---|---|
| Link INIZIALE | `https://t.me/c/1234567890/42` |
| Link FINALE | `https://t.me/c/1234567890/61` |
| Link DESTINAZIONE | `https://t.me/c/9876543210/3` |

Links can look like this: `t.me/name/42` (public), `t.me/c/ID/42` (private),
`t.me/c/ID/TOPIC/42` (with topics). Try with two or three messages first.

## Common problems

| | |
|---|---|
| *Canale sorgente / destinazione non trovato* | Your account is not in that channel, or the link is wrong. Open the channel in Telegram once and try again. |
| *Nessun permesso di scrittura* | You must be an administrator who can post in the destination channel. |
| *Flood wait 120s* | Telegram asked for a break. The app waits by itself. If it happens often, use longer pauses. |
| *Errore: …* under the buttons | Usually a wrong api_id or api_hash, or no connection. |
| Contacts, locations, polls | They cannot be re-sent: a short notice is posted instead. |
| Albums | Photos of an album are sent one by one. |
| Very large videos | Each file is loaded in memory and uploaded again, so it takes time and RAM. |
| Messages to a channel with topics | They go to the general topic. |

## Running from source

```powershell
pip install -r requirements.txt
python nobuWardBot_gui.py     # window
python nobuWardBot.py         # terminal: Q + Enter stops
```

To build the exe, in a clean folder **without** `credenziali.json` and `session.session`:

```powershell
pip install pyinstaller telethon cryptg
pyinstaller --onefile --windowed --name NobuWardBot --icon icon.ico --add-data "icon.png;." nobuWardBot_gui.py
```

| File | What it does |
|---|---|
| `nobuWardBot_gui.py` | the window version, the one in the release |
| `nobuWardBot.py` | the terminal version (v3.2) |

## Notes

NobuWardBot is an independent tool, not affiliated with Telegram. Automating an
account in an abusive way can lead Telegram to limit it: keep the pauses.

---

<div align="center">
<sub>© 2026 Nobuscimmia. All rights reserved.</sub>
</div>
