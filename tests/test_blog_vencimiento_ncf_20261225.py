"""Articulo vencimiento NCF 2026 publicado el 25-dic-2026 (Aviso Informativo 20-26)."""
import json
import os
import re

ROOT = os.environ.get("LANDING_ROOT", os.path.join(os.path.dirname(__file__), ".."))
SLUG = "vencimiento-ncf-2026-secuencias-2025"
URL = "https://miscuentasrd.com/blog/" + SLUG


def leer(ruta):
    with open(os.path.join(ROOT, ruta), encoding="utf-8") as f:
        return f.read()


def texto(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def jsonld(html):
    bloques = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    return {d["@type"]: d for d in (json.loads(b) for b in bloques)}


def test_articulo_metadatos_y_schema():
    html = leer("blog/%s.html" % SLUG)
    assert '<link rel="canonical" href="%s">' % URL in html
    assert '<meta property="og:url" content="%s">' % URL in html
    assert len(re.findall(r"<h1\b", html)) == 1
    datos = jsonld(html)
    assert {"Article", "FAQPage", "BreadcrumbList"} <= set(datos)
    assert datos["Article"]["datePublished"] == "2026-12-25"
    assert datos["Article"]["url"] == URL
    assert datos["BreadcrumbList"]["itemListElement"][-1]["item"] == URL


def test_contenido_y_ajustes_25dic():
    html = leer("blog/%s.html" % SLUG)
    visible = texto(html.split("</head>", 1)[1])
    assert "Aviso Informativo 20-26" in visible
    assert "(809) 689-3444" in visible
    assert "informacion@dgii.gov.do" in visible
    assert "25 de diciembre, 2026" in visible
    assert "para revisión" not in visible
    assert "31 de diciembre de 2026" in visible
    assert "1 de enero de 2027" in visible
    # enlaces internos
    for destino in ("que-es-el-ncf-republica-dominicana",
                    "como-hacer-606-607-dgii",
                    "606-607-que-son-quien-debe-enviarlos"):
        assert 'href="%s"' % destino in html


def test_faq_schema_coincide_con_lo_visible():
    html = leer("blog/%s.html" % SLUG)
    visible = texto(html.split("</head>", 1)[1])
    for q in jsonld(html)["FAQPage"]["mainEntity"]:
        assert q["name"] in visible


def test_indice_sitemap_y_enlace_guia():
    assert 'href="%s"' % SLUG in leer("blog/index.html")
    assert URL in leer("sitemap.xml")
    assert 'href="%s"' % SLUG in leer("blog/que-es-el-ncf-republica-dominicana.html")
