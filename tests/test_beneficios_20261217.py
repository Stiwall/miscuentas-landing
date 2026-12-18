"""Guardian de los beneficios de planes (17-dic-2026, orden de stick para Starlin).

Free gana clientes/proveedores/cotizaciones; Basico gana cotizaciones ilimitadas;
Pro sube a 10 empresas y conciliacion bancaria es solo suya (3668c28). No se
anuncian usuarios extra: un cliente no puede dar acceso a otra persona.
"""
import json
import os
import re

ROOT = os.environ.get("LANDING_ROOT", os.path.join(os.path.dirname(__file__), ".."))


def _html(nombre):
    with open(os.path.join(ROOT, nombre), encoding="utf-8") as f:
        return f.read()


def _texto(nombre):
    html = _html(nombre)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def _jsonld(nombre):
    bloques = re.findall(r'<script type="application/ld\+json">(.*?)</script>', _html(nombre), re.S)
    return [json.loads(b) for b in bloques]


def test_precios_tabla_con_limites_nuevos():
    t = _texto("precios.html")
    assert "Clientes 25 Sin límite Sin límite" in t
    assert "Proveedores 15 Sin límite Sin límite" in t
    assert "Cotizaciones 15/mes Ilimitadas Ilimitadas" in t
    assert "Empresas 1 1 Hasta 10" in t
    assert "Conciliación bancaria — — ✓" in t
    assert "Exportación CSV de tus datos ✓ ✓ ✓" in t
    assert "Usuarios 1" not in t


def test_jsonld_precios_coincide_con_lo_visible():
    ofertas = {o["name"]: o["description"] for b in _jsonld("precios.html") if b.get("offers") for o in b["offers"]}
    assert "Hasta 10 empresas" in ofertas["Pro"]
    assert "usuario" not in ofertas["Pro"]
    assert "cotizaciones ilimitadas" in ofertas["Básico"]
    faq = [q for b in _jsonld("precios.html") if b.get("@type") == "FAQPage" for q in b["mainEntity"]]
    gratis = next(q for q in faq if "plan gratis" in q["name"])["acceptedAnswer"]["text"]
    assert "25 clientes" in gratis and "15 proveedores" in gratis
    assert gratis in _texto("precios.html")


def test_jsonld_index_y_contadores_sin_limites_viejos():
    for pagina in ("index.html", "contadores.html"):
        texto_ld = json.dumps(_jsonld(pagina), ensure_ascii=False)
        assert "5 empresas" not in texto_ld
        assert "3 usuarios" not in texto_ld
        assert "10 clientes" not in texto_ld
        assert "función del plan Pro" not in texto_ld


def test_ninguna_pagina_promete_usuarios_ni_csv_solo_pro():
    for pagina in ("index.html", "precios.html", "contadores.html", "seguridad.html", "blog/miscuentas-vs-alegra.html"):
        t = _texto(pagina)
        assert not re.search(r"[Hh]asta \d+ usuarios", t), pagina
        assert "acceso por persona" not in t, pagina
        assert not re.search(r"CSV[^.]{0,40}desde el plan Pro", t), pagina
        assert "e-CF incluidos" not in t, pagina


def _crudo(nombre):
    with open(os.path.join(ROOT, nombre), encoding="utf-8") as f:
        return f.read()


def test_barrido_sin_multiusuario_ni_precios_viejos_en_textos_vigentes():
    # Barrido 17-dic-2026: un cliente no puede invitar usuarios (POST /api/user-roles
    # es solo del admin global), asi que ninguna ficha vigente puede prometer roles por
    # usuario. DIRECTORY-KIT se pega en directorios: sus precios son la oferta actual.
    vigentes = ["index.html", "llms.txt", "blog/miscuentas-vs-excel.html",
                "DIRECTORY-KIT.md", "VERDAD-COMERCIAL.md"]
    for nombre in vigentes:
        t = _crudo(nombre)
        assert not re.search(r"[Mm]ulti-?usuario con roles", t), nombre
        assert "Usuarios con roles" not in t, nombre
    kit = _crudo("DIRECTORY-KIT.md")
    assert "RD$990" not in kit and "RD$2,490" not in kit
    assert "US$19" in kit and "US$49" in kit
    trial = next(l for l in _crudo("VERDAD-COMERCIAL.md").splitlines() if l.startswith("- **14 días**"))
    assert not re.search(r"\d+ usuarios", trial)


def test_contador_gratis_y_ocr_606_18dic2026():
    """18-dic-2026: contador invitado gratis (Free 1, Basico 1, Pro 3) y OCR 606 solo Pro,
    en main de la app (56148c0e). Sin e-CF propio."""
    idx = _texto("index.html")
    pre = _texto("precios.html")
    con = _texto("contadores.html")
    assert "Invita a tu contador, sin costo" in idx
    assert idx.count("1 contador invitado gratis") >= 2 and "3 contadores invitados gratis" in idx
    assert "foto (OCR) para el 606" in idx
    assert "Contadores invitados gratis (solo lectura y reportes) 1 1 3" in pre
    assert "Leer facturas de compra con foto (OCR) para el 606 — — ✓" in pre
    assert "Invitación del dueño (gratis)" in con and "hasta 3 en Pro" in con
    assert "Hasta 5" not in con
    for nombre in ("index.html", "precios.html", "contadores.html"):
        ld = json.dumps(_jsonld(nombre), ensure_ascii=False)
        assert "usuarios" not in ld.lower(), nombre
