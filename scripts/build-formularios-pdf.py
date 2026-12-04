"""
build-formularios-pdf.py — Genera los PDF descargables de /formularios/ imprimiendo cada página con Microsoft Edge (o Chrome) en modo headless,
con las mismas reglas @media print del sitio (A4, dos columnas, blanco y negro, sin encabezado ni pie del navegador).

Uso (desde la raíz del repo, con el sitio servido en local; por defecto http://localhost:8099, la config "calculadora-cientifica" de launch.json):
    python scripts/build-formularios-pdf.py [URL_BASE]
Salida: formularios/pdf/formulario-<materia>.pdf (se commitean: el sitio es estático). Volver a correrlo cada vez que cambie
scripts/build-formularios.py (y regenerar antes las páginas con ese script).
"""
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8099").rstrip("/")
SUBJECTS = ["matematica", "fisica", "quimica", "estadistica", "finanzas"]
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]

browser = next((b for b in BROWSERS if Path(b).exists()), None)
if not browser:
    sys.exit("No encontré Edge ni Chrome instalados.")
try:
    urllib.request.urlopen(BASE + "/formularios/", timeout=5)
except Exception as e:  # noqa: BLE001
    sys.exit(f"El sitio no responde en {BASE}: {e}")

out_dir = ROOT / "formularios" / "pdf"
out_dir.mkdir(parents=True, exist_ok=True)
for slug in SUBJECTS:
    out = out_dir / f"formulario-{slug}.pdf"
    if out.exists():
        out.unlink()
    cmd = [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
           f"--print-to-pdf={out}", f"{BASE}/formularios/{slug}/"]
    subprocess.run(cmd, check=False, capture_output=True, timeout=120)
    if not out.exists() or out.stat().st_size < 5000:
        sys.exit(f"No se pudo generar {out.name}")
    print(f"escrito: {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
