"""Télécharge des candidats visuels depuis des catégories Wikimedia Commons et consigne leurs crédits."""
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "media" / "research"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "AINFarmSiteBuilder/1.0 (demo website; local asset research)"}
sys.stdout.reconfigure(encoding="utf-8")


def api(params):
    params = {**params, "format": "json", "action": "query"}
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as resp:
        return json.load(resp)


def main():
    terms = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
    for key, spec in terms.items():
        cat = spec if isinstance(spec, str) else spec["category"]
        limit = spec.get("limit", 8) if isinstance(spec, dict) else 8
        print("##", key, cat)
        try:
            data = api({"generator": "categorymembers", "gcmtitle": cat, "gcmtype": "file", "gcmlimit": limit,
                        "prop": "imageinfo", "iiprop": "url|mime|size|extmetadata", "iiurlwidth": 1100})
        except Exception as exc:
            print("  query failed", exc)
            continue
        pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p["title"])
        for idx, page in enumerate(pages):
            info = page["imageinfo"][0]
            if info.get("mime") not in {"image/jpeg", "image/png"}:
                continue
            target = OUT / f"{key}_{idx}.jpg"
            if target.exists():
                print("  exists", target.name, page["title"])
            else:
                try:
                    req = urllib.request.Request(info.get("thumburl") or info["url"], headers=UA)
                    with urllib.request.urlopen(req, timeout=40) as resp:
                        raw = resp.read()
                    Image.open(io.BytesIO(raw)).convert("RGB").save(target, "JPEG", quality=90, optimize=True)
                except Exception as exc:
                    print("  download failed", exc)
                    continue
                time.sleep(0.5)
            meta = info.get("extmetadata", {})
            manifest = [row for row in manifest if row["file"] != str(target.relative_to(ROOT)).replace("\\", "/")]
            manifest.append({
                "key": key, "idx": idx, "title": page["title"],
                "license": meta.get("LicenseShortName", {}).get("value", "?"),
                "artist": meta.get("Artist", {}).get("value", ""), "credit": meta.get("Credit", {}).get("value", ""),
                "width": info.get("width"), "height": info.get("height"),
                "file": str(target.relative_to(ROOT)).replace("\\", "/"),
                "source": info.get("descriptionurl", ""), "original": info.get("url", ""),
            })
            print(" ", idx, page["title"])
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    cols = 3
    tile_w, tile_h = 440, 360
    thumbs = []
    for row in manifest:
        if row["key"] not in terms:
            continue
        try:
            im = Image.open(ROOT / row["file"])
            im = ImageOps.exif_transpose(im)
            im.thumbnail((tile_w - 16, tile_h - 44))
            canvas = Image.new("RGB", (tile_w, tile_h), "#f4ecdf")
            canvas.paste(im, ((tile_w - im.width) // 2, 8))
            draw = ImageDraw.Draw(canvas)
            draw.text((10, tile_h - 30), f"{row['key']}_{row['idx']} · {row['title'][5:48]}", fill="#2c1e15")
            draw.text((10, tile_h - 16), f"{row['license'][:36]}", fill="#6e5a45")
            thumbs.append(canvas)
        except Exception as exc:
            print("thumb error", row["file"], exc)
    if thumbs:
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), "#e9dfcf")
        for i, tile in enumerate(thumbs):
            sheet.paste(tile, ((i % cols) * tile_w, (i // cols) * tile_h))
        sheet.save(OUT / "sheet_commons.jpg", quality=88)
        print("sheet_commons.jpg", sheet.size, len(thumbs))


if __name__ == "__main__":
    main()
