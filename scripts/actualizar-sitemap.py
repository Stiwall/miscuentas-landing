#!/usr/bin/env python3
"""Pone en sitemap.xml un <lastmod> honesto: la fecha del ultimo commit git del archivo de cada URL.

Por que existe: 33 de 37 URLs decian lastmod 2026-12-01 aunque se habian tocado el 17-21 de dic.
Un lastmod falso hace que Google deje de fiarse de el. Aqui no se inventa ninguna fecha: sale de
`git log -1 --format=%cs -- <archivo>`. La URL sin archivo o sin commit se deja como esta y se avisa.

Uso:
    python3 scripts/actualizar-sitemap.py            reescribe sitemap.xml
    python3 scripts/actualizar-sitemap.py --check    no escribe; sale 1 si algun lastmod no coincide

Correr DESPUES de commitear los cambios de contenido (el lastmod sale del commit, no del disco).
Los archivos con cambios sin commitear se avisan: su lastmod aun no refleja lo que hay en disco.
"""
import os
import re
import subprocess
import sys
from urllib.parse import urlparse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITEMAP = os.path.join(RAIZ, "sitemap.xml")
BLOQUE = re.compile(r"(<loc>([^<]+)</loc>\s*<lastmod>)([^<]*)(</lastmod>)")


def archivo_de(url):
    """URL limpia de GitHub Pages -> archivo del repo (None si no existe)."""
    ruta = urlparse(url).path
    if ruta in ("", "/"):
        cand = "index.html"
    elif ruta.endswith("/"):
        cand = ruta.strip("/") + "/index.html"
    else:
        cand = ruta.strip("/") + ".html"
    return cand if os.path.isfile(os.path.join(RAIZ, cand)) else None


def git(*args):
    return subprocess.run(["git", "-C", RAIZ, *args], capture_output=True, text=True).stdout.strip()


def fecha_commit(archivo):
    return git("log", "-1", "--format=%cs", "--", archivo) or None


def main(check):
    texto = open(SITEMAP, encoding="utf-8").read()
    sucios = {l[3:] for l in git("status", "--porcelain").splitlines()}
    cambios, sin_dato = [], []

    def sustituir(m):
        url, viejo = m.group(2), m.group(3)
        archivo = archivo_de(url)
        nuevo = fecha_commit(archivo) if archivo else None
        if not nuevo:
            sin_dato.append(url)
            return m.group(0)
        if archivo in sucios:
            print("AVISO: %s tiene cambios sin commitear; su lastmod aun no los refleja" % archivo)
        if nuevo != viejo:
            cambios.append((url, viejo, nuevo))
        return m.group(1) + nuevo + m.group(4)

    resultado = BLOQUE.sub(sustituir, texto)
    for url, viejo, nuevo in cambios:
        print("%s  %s -> %s" % (url, viejo, nuevo))
    for url in sin_dato:
        print("SIN ARCHIVO/COMMIT (se deja como esta): %s" % url)
    print("%d URLs con lastmod distinto, %d sin dato" % (len(cambios), len(sin_dato)))
    if check:
        return 1 if cambios else 0
    if resultado != texto:
        tmp = SITEMAP + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(resultado)
        os.replace(tmp, SITEMAP)
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
