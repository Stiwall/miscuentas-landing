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


def test_exportacion_en_todos_los_planes_17dic():
    # 17-dic-2026: exportar los datos propios deja de ser exclusivo de Pro.
    for nombre in ("terminos.html", "privacidad.html"):
        t = _texto(nombre)
        assert "función del plan Pro" not in t, nombre
        assert "si tu plan lo permite" not in t, nombre
        assert "en todos los planes" in t, nombre
        assert "starlin.lebron@miscuentasrd.com" in t, nombre


def test_privacidad_nombra_proveedores_reales():
    t = _texto("privacidad.html")
    for p in ("Polar", "Hetzner", "Resend", "Google Analytics", "Cloudflare"):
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
        assert "17 de diciembre de 2026" in tx
        assert "16 de diciembre de 2026" not in tx
        assert '"dateModified": "2026-12-17"' in open(os.path.join(ROOT, nombre), encoding="utf-8").read()


def test_terminos_plazos_de_aviso_17dic():
    t = _texto("terminos.html")
    assert "al menos 30 días de anticipación" in t
    assert "al menos 15 días de anticipación" in t
    assert "al menos 15 días de anticipación" in _texto("privacidad.html")


def test_terminos_retracto_5_dias_17dic():
    t = _texto("terminos.html")
    assert "5 días calendario" in t
    assert "primera compra" in t
    assert "renovaciones" in t
    assert "facturas o reportes" in t


def test_terminos_ecf_futuro_sin_prometer_17dic():
    t = _texto("terminos.html")
    assert "PSFE aliado" in t
    for s in ("excedente", "certificado digital", "secuencias", "contingencia"):
        assert s in t, s
    assert "no forma parte del Servicio" in t
    assert "ya emite" not in t and "ya está disponible" not in t
