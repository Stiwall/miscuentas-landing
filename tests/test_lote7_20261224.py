"""Lote 7 UI (auditoría Opus 24-dic-2026, #25): cabecera con separación
mínima de 32px entre logo, menú y botones, y texto #09100f sobre el naranja
(el blanco daba 2,57:1, por debajo del 4,5:1 de WCAG AA)."""
import glob
import os
import re

ROOT = os.environ.get("LANDING_ROOT", os.path.join(os.path.dirname(__file__), ".."))


def _html(nombre):
    with open(os.path.join(ROOT, nombre), encoding="utf-8") as f:
        return f.read()


def test_index_cabecera_separacion_32():
    h = _html("index.html")
    assert re.search(r"nav\{[^}]*gap:32px", h)
    # hasta 1320 los enlaces viven en el menú hamburguesa: a 1024 los botones
    # salían de pantalla con los 9 enlaces en línea
    assert "@media(max-width:1320px){ .nav-links{display:none} .nav-tog{display:flex} }" in h
    for enlace in ["/app-contable", "/contadores", "/seguridad", "/migracion"]:
        assert h.count(f'href="{enlace}"') >= 2  # cabecera y menú móvil


def test_botones_naranja_texto_oscuro():
    for ruta in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        with open(ruta, encoding="utf-8") as f:
            h = f.read()
        assert "background:var(--o);color:#fff" not in h, ruta
    assert ".btn-cta{background:var(--o);color:#09100f" in _html("index.html")


def test_cabeceras_secundarias_gap_32():
    for nombre in ["precios.html", "contadores.html", "migracion.html", "seguridad.html"]:
        assert "gap:32px;padding:0 clamp(16px,5vw,52px)" in _html(nombre), nombre


def test_cta_sin_reglas_blancas_en_cascada():
    # .m-menu a y .art-cta pisaban el color oscuro del boton naranja
    assert ".m-ctas .btn-cta{color:#09100f}" in _html("index.html")
    for ruta in glob.glob(os.path.join(ROOT, "blog", "*.html")):
        with open(ruta, encoding="utf-8") as f:
            assert "color:#fff !important" not in f.read(), ruta

