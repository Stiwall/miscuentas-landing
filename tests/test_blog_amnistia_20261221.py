"""Articulo de amnistia fiscal Ley 30-26 publicado el 21-dic-2026."""
import json
import os
import re

ROOT = os.environ.get("LANDING_ROOT", os.path.join(os.path.dirname(__file__), ".."))
SLUG = "amnistia-fiscal-2026-ley-30-26"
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
    assert datos["Article"]["datePublished"] == "2026-12-21"
    assert datos["Article"]["url"] == URL
    assert datos["BreadcrumbList"]["itemListElement"][-1]["item"] == URL


def test_faq_schema_coincide_con_lo_visible():
    html = leer("blog/%s.html" % SLUG)
    visible = texto(html.split("</head>", 1)[1])
    preguntas = jsonld(html)["FAQPage"]["mainEntity"]
    assert len(preguntas) >= 4
    for q in preguntas:
        assert q["name"] in visible
        assert q["acceptedAnswer"]["text"] in visible


def test_contenido_clave_y_sin_promesa_ecf():
    t = texto(leer("blog/%s.html" % SLUG))
    for frase in ("31 de diciembre de 2026", "Norma General 04-26", "las multas no están cubiertas",
                  "45 días laborables", "15 %", "12 meses", "FI-DRECO-002"):
        assert frase in t, frase
    assert not re.search(r"emit\w* (tus |sus )?e-?CF", t, re.I)
    assert "facturador electrónico" not in t.lower()


def test_enlaces_internos_existen():
    html = leer("blog/%s.html" % SLUG)
    for destino in ("ley-30-26-republica-dominicana-que-cambia-pymes", "it1-declaracion-itbis-dgii"):
        assert 'href="%s"' % destino in html or 'href="/blog/%s"' % destino in html
        assert os.path.exists(os.path.join(ROOT, "blog", destino + ".html"))


def test_indice_y_sitemap():
    indice = leer("blog/index.html")
    primera = re.search(r'<div class="blog-grid">\s*<a href="([^"]+)"', indice)
    assert primera and primera.group(1) == SLUG
    sitemap = leer("sitemap.xml")
    entrada = re.search(r"<loc>%s</loc>\s*<lastmod>([^<]+)</lastmod>" % re.escape(URL), sitemap)
    assert entrada and entrada.group(1) == "2026-12-21"
