# © 2026 Sabino Gervasio · os.getenv("GMAIL_USER", "your@email.com") · ${GUMROAD_USERNAME}.gumroad.com
# Data: 2026-04-15 | Progetto: radiOOracle / SportsOracle_Ultra
# Tutti i diritti riservati — All rights reserved.
"""
radio_reddit.py — radiOOracle: Sincronizzazione Reddit
Posta la scaletta settimanale, gli ospiti del giorno e i pronostici.
Richiede credenziali Reddit (config JSON o variabili d'ambiente).

Setup one-time:
    1. Vai su https://www.reddit.com/prefs/apps
    2. Crea app "script" — nome: radiOOracle
    3. Copia client_id e client_secret
    4. Salva in: os.getenv("ORACLE_DIR", str(Path.home() / "SportsOracle_Ultra"))/variables/reddit_config.json

Uso:
    python radio_reddit.py --schedule     # posta scaletta settimanale
    python radio_reddit.py --daily        # posta aggiornamento giornaliero
    python radio_reddit.py --guest        # posta scheda ospite di oggi
    python radio_reddit.py --sport        # posta pronostici Sport Oracle
    python radio_reddit.py --test         # mostra anteprima senza postare
"""
import os
import sys, json, re
from pathlib import Path
from datetime import datetime, timedelta

sys.stdout.reconfigure(encoding="utf-8")

CONFIG_FILE = Path("os.getenv("ORACLE_DIR", str(Path.home() / "SportsOracle_Ultra"))/variables/reddit_config.json")
POSTED_FILE = Path("os.getenv("ORACLE_DIR", str(Path.home() / "SportsOracle_Ultra"))/variables/reddit_posted.json")
GUESTS_DIR  = Path("os.getenv("ORACLE_DIR", str(Path.home() / "SportsOracle_Ultra"))/variables/guests")

# ── Configurazione ─────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "client_id":     "TUO_CLIENT_ID",
    "client_secret": "TUO_CLIENT_SECRET",
    "username":      "TUO_USERNAME_REDDIT",
    "password":      "TUA_PASSWORD_REDDIT",
    "user_agent":    "radiOOracle/1.0 by /u/TUO_USERNAME",
    "subreddits": {
        "main":    "italy",
        "music":   "italianmusic",
        "sport":   "seriea",
        "tech":    "italy",
        "culture": "italy",
    },
    "stream_url":  "http://localhost:8765",
    "gumroad_url": "https://${GUMROAD_USERNAME}.gumroad.com",
    "enabled":     False,    # metti True dopo aver inserito le credenziali
}

GIORNI_IT = ["Lunedì", "Martedì", "Mercoledì", "Giovedì",
             "Venerdì", "Sabato", "Domenica"]
GIORNI_EN = ["Monday",  "Tuesday",  "Wednesday", "Thursday",
             "Friday",   "Saturday", "Sunday"]


def load_config() -> dict:
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    # Prima volta: crea il config template
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Config creato: {CONFIG_FILE}")
    print("Inserisci le credenziali Reddit e riavvia.")
    return DEFAULT_CONFIG


def _load_praw(cfg: dict):
    try:
        import praw
    except ImportError:
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "praw", "-q"])
        import praw
    return praw.Reddit(
        client_id     = cfg["client_id"],
        client_secret = cfg["client_secret"],
        username      = cfg["username"],
        password      = cfg["password"],
        user_agent    = cfg["user_agent"],
    )


def _posted_ids() -> dict:
    if POSTED_FILE.exists():
        return json.loads(POSTED_FILE.read_text(encoding="utf-8"))
    return {}


def _save_posted(data: dict):
    POSTED_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _already_posted(key: str) -> bool:
    return key in _posted_ids()


def _mark_posted(key: str, post_id: str):
    data = _posted_ids()
    data[key] = {"post_id": post_id, "ts": datetime.now().isoformat()}
    _save_posted(data)


# ── Post builders ──────────────────────────────────────────────────────────────

def build_weekly_schedule_post(cfg: dict) -> tuple[str, str]:
    """Costruisce titolo e testo del post scaletta settimanale."""
    try:
        from radio_guests import GUESTS, GIORNI, get_week_schedule, _daypart
        schedule = get_week_schedule()
    except ImportError:
        return "", ""

    today = datetime.now()
    week_start = today - timedelta(days=today.weekday())
    week_label = week_start.strftime("%-d %B")

    title = f"[radiOOracle] Scaletta Ospiti — Settimana del {week_label}"

    body_lines = [
        "# 📻 radiOOracle — Palinsesto Ospiti della Settimana",
        "",
        f"**Settimana del {week_label}** — La radio AI di Sabino Gervasio",
        "",
        f"Stream: {cfg['stream_url']} | Catalogo: {cfg['gumroad_url']}",
        "",
        "---",
        "",
        "## Ospiti in scaletta",
        "",
    ]

    for wd in range(7):
        day_g = schedule.get(str(wd), schedule.get(wd, []))
        marker = " ← **OGGI**" if wd == today.weekday() else ""
        body_lines.append(f"### {GIORNI[wd]}{marker}")
        if not day_g:
            body_lines.append("*(nessun ospite)*")
        for entry in day_g:
            body_lines.append(
                f"- **{entry['hour']:02d}:00** — "
                f"{entry['avatar']} **{entry['label']}** "
                f"| {entry['specialty'][:50]}"
            )
        body_lines.append("")

    body_lines += [
        "---",
        "",
        "## I nostri DJ",
        "",
        "| DJ | Fascia | Stile |",
        "|---|---|---|",
        "| 🎙️ dj Sab76 | Pranzo 12-14 · Sera 20-23 | Caldo, narrativo |",
        "| ⚡ Level99 | Mattina 6-10 · Pomeriggio 14-18 | Energico, urban |",
        "| 💃 DJ_ANT | Meta-mattina 10-13 · Aperitivo 18-20 | Smooth, elegante |",
        "| 🌙 DJ TROPHIC | Notte 0-6 · Tarda sera 23-24 | Deep, notturno |",
        "",
        "---",
        "",
        "**radiOOracle** — Notizie ANSA · Musica Murolo Legacy · Sport Oracle",
        "",
        f"Poesie: Sergio Múrolo (1902–1983) · Musica: Sabino Gervasio",
        f"Catalogo completo: {cfg['gumroad_url']}",
        "",
        "*Generato con Claude AI · Radio engine: edge-tts + ffmpeg*",
    ]

    return title, "\n".join(body_lines)


def build_daily_post(cfg: dict) -> tuple[str, str]:
    """Post giornaliero: ospite del giorno + DJ di turno + link stream."""
    try:
        from radio_guests import get_today_guests, get_next_guest, GUESTS
        today_g = get_today_guests()
    except ImportError:
        today_g = []

    now = datetime.now()
    day_name = GIORNI_IT[now.weekday()]

    if today_g:
        main_guest = today_g[0]["guest"]
        guest_line = (f"{main_guest['avatar']} **{main_guest['label']}** alle "
                      f"{today_g[0]['hour']:02d}:00 — {main_guest['specialty'][:60]}")
    else:
        guest_line = "*(giornata senza ospiti fissi — solo musica e notizie)*"

    # DJ di turno ora
    try:
        from radio_tts_processor import get_dj_for_hour, DJ_PERSONAS
        dj = DJ_PERSONAS[get_dj_for_hour(now.hour)]
        dj_line = f"{dj['label']} — {dj.get('tagline','')}"
    except Exception:
        dj_line = "dj Sab76"

    title = f"[radiOOracle] {day_name} {now.strftime('%d/%m')} — In onda adesso"

    body = f"""# 📻 radiOOracle — {day_name} {now.strftime('%d %B %Y')}

**In onda adesso:** {dj_line}

## 🎤 Ospite di oggi
{guest_line}

## 📡 Ascolta
- Stream diretto: {cfg['stream_url']}
- Playlist M3U: {cfg['stream_url']}/playlist.m3u
- Catalogo brani: {cfg['stream_url']}/tracks

## 🗞️ Notizie & Sport Oracle
Aggiornamento ogni ora con notizie ANSA + pronostici calcio.

---

**radiOOracle** — La radio AI 24/7 di Sabino Gervasio
Musica Murolo Legacy · Poesie di Sergio Múrolo (1902–1983)
{cfg['gumroad_url']}

*Questo post è generato automaticamente dal palinsesto radiOOracle*
"""
    return title, body


def build_guest_post(cfg: dict, guest_id: str = None) -> tuple[str, str]:
    """Post dedicato a un ospite specifico."""
    try:
        from radio_guests import GUESTS, get_today_guests
        if not guest_id:
            today_g = get_today_guests()
            if not today_g:
                return "", ""
            guest_id = today_g[0]["id"]
        g = GUESTS.get(guest_id)
        if not g:
            return "", ""
    except ImportError:
        return "", ""

    now   = datetime.now()
    title = f"[radiOOracle] Ospite: {g['label']} {g['avatar']} — {now.strftime('%d/%m')}"

    # Calcola prossima apparizione
    try:
        from radio_guests import get_week_schedule, GIORNI
        schedule = get_week_schedule()
        prossima = []
        for wd in range(7):
            for entry in schedule.get(str(wd), []):
                if entry["id"] == guest_id:
                    prossima.append(f"{GIORNI[wd]} {entry['hour']:02d}:00")
        prossima_str = " · ".join(prossima[:4]) if prossima else "TBD"
    except Exception:
        prossima_str = "vedi scaletta settimanale"

    body = f"""# {g['avatar']} {g['label']} è in studio su radiOOracle

## Chi è {g['label']}
{g['bio']}

**Specialty:** {g['specialty']}

> *"{g['catchphrase']}"*

## Prossime apparizioni
{prossima_str}

## Ascolta
Stream: {cfg['stream_url']}
Playlist: {cfg['stream_url']}/playlist.m3u

---

**radiOOracle** — La radio AI di Sabino Gervasio
{cfg['gumroad_url']}
"""
    return title, body


def build_sport_post(cfg: dict) -> tuple[str, str]:
    """Post pronostici Sport Oracle per il weekend."""
    try:
        from radio_news import fetch_news
        news = fetch_news(target=22, cache_minutes=60)
        sport_news = [n for n in news if n.get("category") == "sport"][:5]
    except Exception:
        sport_news = []

    now   = datetime.now()
    title = f"[Sport Oracle] Pronostici {now.strftime('%d/%m/%Y')} — radiOOracle"

    news_lines = []
    for n in sport_news:
        news_lines.append(f"- {n.get('text','')[:120]}")

    body = f"""# ⚽ Sport Oracle — Pronostici {now.strftime('%d %B %Y')}

## Notizie Sport di oggi
{"".join(news_lines) or '*(nessuna notizia disponibile)*'}

## Metodologia
Sport Oracle usa statistiche Poisson per il calcolo delle probabilità.
I pronostici sono informativi — non costituiscono consiglio di gioco.

## Generati da
📻 **radiOOracle** — radio AI 24/7
Stream: {cfg['stream_url']}
Sport Oracle Ultra: {cfg['gumroad_url']}

---
*Poesie: Sergio Múrolo (1902–1983) · Musica: Sabino Gervasio*
"""
    return title, body


# ── Poster ────────────────────────────────────────────────────────────────────

def post_to_reddit(cfg: dict, subreddit: str, title: str, body: str,
                   key: str, dry_run: bool = False) -> str | None:
    """Posta su Reddit. dry_run=True mostra anteprima senza postare."""
    if not title or not body:
        print("  Post vuoto — skip.")
        return None

    if _already_posted(key):
        print(f"  Gia' postato: {key}")
        return None

    print(f"\n{'[DRY RUN] ' if dry_run else ''}Post su r/{subreddit}")
    print(f"  Title: {title}")
    print(f"  Body:  {body[:200]}...")

    if dry_run:
        return "DRY_RUN_ID"

    if not cfg.get("enabled", False):
        print("  Reddit disabilitato. Inserisci le credenziali in reddit_config.json")
        return None

    try:
        reddit = _load_praw(cfg)
        sub    = reddit.subreddit(subreddit)
        post   = sub.submit(title, selftext=body)
        print(f"  Postato: https://reddit.com{post.permalink}")
        _mark_posted(key, post.id)
        return post.id
    except Exception as e:
        print(f"  ERRORE post: {e}")
        return None


def sync_all(dry_run: bool = False):
    """Sincronizza tutti i tipi di post Reddit."""
    cfg   = load_config()
    now   = datetime.now()
    subs  = cfg.get("subreddits", DEFAULT_CONFIG["subreddits"])

    # 1. Scaletta settimanale — ogni lunedì
    if now.weekday() == 0:
        key = f"schedule_{now.strftime('%Y-W%W')}"
        title, body = build_weekly_schedule_post(cfg)
        post_to_reddit(cfg, subs["main"], title, body, key, dry_run)

    # 2. Post giornaliero
    key = f"daily_{now.strftime('%Y%m%d')}"
    title, body = build_daily_post(cfg)
    post_to_reddit(cfg, subs["main"], title, body, key, dry_run)

    # 3. Ospite del giorno
    try:
        from radio_guests import get_today_guests
        today_g = get_today_guests()
        if today_g:
            gid = today_g[0]["id"]
            key = f"guest_{gid}_{now.strftime('%Y%m%d')}"
            title, body = build_guest_post(cfg, gid)
            post_to_reddit(cfg, subs["culture"], title, body, key, dry_run)
    except ImportError:
        pass

    # 4. Sport (venerdì + sabato)
    if now.weekday() in (4, 5):
        key = f"sport_{now.strftime('%Y%m%d')}"
        title, body = build_sport_post(cfg)
        post_to_reddit(cfg, subs["sport"], title, body, key, dry_run)


# ── Setup wizard ─────────────────────────────────────────────────────────────

def setup_wizard():
    print("\n" + "=" * 60)
    print("  radiOOracle — Setup Reddit")
    print("=" * 60)
    print()
    print("Per postare su Reddit hai bisogno di:")
    print("  1. Un account Reddit")
    print("  2. Una Reddit App (script type)")
    print()
    print("Passaggi:")
    print("  1. Vai su: https://www.reddit.com/prefs/apps")
    print("  2. Clicca 'create another app...'")
    print("  3. Nome: radiOOracle")
    print("  4. Tipo: script")
    print("  5. redirect uri: http://localhost:8080")
    print("  6. Copia client_id (sotto il nome app) e client_secret")
    print()
    print(f"  7. Modifica: {CONFIG_FILE}")
    print("     Inserisci client_id, client_secret, username, password")
    print("     Cambia enabled: true")
    print()
    print("Subreddits target:")
    print("  r/italy         — post principale cultura/radio")
    print("  r/italianmusic  — musica Murolo Legacy")
    print("  r/seriea        — pronostici sport")
    print()
    print("=" * 60)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--setup",    action="store_true", help="Mostra istruzioni setup")
    parser.add_argument("--schedule", action="store_true", help="Posta scaletta settimanale")
    parser.add_argument("--daily",    action="store_true", help="Posta aggiornamento giornaliero")
    parser.add_argument("--guest",    action="store_true", help="Posta scheda ospite di oggi")
    parser.add_argument("--sport",    action="store_true", help="Posta pronostici Sport Oracle")
    parser.add_argument("--sync",     action="store_true", help="Sync automatico completo")
    parser.add_argument("--test",     action="store_true", help="Anteprima senza postare")
    args = parser.parse_args()

    dry = args.test
    cfg = load_config()

    if args.setup:
        setup_wizard()
    elif args.sync:
        sync_all(dry_run=dry)
    elif args.schedule:
        title, body = build_weekly_schedule_post(cfg)
        key = f"schedule_{datetime.now().strftime('%Y-W%W')}"
        post_to_reddit(cfg, cfg["subreddits"]["main"], title, body, key, dry)
        if dry:
            print("\n--- PREVIEW ---")
            print(f"TITLE: {title}\n\n{body}")
    elif args.daily:
        title, body = build_daily_post(cfg)
        key = f"daily_{datetime.now().strftime('%Y%m%d')}"
        post_to_reddit(cfg, cfg["subreddits"]["main"], title, body, key, dry)
        if dry:
            print(f"\nTITLE: {title}\n\n{body}")
    elif args.guest:
        title, body = build_guest_post(cfg)
        key = f"guest_today_{datetime.now().strftime('%Y%m%d')}"
        post_to_reddit(cfg, cfg["subreddits"]["culture"], title, body, key, dry)
        if dry:
            print(f"\nTITLE: {title}\n\n{body}")
    elif args.sport:
        title, body = build_sport_post(cfg)
        key = f"sport_{datetime.now().strftime('%Y%m%d')}"
        post_to_reddit(cfg, cfg["subreddits"]["sport"], title, body, key, dry)
        if dry:
            print(f"\nTITLE: {title}\n\n{body}")
    else:
        print("radiOOracle Reddit Sync")
        print("Usa --setup per le istruzioni iniziali")
        print("Usa --test per anteprima senza postare")
        print("Usa --sync per sincronizzazione automatica")
        setup_wizard()
