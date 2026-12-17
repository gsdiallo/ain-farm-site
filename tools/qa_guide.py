"""Contrôle visuel et fonctionnel du guide Awaïdi dans un vrai navigateur."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "media" / "qa" / "guide"
OUT.mkdir(parents=True, exist_ok=True)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8001").rstrip("/")


def exercise(page, label, viewport):
    errors = []
    page.on("console", lambda msg: errors.append(f"console {msg.type}: {msg.text}") if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(500)
    page.locator(".guide-intro").scroll_into_view_if_needed()
    page.wait_for_timeout(800)
    page.screenshot(path=str(OUT / f"guide-section-{label}.png"))
    print(f"{label}: section visible, overflow={page.evaluate('document.documentElement.scrollWidth - window.innerWidth')}")

    page.locator(".guide-intro__actions [data-guide-open]").click()
    page.locator(".guide-panel:not([hidden])").wait_for(state="visible")
    page.locator(".guide-answer").first.wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(500)
    first_text = page.locator(".guide-answer").first.inner_text()
    assert "saison" in first_text.lower(), first_text
    assert page.locator(".guide-feedback").count() == 1
    page.screenshot(path=str(OUT / f"guide-open-{label}.png"))

    page.locator('[data-guide-vote="helpful"]').click()
    page.locator(".guide-feedback__thanks").wait_for(state="visible")
    assert "Merci pour votre retour" in page.locator(".guide-feedback__thanks").inner_text()

    input_ = page.locator("[data-guide-input]")
    input_.fill("Vos produits sont-ils bio ?")
    input_.press("Enter")
    page.locator(".guide-answer").nth(1).wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(500)
    bio_text = page.locator(".guide-answer").nth(1).inner_text()
    assert "certification biologique" in bio_text
    page.screenshot(path=str(OUT / f"guide-bio-{label}.png"))
    pose_after_bio = page.locator("[data-guide-pose]").get_attribute("src")
    assert "guide-thinking.webp" in pose_after_bio, pose_after_bio

    # Échap referme le panneau et le lanceur le rouvre sans perdre la conversation.
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    assert page.locator(".guide-panel").get_attribute("hidden") is not None
    page.locator("[data-guide-launcher]").click()
    page.locator(".guide-panel:not([hidden])").wait_for(state="visible")
    assert page.locator(".guide-answer").count() == 2

    box = page.locator(".guide-panel").bounding_box()
    vp = page.viewport_size
    assert box and box["x"] >= -1 and box["x"] + box["width"] <= vp["width"] + 1, box
    assert box["y"] >= -1 and box["y"] + box["height"] <= vp["height"] + 1, box
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert overflow <= 0, f"{label}: débordement horizontal du guide ({overflow}px)"
    assert not errors, errors
    print(f"{label}: OK — 2 réponses, vote, Échap/réouverture, cadre dans l’écran, aucune erreur console")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
    desktop = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="fr-FR")
    exercise(desktop.new_page(), "desktop", desktop)
    desktop.close()

    mobile = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=1,
        is_mobile=True,
        has_touch=True,
        locale="fr-FR",
    )
    exercise(mobile.new_page(), "mobile", mobile)
    mobile.close()
    browser.close()

print("QA guide OK — captures dans", OUT)
