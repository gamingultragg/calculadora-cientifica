"""
indexnow.py — Avisa a Bing (y a Yandex, Naver, Seznam…) de las URLs del sitemap con el protocolo IndexNow.
Google NO usa IndexNow (para Google: Search Console).
Uso (después de publicar el sitio; el archivo de clave <clave>.txt de la raíz ya tiene que estar online):
    python scripts/indexnow.py              # todas las URLs del sitemap
    python scripts/indexnow.py URL [URL…]   # solo esas URLs
La clave es el nombre del único archivo [0-9a-f]{32}.txt de la raíz del repo (público a propósito: así lo pide el protocolo).
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "www.calculadoracientifica.com.ar"
keys = [p.stem for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
if len(keys) != 1:
    sys.exit(f"Tiene que haber exactamente un archivo de clave en la raíz (hay {len(keys)}).")
key = keys[0]
if len(sys.argv) > 1:
    urls = sys.argv[1:]
else:
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    urls = re.findall(r"<loc>([^<]+)</loc>", sm)
payload = {"host": HOST, "key": key, "keyLocation": f"https://{HOST}/{key}.txt", "urlList": urls}
req = urllib.request.Request(
    "https://api.indexnow.org/indexnow",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json; charset=utf-8"},
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f"IndexNow: HTTP {r.status} — {len(urls)} URLs enviadas")
except urllib.error.HTTPError as e:
    print(f"IndexNow: HTTP {e.code} {e.reason}", e.read().decode()[:300])
    sys.exit(1)
