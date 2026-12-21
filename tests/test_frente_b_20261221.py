"""Frente B (21-dic-2026): UTM en CTA de registro, enlaces internos y lastmod honesto del sitemap."""
import glob
import os
import re
import subprocess
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = "https://app.miscuentasrd.com"
UTM_BASE = "utm_source=landing&utm_medium=cta&utm_campaign="

PAGINAS = sorted(
    p for p in glob.glob(os.path.join(RAIZ, "*.html")) + glob.glob(os.path.join(RAIZ, "blog", "*.html"))
)

# Texto del enlace que promete empezar/probar gratis: tiene que ir al registro.
PROMESA = re.compile(r"(prueba|probar|empez|empiez|crear (mi )?cuenta|registrarse)", re.I)
CLUSTER = [
    "que-es-el-ncf-republica-dominicana",
    "como-hacer-606-607-dgii",
    "606-607-que-son-quien-debe-enviarlos",
    "como-llenar-formato-606-dgii",
    "como-llenar-formato-607-dgii",
    "como-obtener-rnc-persona-fisica-dgii",
    "it1-declaracion-itbis-dgii",
    "ley-30-26-republica-dominicana-que-cambia-pymes",
    "calendario-fiscal-dgii-2026",
]


def slug_de(ruta):
    rel = os.path.relpath(ruta, RAIZ)[:-5]
    if rel == "index":
        return "home"
    if rel == "blog/index":
        return "blog"
    if rel.startswith("blog/"):
        return "blog-" + rel[5:]
    return rel


def enlaces_app(ruta):
    s = open(ruta, encoding="utf-8").read()
    for m in re.finditer(r'<a\b[^>]*?href="(https://app\.miscuentasrd\.com[^"]*)"[^>]*>(.*?)</a>', s, re.S):
        texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(2))).strip()
        yield m.group(1), texto


def test_registro_lleva_utm_con_slug_de_su_pagina():
    malos = []
    for p in PAGINAS:
        esperado = UTM_BASE + slug_de(p)
        for href, texto in enlaces_app(p):
            if "registro=1" in href and not href.endswith("?registro=1&" + esperado):
                malos.append((os.path.relpath(p, RAIZ), href, texto))
    assert not malos, malos[:10]


def test_cta_que_promete_empezar_va_al_registro():
    malos = []
    for p in PAGINAS:
        for href, texto in enlaces_app(p):
            if PROMESA.search(texto) and "registro=1" not in href:
                malos.append((os.path.relpath(p, RAIZ), href, texto))
    assert not malos, malos[:10]


def test_iniciar_sesion_queda_intacto():
    total = 0
    for p in PAGINAS:
        for href, texto in enlaces_app(p):
            if texto.lower() == "iniciar sesión":
                total += 1
                assert href == APP, (p, href)
    assert total > 0


def test_cada_articulo_enlaza_precios():
    faltan = []
    for p in PAGINAS:
        if "/blog/" in p:
            s = open(p, encoding="utf-8").read()
            if not re.search(r'href="/precios"', s):
                faltan.append(os.path.relpath(p, RAIZ))
    assert not faltan, faltan


def test_cluster_se_enlaza_entre_si_y_destinos_existen():
    for slug in CLUSTER:
        ruta = os.path.join(RAIZ, "blog", slug + ".html")
        assert os.path.exists(ruta), slug
        s = open(ruta, encoding="utf-8").read()
        enlazados = {o for o in CLUSTER if o != slug and re.search(r'href="(/blog/)?%s"' % re.escape(o), s)}
        assert len(enlazados) >= 4, (slug, sorted(enlazados))


@pytest.mark.skipif(not os.path.isdir(os.path.join(RAIZ, ".git")), reason="el banco no copia .git; se corre en el repo real")
def test_sitemap_lastmod_coincide_con_git():
    r = subprocess.run(
        [sys.executable, os.path.join(RAIZ, "scripts", "actualizar-sitemap.py"), "--check"],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
