# © 2026 Sabino Gervasio · os.getenv("GMAIL_USER", "your@email.com") · ${GUMROAD_USERNAME}.gumroad.com
# Data: 2026-05-02 | Progetto: radiOOracle / SportsOracle_Ultra
# Tutti i diritti riservati — All rights reserved.
"""
radio_telegram.py — Bot Telegram per radiOOracle

Comandi disponibili:
  /start       — Benvenuto + menu
  /pronostici  — Pronostici Sports Oracle (oggi)
  /notizie     — Ultime notizie ANSA
  /radio       — Ultimo episodio radio MP3
  /status      — Stato della radio

Modalità:
    python radio_telegram.py --setup              # configura token/chat_id
    python radio_telegram.py --bot                # polling interattivo (risponde a comandi)
    python radio_telegram.py --daemon             # watch episodi + post automatici
    python radio_telegram.py --daily              # invia recap pronostici giornaliero
    python radio_telegram.py --notizie            # invia notizie ora
    python radio_telegram.py --pronostici         # invia pronostici ora

Setup:
  1. Crea bot su @BotFather → /newbot → copia TOKEN
  2. Aggiungi bot al canale come admin
  3. Trova CHAT_ID: manda /getid al bot oppure usa getUpdates
  4. Esegui: python radio_telegram.py --setup
"""
import os
import sys, time, json, subprocess, argparse, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

ORACLE_DIR   = Path("os.getenv("ORACLE_DIR", str(Path.home() / "SportsOracle_Ultra"))")
PODCAST_DIR  = Path("os.getenv("USER_HOME", str(Path.home())) + "/Podcast_SportsOracle")
CONFIG_FILE  = ORACLE_DIR / "variables" / ".telegram_config"
PYTHON       = "os.getenv("USER_HOME", str(Path.home())) + "/miniconda3/python.exe"

GUMROAD_LINK = "https://${GUMROAD_USERNAME}.gumroad.com/l/ptpqus"
RADIO_URL    = "http://localhost:8765"


# ── Config ────────────────────────────────────────────────────────────────────

def load_config() -> dict:
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    return {}

def save_config(token: str, chat_id: str):
    CONFIG_FILE.parent.mkdir(exist_ok=True)
    cfg = load_config()
    cfg.update({"token": token, "chat_id": chat_id})
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print(f"Config salvata in {CONFIG_FILE}")

def get_creds() -> tuple[str, str]:
    cfg = load_config()
    token = cfg.get("token", "")
    chat_id = cfg.get("chat_id", "")
    if not token or not chat_id:
        print("Credenziali Telegram mancanti. Esegui: python radio_telegram.py --setup")
        sys.exit(1)
    return token, chat_id


# ── API Telegram ──────────────────────────────────────────────────────────────

def _api(token: str, method: str, payload: dict) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        return {"ok": False, "error": f"HTTP {e.code}: {body}"}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def send_message(token: str, chat_id: str, text: str, disable_preview: bool = True) -> bool:
    resp = _api(token, "sendMessage", {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": disable_preview,
    })
    ok = resp.get("ok", False)
    if not ok:
        print(f"  ✗ sendMessage: {resp.get('error', resp)}")
    return ok

def send_audio(token: str, chat_id: str, audio_path: Path, caption: str = "") -> bool:
    url = f"https://api.telegram.org/bot{token}/sendAudio"
    boundary = "----TgBoundaryOracle"
    audio_data = audio_path.read_bytes()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="parse_mode"\r\n\r\nMarkdown\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="audio"; filename="{audio_path.name}"\r\n'
        f"Content-Type: audio/mpeg\r\n\r\n"
    ).encode() + audio_data + f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            resp = json.loads(r.read())
            if resp.get("ok"):
                print(f"  ✓ Audio postato: {audio_path.name}")
                return True
            print(f"  ✗ sendAudio: {resp}")
            return False
    except Exception as e:
        print(f"  ✗ Audio error: {e}")
        return False

def get_updates(token: str, offset: int = 0) -> list[dict]:
    resp = _api(token, "getUpdates", {"offset": offset, "timeout": 30, "limit": 10})
    if resp.get("ok"):
        return resp.get("result", [])
    return []

def set_commands(token: str):
    commands = [
        {"command": "start",      "description": "Benvenuto e menu"},
        {"command": "pronostici", "description": "Pronostici di oggi"},
        {"command": "notizie",    "description": "Ultime notizie ANSA"},
        {"command": "radio",      "description": "Ultimo episodio radio"},
        {"command": "status",     "description": "Stato della radio"},
    ]
    resp = _api(token, "setMyCommands", {"commands": commands})
    print("Comandi registrati." if resp.get("ok") else f"Comandi falliti: {resp}")


# ── Contenuti ─────────────────────────────────────────────────────────────────

def get_latest_episode() -> Path | None:
    episodes = sorted(PODCAST_DIR.glob("*.mp3"), key=lambda f: f.stat().st_mtime, reverse=True)
    return episodes[0] if episodes else None

def episode_caption(ep: Path) -> str:
    ts = datetime.fromtimestamp(ep.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
    return (
        f"📻 *radiOOracle — Episodio radio*\n"
        f"📅 {ts}\n\n"
        f"Notizie ANSA + pronostici AI + musica Suno.\n"
        f"Analisi statistica: modello Poisson + Kelly.\n\n"
        f"🛒 Tool completo: {GUMROAD_LINK}\n"
        f"_Gioca responsabilmente._"
    )

def fetch_news_text() -> str:
    """Legge news dalla cache o le recupera live."""
    cache = ORACLE_DIR / "variables" / "news_cache.json"
    if cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            items = data.get("items", [])
            if items:
                lines = [f"📰 *Ultime notizie ANSA* — {datetime.now().strftime('%d/%m %H:%M')}\n"]
                for item in items[:8]:
                    cat = item.get("category", "")
                    title = item.get("title", "")
                    emoji = {"sport": "⚽", "italia": "🇮🇹", "cronaca": "🔴",
                             "economia": "💶", "mondo": "🌍", "tech": "💻", "cultura": "🎭"}.get(cat, "•")
                    lines.append(f"{emoji} {title}")
                lines.append(f"\n📻 _Ascolta radiOOracle: {RADIO_URL}_")
                return "\n".join(lines)
        except Exception:
            pass

    # Fallback: lancia radio_news.py per aggiornare la cache
    try:
        subprocess.run([PYTHON, str(ORACLE_DIR / "radio_news.py")],
                       capture_output=True, timeout=30, cwd=str(ORACLE_DIR))
        if cache.exists():
            return fetch_news_text()
    except Exception:
        pass
    return "📰 Notizie non disponibili al momento. Riprova tra poco."

def fetch_pronostici_text() -> str:
    """Genera pronostici con oracle_ultra.py e formatta per Telegram."""
    today = datetime.now().strftime("%Y%m%d")
    cache_file = ORACLE_DIR / "variables" / f"oracle_tg_{today}.txt"

    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")

    lines = [f"⚽ *Pronostici Sports Oracle* — {datetime.now().strftime('%d/%m/%Y')}\n"]
    try:
        result = subprocess.run(
            [PYTHON, str(ORACLE_DIR / "oracle_ultra.py"), "--comp", "SA", "--brief"],
            capture_output=True, text=True, timeout=60,
            encoding="utf-8", cwd=str(ORACLE_DIR),
        )
        raw = result.stdout.strip()
        if raw:
            for line in raw.splitlines()[:25]:
                lines.append(line)
        else:
            lines.append("Dati non disponibili oggi. Controlla la connessione.")
    except subprocess.TimeoutExpired:
        lines.append("Timeout nel calcolo pronostici.")
    except Exception as e:
        lines.append(f"Errore: {e}")

    lines.append(f"\n🛒 Tool completo: {GUMROAD_LINK}")
    lines.append("_Gioca responsabilmente._")
    text = "\n".join(lines)

    try:
        cache_file.write_text(text, encoding="utf-8")
    except Exception:
        pass
    return text

def welcome_text() -> str:
    return (
        "👋 *Benvenuto su radiOOracle!*\n\n"
        "📻 La radio AI italiana h24: notizie, musica, pronostici.\n\n"
        "Comandi disponibili:\n"
        "/pronostici — Pronostici di oggi\n"
        "/notizie — Ultime notizie ANSA\n"
        "/radio — Ultimo episodio\n"
        "/status — Stato della radio\n\n"
        f"🛒 Store: {GUMROAD_LINK}\n"
        f"📡 Stream locale: {RADIO_URL}"
    )

def status_text() -> str:
    ep = get_latest_episode()
    ep_info = f"Ultimo episodio: `{ep.name}` ({datetime.fromtimestamp(ep.stat().st_mtime).strftime('%d/%m %H:%M')})" if ep else "Nessun episodio generato."
    oracle_ok = (ORACLE_DIR / "oracle_ultra.py").exists()
    news_cache = (ORACLE_DIR / "variables" / "news_cache.json").exists()
    return (
        f"📡 *Stato radiOOracle* — {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n"
        f"{'✅' if oracle_ok else '❌'} Oracle engine\n"
        f"{'✅' if news_cache else '⏳'} Cache notizie\n"
        f"{'✅' if ep else '⏳'} Episodi radio\n"
        f"{ep_info}"
    )


# ── Bot polling ───────────────────────────────────────────────────────────────

HANDLERS = {
    "/start":      lambda t, c: send_message(t, c, welcome_text()),
    "/pronostici": lambda t, c: send_message(t, c, fetch_pronostici_text()),
    "/notizie":    lambda t, c: send_message(t, c, fetch_news_text()),
    "/status":     lambda t, c: send_message(t, c, status_text()),
}

def handle_radio(token: str, chat_id: str):
    ep = get_latest_episode()
    if ep:
        caption = episode_caption(ep)
        send_audio(token, chat_id, ep, caption)
    else:
        send_message(token, chat_id, "⏳ Nessun episodio disponibile. Generane uno con:\n`python radio_generator.py`")

def run_bot(token: str, chat_id: str):
    set_commands(token)
    print(f"Bot attivo. Polling su Telegram...")
    offset = 0
    while True:
        try:
            updates = get_updates(token, offset)
            for upd in updates:
                offset = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("channel_post", {})
                text = msg.get("text", "").strip().lower()
                sender_chat = str(msg.get("chat", {}).get("id", ""))

                # Rispondi solo a messaggi dal canale/chat configurato
                # oppure a qualsiasi utente se vuoi un bot pubblico
                cmd = text.split("@")[0]  # rimuovi @botname
                if cmd in HANDLERS:
                    print(f"  Comando: {cmd} da {sender_chat}")
                    HANDLERS[cmd](token, sender_chat)
                elif cmd == "/radio":
                    handle_radio(token, sender_chat)
        except KeyboardInterrupt:
            print("\nBot fermato.")
            break
        except Exception as e:
            print(f"  Errore polling: {e}")
        time.sleep(1)


# ── Daemon: watch nuovi episodi ────────────────────────────────────────────────

def run_daemon(token: str, chat_id: str, interval: int = 60):
    """Monitora Podcast_SportsOracle e posta i nuovi episodi automaticamente."""
    posted = set()
    for f in PODCAST_DIR.glob("*.mp3"):
        posted.add(f.name)
    print(f"Daemon attivo — {len(posted)} episodi già noti. Controllo ogni {interval}s.")

    while True:
        try:
            for ep in sorted(PODCAST_DIR.glob("*.mp3"), key=lambda f: f.stat().st_mtime):
                if ep.name not in posted:
                    print(f"  Nuovo episodio: {ep.name}")
                    caption = episode_caption(ep)
                    if send_audio(token, chat_id, ep, caption):
                        posted.add(ep.name)
        except KeyboardInterrupt:
            print("\nDaemon fermato.")
            break
        except Exception as e:
            print(f"  Errore daemon: {e}")
        time.sleep(interval)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="radiOOracle Telegram Bot")
    parser.add_argument("--setup",       action="store_true", help="Configura token e chat_id")
    parser.add_argument("--bot",         action="store_true", help="Avvia polling bot comandi")
    parser.add_argument("--daemon",      action="store_true", help="Monitora episodi e posta automaticamente")
    parser.add_argument("--daily",       action="store_true", help="Invia recap pronostici giornaliero")
    parser.add_argument("--notizie",     action="store_true", help="Invia notizie ora")
    parser.add_argument("--pronostici",  action="store_true", help="Invia pronostici ora")
    parser.add_argument("--radio",       action="store_true", help="Invia ultimo episodio ora")
    parser.add_argument("--interval",    type=int, default=60, help="Secondi tra check daemon (default 60)")
    args = parser.parse_args()

    if args.setup:
        print("=== Setup radiOOracle Telegram Bot ===")
        print("1. Vai su Telegram → @BotFather → /newbot")
        print("2. Segui le istruzioni e copia il TOKEN")
        print("3. Aggiungi il bot al tuo canale come amministratore")
        print("4. Per trovare il CHAT_ID del canale:")
        print("   - Manda un messaggio nel canale")
        print("   - Visita: https://api.telegram.org/bot<TOKEN>/getUpdates")
        print()
        token = input("Incolla il TOKEN del bot: ").strip()
        chat_id = input("Incolla il CHAT_ID del canale (es. -1001234567890): ").strip()
        save_config(token, chat_id)
        # Verifica connessione
        resp = _api(token, "getMe", {})
        if resp.get("ok"):
            bot_name = resp["result"].get("username", "?")
            print(f"✓ Bot connesso: @{bot_name}")
        else:
            print(f"✗ Errore connessione: {resp}")
    else:
        token, chat_id = get_creds()

        if args.bot:
            run_bot(token, chat_id)
        elif args.daemon:
            run_daemon(token, chat_id, args.interval)
        elif args.daily:
            text = fetch_pronostici_text()
            send_message(token, chat_id, text)
            print("Recap giornaliero inviato.")
        elif args.notizie:
            send_message(token, chat_id, fetch_news_text())
            print("Notizie inviate.")
        elif args.pronostici:
            send_message(token, chat_id, fetch_pronostici_text())
            print("Pronostici inviati.")
        elif args.radio:
            handle_radio(token, chat_id)
        else:
            parser.print_help()
