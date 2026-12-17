"""Contrôle visuel et technique automatisé du prototype AIN Farm.

Usage: python tools/qa_screenshots.py [http://127.0.0.1:8000]
Prérequis : serveur de développement lancé, seed_demo + setup_demo exécutés, Chrome installé.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "media" / "qa" / "final"
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.getenv("CHROME_PATH", r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def smooth_scroll(page):
    """Déclenche IntersectionObserver, les images lazy et les animations avant capture."""
    height = page.evaluate("document.documentElement.scrollHeight")
    step = 700
    y = 0
    while y < height:
        page.evaluate("(y) => window.scrollTo({top: y, behavior: 'instant'})", y)
        page.wait_for_timeout(110)
        y += step
        height = page.evaluate("document.documentElement.scrollHeight")
    page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
    page.wait_for_timeout(250)
    # Pour la capture pleine page, on fige l'état final des animations déjà
    # déclenchées par le défilement (certains navigateurs headless ne peignent
    # pas les observateurs situés hors viewport dans une capture full_page).
    page.evaluate("document.querySelectorAll('[data-reveal]').forEach(el => el.classList.add('is-visible'))")
    page.wait_for_timeout(150)


PUBLIC = [
    ("home", "/"),
    ("la-ferme", "/la-ferme/"),
    ("qualite", "/qualite-traceabilite/"),
    ("produits", "/produits/"),
    ("produit-tomate", "/produits/tomate-fraiche/"),
    ("professionnels", "/professionnels/"),
    ("devis", "/demande-de-devis/"),
    ("tracabilite", "/tracabilite/"),
    ("lot", "/tracabilite/AF-DEMO-TOM-01/"),
    ("recoltes", "/calendrier-des-recoltes/"),
    ("contact", "/contact/"),
    ("journal", "/actualites/"),
    ("article", "/actualites/un-lot-une-histoire/"),
    ("mentions-legales", "/mentions-legales/"),
    ("cgv", "/conditions-generales-de-vente/"),
    ("confidentialite", "/politique-de-confidentialite/"),
    ("plan-du-site", "/plan-du-site/"),
    ("connexion", "/compte/connexion/"),
    ("inscription", "/compte/inscription/"),
]


def audit_page(page, name, errors):
    smooth_scroll(page)
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    broken = page.evaluate(
        "Array.from(document.images).filter(i => i.complete && i.naturalWidth === 0).map(i => i.currentSrc || i.src)"
    )
    if overflow > 1:
        errors.append(f"{name}: débordement horizontal de {overflow}px")
    if broken:
        errors.append(f"{name}: images cassées: {broken}")
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)


def main():
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        for label, viewport in [("desktop", {"width": 1440, "height": 1000}), ("mobile", {"width": 390, "height": 844})]:
            ctx = browser.new_context(viewport=viewport, locale="fr-FR")
            page = ctx.new_page()
            console_errors: list[str] = []
            page.on("pageerror", lambda exc: console_errors.append(f"pageerror: {exc}"))
            page.on(
                "response",
                lambda r: console_errors.append(f"HTTP {r.status}: {r.url}")
                if r.status >= 400 and "favicon.ico" not in r.url
                else None,
            )
            for name, path in PUBLIC:
                response = page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                if response is None or response.status != 200:
                    errors.append(f"{label}/{name}: HTTP {response.status if response else 'aucune réponse'}")
                    continue
                if label == "desktop" or name in {"home", "produits", "produit-tomate", "contact", "recoltes"}:
                    audit_page(page, f"{label}-{name}", errors)
            if console_errors:
                errors.extend(f"{label}: {e}" for e in console_errors[-20:])
            ctx.close()

        # Espace client et espace de gestion (authentification de démonstration).
        ctx = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="fr-FR")
        page = ctx.new_page()
        page.goto(BASE + "/compte/connexion/", wait_until="networkidle")
        page.fill("[name=username]", "awa.client@ainfarm.demo")
        page.fill("[name=password]", "AinFarm!2026")
        page.click("button[type=submit]")
        page.wait_for_url("**/compte/", timeout=15000)
        for name, path in [("compte", "/compte/"), ("profil", "/compte/profil/"), ("compte-pro", "/compte/pro/")]:
            page.goto(BASE + path, wait_until="networkidle")
            audit_page(page, f"desktop-{name}", errors)
        ctx.close()

        ctx = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="fr-FR")
        page = ctx.new_page()
        page.goto(BASE + "/compte/connexion/", wait_until="networkidle")
        page.fill("[name=username]", "admin@ainfarm.demo")
        page.fill("[name=password]", "AinFarm!2026")
        page.click("button[type=submit]")
        page.wait_for_load_state("networkidle")
        # Le TOTP est demandé à la première visite de /gestion/ ; on génère le code courant.
        page.goto(BASE + "/gestion/", wait_until="networkidle")
        print("Après connexion admin :", page.url)
        if "/verification-admin/" in page.url:
            # Secret hexadécimal affiché par setup_demo (jamais stocké dans le dépôt).
            # On calcule le code avec la bibliothèque standard pour ne pas ouvrir
            # de connexion Django synchrone dans le contexte asynchrone de Playwright.
            import hashlib
            import hmac
            import struct
            import time

            secret_hex = os.getenv("DEMO_TOTP_HEX", "").strip()
            if not secret_hex:
                raise SystemExit(
                    "DEMO_TOTP_HEX manquant : renseignez le secret TOTP hexadécimal affiché par "
                    "« python manage.py setup_demo » pour tester l’espace de gestion."
                )
            key = bytes.fromhex(secret_hex)
            counter = int(time.time()) // 30
            digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
            offset = digest[-1] & 0x0F
            code = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
            page.fill("[name=code]", f"{code:06d}")
            page.click("button[type=submit]")
            page.wait_for_load_state("networkidle")
        print("Tableau de bord gestion :", page.url)
        if "/gestion/" in page.url:
            audit_page(page, "desktop-gestion", errors)
        else:
            errors.append(f"admin/gestion: accès non abouti ({page.url})")
        ctx.close()
        browser.close()

    if errors:
        print(f"{len(errors)} problème(s) détecté(s) :")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print(f"QA OK — {len(PUBLIC)} pages publiques × 2 formats + espace client + gestion. Captures dans {OUT}")


if __name__ == "__main__":
    main()
