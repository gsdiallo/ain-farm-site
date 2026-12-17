"""Recherche de visuels libres sur Wikimedia Commons (outil de conception, non utilisé en production)."""
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "media" / "research"
OUT.mkdir(parents=True, exist_ok=True)
UA = "AINFarmSiteBuilder/1.0 (demo website; local asset research)"


def api(params):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def search(term, limit=4):
    data = api({
        "action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {term}",
        "gsrnamespace": 6, "gsrlimit": limit, "prop": "imageinfo",
        "iiprop": "url|mime|size|extmetadata", "iiurlwidth": 1000, "format": "json",
    })
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    return pages


def main():
    terms = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    manifest = []
    for key, term in terms.items():
        print(f"## {key}: {term}")
        try:
            pages = search(term)
        except Exception as exc:
            print("  ERROR", exc)
            continue
        for idx, page in enumerate(pages):
            info = page["imageinfo"][0]
            meta = info.get("extmetadata", {})
            lic = meta.get("LicenseShortName", {}).get("value", "?")
            w, h = info.get("width"), info.get("height")
            if info.get("mime") not in {"image/jpeg", "image/png"}:
                continue
            thumb = info.get("thumburl") or info.get("url")
            target = OUT / f"{key}_{idx}.jpg"
            try:
                req = urllib.request.Request(thumb, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    raw = resp.read()
                img = Image.open(io.BytesIO(raw)).convert("RGB")
                img.save(target, "JPEG", quality=88, optimize=True)
                manifest.append({
                    "key": key, "idx": idx, "title": page["title"], "license": lic,
                    "artist": meta.get("Artist", {}).get("value", ""), "width": w, "height": h,
                    "file": str(target.relative_to(ROOT)).replace("\\", "/"),
                    "source": info.get("descriptionurl", ""), "original": info.get("url", ""),
                })
                print(f"  [{idx}] {page['title']} — {w}x{h} — {lic}")
            except Exception as exc:
                print(f"  [{idx}] download failed: {exc}")
            time.sleep(0.3)
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # planche-contact pour revue visuelle
    cols = 4
    thumbs = []
    for row in manifest:
        try:
            im = Image.open(ROOT / row["file"])
            im.thumbnail((320, 230))
            canvas = Image.new("RGB", (340, 270), "#f4ecdf")
            canvas.paste(im, ((340 - im.width) // 2, 8))
            thumbs.append((row, canvas))
        except Exception:
            pass
    for start in range(0, len(thumbs), 12):
        chunk = thumbs[start:start + 12]
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 340, rows * 270), "#e9dfcf")
        from PIL import ImageDraw
        draw = ImageDraw.Draw(sheet)
        for i, (row, canvas) in enumerate(chunk):
            x, y = (i % cols) * 340, (i // cols) * 270
            sheet.paste(canvas, (x, y))
            draw.text((x + 8, y + 244), f"{row['key']}_{row['idx']} · {row['license'][:22]}", fill="#2c1e15")
        sheet.save(OUT / f"sheet_{start // 12 + 1}.jpg", quality=88)
        print("sheet", start // 12 + 1, "count", len(chunk))


if __name__ == "__main__":
    main()
