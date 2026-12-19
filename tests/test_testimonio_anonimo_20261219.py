"""Testimonio anonimo autorizado el 19-dic-2026; sin datos que identifiquen."""
import os
import re

ROOT = os.environ.get("LANDING_ROOT", os.path.join(os.path.dirname(__file__), ".."))


def test_testimonio_anonimo_exacto_sin_identificadores():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        html = f.read()
    match = re.search(r'<section id="opiniones".*?</section>', html, re.S)
    assert match, "falta la seccion de opiniones"
    section = match.group(0)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", section))
    assert "«La uso en lo básico: registrar ventas, compras, cuentas por cobrar y cuentas por pagar. Me está resultando para lo que la uso. Sigue para adelante con esa app, te deseo mucho éxito»." in text
    assert "— Usuario de MisCuentas" in text
    assert not re.search(r"<(img|picture|svg)\b|background-image|srcset", section, re.I)
    assert section.count("<figure") == 1
    assert section.count("<blockquote") == 1
