"""Prépare les visuels du site : emblème, favicon, photos des Niayes optimisées."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "media" / "research"
OUT = ROOT / "static" / "img"
OUT.mkdir(parents=True, exist_ok=True)


def save_jpg(im, name, quality=84):
    im = ImageOps.exif_transpose(im).convert("RGB")
    target = OUT / name
    im.save(target, "JPEG", quality=quality, optimize=True, progressive=True)
    print(name, im.size, target.stat().st_size // 1024, "Ko")


def save_png(im, name):
    target = OUT / name
    im.save(target, "PNG", optimize=True)
    print(name, im.size, target.stat().st_size // 1024, "Ko")


def grade(im, contrast=1.05, color=1.04, brightness=1.01):
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = ImageEnhance.Color(im).enhance(color)
    return ImageEnhance.Brightness(im).enhance(brightness)


def emblem():
    src = Image.open(ROOT / "LOGO" / "logo-AIN-2D.jpeg").convert("RGB")
    # Recadrage entièrement situé dans l'image source (pas de bord noir ajouté),
    # puis marges ivoire pour obtenir un médaillon carré propre.
    crop = src.crop((150, 25, 800, 635)).resize((650, 610), Image.Resampling.LANCZOS)
    tile = Image.new("RGB", (720, 720), (242, 231, 208))
    tile.paste(crop, (35, 55))
    mask = Image.new("L", (720, 720), 0)
    ImageDraw.Draw(mask).ellipse((18, 18, 702, 702), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.7))
    icon = Image.new("RGBA", (720, 720), (0, 0, 0, 0))
    icon.paste(tile, (0, 0), mask)
    icon = icon.resize((520, 520), Image.Resampling.LANCZOS)
    icon.save(OUT / "logo-ain-round.png", optimize=True)
    for s in (64, 180, 256):
        icon.resize((s, s), Image.Resampling.LANCZOS).save(OUT / f"{'favicon' if s == 64 else 'apple-touch-icon' if s == 180 else 'icon-256'}.png", optimize=True)
    print("logo-ain-round.png", icon.size)


def photos():
    hero = grade(Image.open(SRC / "niayes_3.jpg"), 1.08, 1.07, 1.02)
    # Format 4:5 pour la grande arche du hero.
    hero_portrait = ImageOps.fit(hero, (1080, 1350), Image.Resampling.LANCZOS, centering=(0.55, 0.56))
    save_jpg(hero_portrait, "hero-niayes.jpg", 86)
    save_jpg(ImageOps.fit(hero, (1200, 800), Image.Resampling.LANCZOS, centering=(0.5, 0.55)), "champ-niayes-paysage.jpg", 85)
    save_jpg(grade(Image.open(SRC / "niayes_5.jpg"), 1.06, 1.04), "marche-niayes.jpg", 84)
    save_jpg(grade(Image.open(SRC / "niayes_4.jpg"), 1.05, 1.03), "poivrons-niayes.jpg", 84)
    save_jpg(grade(Image.open(SRC / "niayes_1.jpg"), 1.06, 1.04), "courges-niayes.jpg", 84)
    # Variante very large pour la section terroir (recadrage éditorial).
    save_jpg(ImageOps.fit(hero, (1400, 1000), Image.Resampling.LANCZOS, centering=(0.5, 0.6)), "terroir-panorama.jpg", 85)


if __name__ == "__main__":
    emblem()
    photos()
