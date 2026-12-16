"""Guardian de las paginas legales (16-dic-2026).

Evita que vuelvan las contradicciones corregidas: GA4 negado en privacidad,
promesa de exportar "en cualquier momento", precios o e-CF mal descritos.
"""
import os
import re

ROOT = os.environ.get("LANDING_ROOT", os.path.join(os.path.dirname(__file__), ".."))


def _texto(nombre):
    with open(os.path.join(ROOT, nombre), encoding="utf-8") as f:
        html = f.read()
    cuerpo = html[html.index("<body>"):]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", cuerpo))


def test_privacidad_declara_ga4_y_no_lo_niega():
    t = _texto("privacidad.html")
    assert "Google Analytics 4" in t
    assert "No usamos cookies de rastreo" not in t
    assert "tools.google.com/dlpage/gaoptout" in open(os.path.join(ROOT, "privacidad.html"), encoding="utf-8").read()


def test_privacidad_no_promete_exportar_en_cualquier_momento():
    t = _texto("privacidad.html")
    assert "Exportar tus datos en cualquier momento" not in t
    assert "plan Pro" in t


def test_privacidad_nombra_proveedores_reales():
    t = _texto("privacidad.html")
    for p in ("Polar", "Railway", "Hetzner", "Resend", "Google Analytics", "Cloudflare"):
        assert p in t, p


def test_terminos_precios_y_moneda():
    t = _texto("terminos.html")
    for s in ("US$19", "US$190", "US$49", "US$490", "Polar", "renuevan automáticamente", "contracargo"):
        assert s in t, s


def test_terminos_ecf_y_responsable():
    t = _texto("terminos.html")
    assert "PSFE" in t
    assert "no emite comprobantes fiscales electrónicos" in t
    for nombre in ("terminos.html", "privacidad.html"):
        tx = _texto(nombre)
        assert "operado por Starlin Lebron" in tx
        assert "RNC" in tx
        assert "16 de diciembre de 2026" in tx
