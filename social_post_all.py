# © 2026 Sabino Gervasio · os.getenv("GMAIL_USER", "your@email.com") · ${GUMROAD_USERNAME}.gumroad.com
# Data: 2026-04-26 | Progetto: radiOOracle / SportsOracle_Ultra
# Tutti i diritti riservati — All rights reserved.
"""
social_post_all.py — Post automatici su Reddit, X e Discord
============================================================
Usa cookies salvati da social_login_capture.py.
Discord usa webhook (configura DISCORD_WEBHOOK sotto).

Autore: Dott. Gervasio Sabino
"""
import os
import sys, asyncio, json, urllib.request, urllib.parse
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

VARS           = Path("os.getenv("ORACLE_DIR", str(Path.home() / "SportsOracle_Ultra"))/variables")
REDDIT_COOKIES = VARS / "reddit_cookies.json"
X_COOKIES      = VARS / "x_cookies.json"
SS_DIR         = Path("os.getenv("ORACLE_DIR", str(Path.home() / "SportsOracle_Ultra"))/variables/screenshots")
SS_DIR.mkdir(parents=True, exist_ok=True)

# Discord webhook caricato da config file (evita hardcoding)
_SOCIAL_CFG = VARS / "social_config.json"
if _SOCIAL_CFG.exists():
    _scfg = json.loads(_SOCIAL_CFG.read_text(encoding="utf-8"))
    DISCORD_WEBHOOK = _scfg.get("discord_webhook", "")
else:
    DISCORD_WEBHOOK = ""  # inserisci in variables/social_config.json -> discord_webhook

# ── CONTENUTI POST ────────────────────────────────────────────────────────────

REDDIT_POSTS = [
    {
        "subreddit": "italy",
        "title": "Ho pubblicato 9 prodotti digitali su Gumroad — dal sistema AI per pronostici alla musica generativa",
        "text": (
            "Ciao r/italy!\n\n"
            "Dopo mesi di sviluppo ho finalmente pubblicato i miei prodotti digitali:\n\n"
            "**Sports Oracle** — sistema AI per pronostici calcistici (FREE tier disponibile):\n"
            "https://${GUMROAD_USERNAME}.gumroad.com/l/qrrfih\n\n"
            "**Musica Suno AI** — oltre 500 tracce Italian Pop royalty-free:\n"
            "https://${GUMROAD_USERNAME}.gumroad.com/l/bpglo\n\n"
            "**Raccolta XXVIII** — 5 composizioni originali ispirate alle poesie di mio nonno "
            "Sergio Múrolo (1902–1983), poeta di Molfetta:\n"
            "https://${GUMROAD_USERNAME}.gumroad.com/l/muxact\n\n"
            "Store completo: https://${GUMROAD_USERNAME}.gumroad.com\n\n"
            "Feedback benvenuto!"
        ),
    },
    {
        "subreddit": "seriea",
        "title": "Sistema AI per pronostici Serie A — FREE tier disponibile",
        "text": (
            "Ho sviluppato Sports Oracle: un algoritmo che analizza 47+ variabili "
            "per ogni partita (forma, H2H, infortuni, fatigue, meteo, motivazione).\n\n"
            "Accuratezza media 68% su over/under nelle ultime stagioni.\n\n"
            "Tier gratuito con 3 pronostici campione:\n"
            "https://${GUMROAD_USERNAME}.gumroad.com/l/qrrfih\n\n"
            "Starter (€29) e Full (€99) per accesso completo:\n"
            "https://${GUMROAD_USERNAME}.gumroad.com"
        ),
    },
]

X_POSTS = [
    (
        "Ho appena pubblicato Sports Oracle su Gumroad — sistema AI per pronostici calcistici.\n\n"
        "47+ variabili per partita. Tier FREE disponibile.\n\n"
        "FREE: ${GUMROAD_USERNAME}.gumroad.com/l/qrrfih\n"
        "Starter €29: ${GUMROAD_USERNAME}.gumroad.com/l/zgadva\n"
        "Full €99: ${GUMROAD_USERNAME}.gumroad.com/l/gcvis\n\n"
        "#AI #SerieA #Pronostici #FootballPredictions"
    ),
    (
        "Mio nonno Sergio Múrolo (1902–1983) scriveva poesie a Molfetta.\n"
        "Io le ho trasformate in musica.\n\n"
        "RACCOLTA XXVIII — 5 composizioni originali\n"
        "${GUMROAD_USERNAME}.gumroad.com/l/muxact | €8.99\n\n"
        "#Puglia #Molfetta #MuroloLegacy #MusicaItaliana"
    ),
    (
        "506 tracce AI royalty-free in 3 volumi su Gumroad.\n\n"
        "MusicaSUNO Vol.1 (193 brani): ${GUMROAD_USERNAME}.gumroad.com/l/qyrmdp €9\n"
        "MusicaSUNO Vol.2 (166 brani): ${GUMROAD_USERNAME}.gumroad.com/l/zurmal €9\n"
        "MusicaSUNO Vol.3 (147 brani): ${GUMROAD_USERNAME}.gumroad.com/l/ceidj €7\n\n"
        "Store: ${GUMROAD_USERNAME}.gumroad.com\n\n"
        "#SunoAI #AIMusic #RoyaltyFree #ItalianPop"
    ),
    (
        "Suno Italian Pop Vol.1 (186 tracce): ${GUMROAD_USERNAME}.gumroad.com/l/bpglo €11.99\n"
        "Suno Italian Pop Vol.2 (187 tracce): ${GUMROAD_USERNAME}.gumroad.com/l/qbxfg €8.99\n"
        "Instrumental Beats (119 tracce): ${GUMROAD_USERNAME}.gumroad.com/l/ryxbra €7.99\n\n"
        "#SunoAI #AIMusic #RoyaltyFree #ItalianPop"
    ),
]

DISCORD_MESSAGE = {
    "username": "Sabino Gervasio",
    "content": (
        "**Nuovi prodotti live su Gumroad!**\n\n"
        "**Sports Oracle** (pronostici AI calcio)\n"
        "FREE: <https://${GUMROAD_USERNAME}.gumroad.com/l/qrrfih>\n"
        "Starter €29: <https://${GUMROAD_USERNAME}.gumroad.com/l/zgadva>\n"
        "Full €99: <https://${GUMROAD_USERNAME}.gumroad.com/l/gcvis>\n\n"
        "**Musica Suno AI** (500+ tracce royalty-free)\n"
        "<https://${GUMROAD_USERNAME}.gumroad.com/l/bpglo> | <https://${GUMROAD_USERNAME}.gumroad.com/l/qbxfg> | <https://${GUMROAD_USERNAME}.gumroad.com/l/ryxbra>\n\n"
        "**RACCOLTA XXVIII** — poesie di Sergio Múrolo in musica (€8.99)\n"
        "<https://${GUMROAD_USERNAME}.gumroad.com/l/muxact>\n\n"
        "Store completo: <https://${GUMROAD_USERNAME}.gumroad.com>"
    ),
}

# ─────────────────────────────────────────────────────────────────────────────


def post_discord() -> bool:
    if not DISCORD_WEBHOOK:
        print("  Discord: webhook non configurato — aggiungi DISCORD_WEBHOOK nel file")
        return False
    try:
        data = json.dumps(DISCORD_MESSAGE).encode("utf-8")
        req = urllib.request.Request(
            DISCORD_WEBHOOK,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        resp = urllib.request.urlopen(req, timeout=15)
        ok = resp.status in (200, 204)
        print(f"  Discord: {'OK' if ok else 'FAIL'} (status {resp.status})")
        return ok
    except Exception as e:
        print(f"  Discord ERR: {e}")
        return False


async def post_reddit(page, post: dict) -> bool:
    sub   = post["subreddit"]
    title = post["title"]
    text  = post["text"]
    url   = f"https://www.reddit.com/r/{sub}/submit?type=self"
    print(f"  Reddit r/{sub}: '{title[:50]}...'")

    try:
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)
    except Exception as e:
        print(f"  ERR nav: {e}")
        return False

    # Compila titolo
    for sel in ["[placeholder*='Title']", "textarea[name='title']", "#title-textarea"]:
        try:
            el = page.locator(sel).first
            if await el.count() > 0:
                await el.fill(title)
                break
        except Exception:
            pass

    await page.wait_for_timeout(500)

    # Compila body
    for sel in ["[data-click-id='body'] div[contenteditable]",
                ".public-DraftEditor-content", "textarea[name='text']"]:
        try:
            el = page.locator(sel).first
            if await el.count() > 0:
                await el.click()
                await el.fill(text)
                break
        except Exception:
            pass

    await page.wait_for_timeout(1000)

    # Premi Submit
    for sel in ["button:has-text('Post')", "button[type='submit']",
                "button:has-text('Submit')"]:
        try:
            btn = page.locator(sel).first
            if await btn.count() > 0:
                await btn.click(timeout=5000)
                await page.wait_for_timeout(4000)
                print(f"  Reddit OK — {page.url[:70]}")
                await page.screenshot(path=str(SS_DIR / f"reddit_{sub}.png"))
                return True
        except Exception:
            pass

    await page.screenshot(path=str(SS_DIR / f"reddit_{sub}_fail.png"))
    print(f"  Reddit WARN: submit non trovato")
    return False


async def post_x(page, text: str, idx: int) -> bool:
    print(f"  X post {idx+1}: '{text[:50]}...'")

    try:
        await page.goto("https://x.com/compose/tweet",
                        timeout=20000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
    except Exception:
        await page.goto("https://x.com/home", timeout=20000)
        await page.wait_for_timeout(3000)
        for sel in ["[data-testid='SideNav_NewTweet_Button']",
                    "a[href='/compose/tweet']"]:
            try:
                btn = page.locator(sel).first
                if await btn.count() > 0:
                    await btn.click()
                    await page.wait_for_timeout(2000)
                    break
            except Exception:
                pass

    # Scrivi testo
    for sel in ["[data-testid='tweetTextarea_0']",
                "[contenteditable='true']",
                ".public-DraftEditor-content"]:
        try:
            el = page.locator(sel).first
            if await el.count() > 0:
                await el.click()
                await el.type(text, delay=20)
                break
        except Exception:
            pass

    await page.wait_for_timeout(1000)

    # Invia
    for sel in ["[data-testid='tweetButton']", "button:has-text('Post')",
                "button:has-text('Tweet')"]:
        try:
            btn = page.locator(sel).first
            if await btn.count() > 0:
                await btn.click(timeout=5000)
                await page.wait_for_timeout(3000)
                await page.screenshot(path=str(SS_DIR / f"x_post_{idx}.png"))
                print(f"  X OK")
                return True
        except Exception:
            pass

    await page.screenshot(path=str(SS_DIR / f"x_post_{idx}_fail.png"))
    print(f"  X WARN: post button non trovato")
    return False


async def main():
    from playwright.async_api import async_playwright

    print("=" * 60)
    print("  SOCIAL POST — Reddit + X + Discord")
    print("=" * 60)

    results = {}

    # ── Discord (nessun browser) ──────────────────────────────────
    print("\n[1] Discord")
    results["Discord"] = post_discord()

    async with async_playwright() as p:
        # ── Reddit ────────────────────────────────────────────────
        print("\n[2] Reddit")
        if not REDDIT_COOKIES.exists():
            print("  SKIP: esegui prima social_login_capture.py")
            results["Reddit"] = False
        else:
            cookies = json.loads(REDDIT_COOKIES.read_text(encoding="utf-8"))
            browser = await p.chromium.launch(headless=False, args=["--start-maximized"])
            ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
            await ctx.add_cookies(cookies)
            page = await ctx.new_page()

            reddit_ok = []
            for post in REDDIT_POSTS:
                try:
                    ok = await post_reddit(page, post)
                    reddit_ok.append(ok)
                    await page.wait_for_timeout(5000)  # pausa anti-spam
                except Exception as e:
                    print(f"  ERR: {e}")
                    reddit_ok.append(False)

            await browser.close()
            results["Reddit"] = all(reddit_ok)

        # ── X (Twitter) ───────────────────────────────────────────
        print("\n[3] X (Twitter)")
        if not X_COOKIES.exists():
            print("  SKIP: esegui prima social_login_capture.py")
            results["X"] = False
        else:
            cookies = json.loads(X_COOKIES.read_text(encoding="utf-8"))
            browser = await p.chromium.launch(headless=False, args=["--start-maximized"])
            ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
            await ctx.add_cookies(cookies)
            page = await ctx.new_page()

            x_ok = []
            for i, text in enumerate(X_POSTS):
                try:
                    ok = await post_x(page, text, i)
                    x_ok.append(ok)
                    await page.wait_for_timeout(8000)  # pausa tra tweet
                except Exception as e:
                    print(f"  ERR: {e}")
                    x_ok.append(False)

            await browser.close()
            results["X"] = all(x_ok)

    print("\n" + "=" * 60)
    print("  RIEPILOGO SOCIAL")
    print("=" * 60)
    for platform, ok in results.items():
        print(f"  {'OK' if ok else 'SKIP/FAIL'}  {platform}")


if __name__ == "__main__":
    asyncio.run(main())
