#!/usr/bin/env python3
"""Comprueba que el precio publicado sea el mismo en todo el sitio.

Por que existe: en agosto de 2026 el precio estaba copiado a mano en 30 sitios de 6
paginas. La landing decia RD$990 y la app cobraba US$19 (~RD$1,100), y nadie lo vio
hasta que lo encontro un informe externo. Mientras el precio siga escrito a mano en
cada pagina, esto se vuelve a descolocar: esto es lo que lo caza.

Uso:  python3 scripts/verificar-precios.py     (0 = todo coherente, 1 = hay que mirar)
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# El precio publico. Si cambia, se cambia AQUI y el script dira que paginas quedaron atras.
PRECIOS = {"Básico": "US$19", "Pro": "US$49"}
# Anual: 12 meses se cobran 10 (usdPriceFor en lib/plans.js de la app).
PRECIOS_ANUALES = {"Básico": "US$190", "Pro": "US$490"}

# Lo mismo pero como lo escribe el JSON-LD: sin simbolo, y el 0 del plan Free.
MONEDA = "USD"
PRECIOS_SCHEMA = {"0"} | {v.removeprefix("US$") for v in PRECIOS.values()} | {"190", "490"}  # 190/490 solo como precio ANUAL


def ofertas_de(nodo):
    """Todas las Offer del documento, esten sueltas, en lista o dentro de @graph."""
    if isinstance(nodo, dict):
        if nodo.get("@type") == "Offer":
            yield nodo
        for valor in nodo.values():
            yield from ofertas_de(valor)
    elif isinstance(nodo, list):
        for elemento in nodo:
            yield from ofertas_de(elemento)

# Lo que no puede aparecer: precios viejos y argumentos que ya no son ciertos.
PROHIBIDO = [
    ("RD$990", "precio viejo en pesos del plan Basico"),
    ("RD$2,490", "precio viejo en pesos del plan Pro"),
    ("precio fijo en DOP", "argumento de moneda: ya se cobra en dolares"),
    ("cobra en pesos dominicanos", "argumento de moneda: ya se cobra en dolares"),
    ("Precio en pesos dominicanos", "argumento de moneda: ya se cobra en dolares"),
    ("sin variaciones por el tipo de cambio", "argumento de moneda: ya se cobra en dolares"),
    ("add-on RD$300", "el 606/607 no esta cerrado por plan: /api/dgii/* no lo cobra"),
    ("Usuarios ilimitados", "Pro tiene max_users: 3 en planPermissions.js"),
    ("Todos los reportes DGII", "606/607/608 no estan cerrados por plan: son iguales en Free, Basico y Pro"),
    # Beneficios 17-dic-2026 (planPermissions.js de develop): Pro sube a 10 empresas y
    # ningun cliente puede dar acceso a otra persona (POST /api/user-roles es solo del
    # admin global y las sub-empresas del panel no tienen correo para entrar). Ni el
    # numero viejo ni la promesa de usuarios por persona pueden volver.
    ("Hasta 5 empresas", "Pro tiene max_empresas: 10 desde el 17-dic-2026"),
    ("hasta 5 empresas", "Pro tiene max_empresas: 10 desde el 17-dic-2026"),
    ("Hasta 3 usuarios", "un cliente no puede invitar usuarios: /api/user-roles es solo del admin global"),
    ("hasta 3 usuarios", "un cliente no puede invitar usuarios: /api/user-roles es solo del admin global"),
    ("Das acceso por persona", "no existe acceso por persona para el cliente: /api/user-roles es solo del admin global"),
    ("roles por persona", "no existe acceso por persona para el cliente: /api/user-roles es solo del admin global"),
    ("10 clientes", "Free tiene max_clientes: 25 desde el 17-dic-2026"),
    ("ulti-usuario con roles", "un cliente no puede invitar usuarios: /api/user-roles es solo del admin global"),
    ("Usuarios con roles", "un cliente no puede invitar usuarios: /api/user-roles es solo del admin global"),
]

# Lo mismo, pero cuando la frase se puede escribir de diez maneras. La lista de arriba
# tenia "cobra en pesos dominicanos" exacto y el articulo de la comparativa decia "cobre
# en pesos": se colo por una conjugacion y estuvo meses atacando a Alegra por cobrar en
# dolares, que es justo lo que hacemos nosotros.
# Conciliacion bancaria: desde 3668c28 (30-nov-2026, en main) /api/conciliacion* lleva
# requireFeature('conciliacion') y solo la tiene Pro con suscripcion activa. La regla
# de agosto (prohibirla como <li> de plan) quedo al reves; ahora lo prohibido es
# marcarla con ✓ en las columnas Free o Basico de una tabla comparativa.
CONCILIACION_FILA = re.compile(r"<tr><td>(?:Conciliación|Reconciliación) bancaria</td>(.*?)</tr>", re.S)

PROHIBIDO_REGEX = [
    (r"cobr\w*\s+(?:\w+\s+){0,3}?en\s+pesos", "argumento de moneda: solo se cobra en USD"),
    (r"precios?\s+(?:reales?|fijos?)\s+en\s+pesos", "argumento de moneda: solo se cobra en USD"),
]


# Credenciales oficiales que NO tenemos. El producto no emite e-CF: no firma XML, no
# transmite al webservice y no esta autorizado por la DGII (routes/accounting.js:1701 de
# la app lo dice: la serie E se admite solo para REGISTRAR lo que el cliente ya emitio con
# un sistema certificado). El 16-ago-2026 el blog afirmaba lo contrario en 3 paginas:
# "software autorizado por la DGII", "carga de tu certificado INDOTEL" y "acompanamiento
# en el set de pruebas". Inventarse un sello de un organismo publico es de lo peor que
# puede decir el sitio.
#
# No se pueden prohibir a secas: el sitio EXPLICA el proceso de la DGII y ahi las mismas
# frases son ciertas ("elige tu software autorizado por la DGII"). Lo que no vale es
# decirlas de NOSOTROS, asi que solo saltan si "MisCuentas" esta cerca.
# Grupo 1: frases que SOLO se pueden estar diciendo de nosotros. El articulo explica el
# proceso hablandole al lector de "un certificado", nunca de "carga directa de TU
# certificado"; describe el webservice con el verbo ("transmitirlo al webservice"), no con
# nuestro sustantivo de folleto. Por eso basta con que "MisCuentas" ande cerca.
VENTANA_MISCUENTAS = 400
PROHIBIDO_CERCA_DE_MISCUENTAS = [
    (r"emisi[oó]n\s+autom[aá]tica\s+de\s+e-?CF", "no emitimos e-CF, solo registramos los ajenos"),
    (r"(?:carga|subida)\s+(?:directa\s+)?de\s+tu\s+certificado", "no existe la carga de certificado INDOTEL"),
    (r"set\s+de\s+pruebas\s+de\s+certificaci[oó]n", "no acompanamos el set de pruebas"),
    (r"transmisi[oó]n\s+al\s+webservice", "no transmitimos nada a la DGII"),
    (r"firma\s+digital\s+y\s+transmisi[oó]n", "no firmamos ni transmitimos nada"),
]

# Grupo 2: las mismas palabras son CIERTAS explicando el proceso ("elige tu software
# autorizado por la DGII"), asi que aqui la ventana de 400 daba 6 falsos positivos: cazaba
# el texto educativo y, peor, cazaba nuestras propias negaciones ("MisCuentas NO es un
# software autorizado por la DGII"). Un guardian que grita en la frase honesta acaba
# desactivado. Se exige que "MisCuentas" este en la MISMA frase y que esa frase no la
# niegue.
PROHIBIDO_AFIRMADO_DE_MISCUENTAS = [
    (r"autorizad[oa]\s+por\s+la\s+DGII", "credencial que no tenemos: la DGII no nos autorizo"),
    (r"homologad[oa]", "credencial que no tenemos"),
    (r"certificad[oa]s?\s+para\s+emitir", "credencial que no tenemos"),
    (r"(?:preparado|listo)s?\s+para\s+(?:la\s+emisi[oó]n\s+de\s+)?el?\s*e-?CF", "insinua una capacidad que no existe"),
]
# "Si mas adelante integramos un PSFE aliado autorizado por la DGII..." es un condicional
# futuro, no una credencial que digamos tener: se trata como no-afirmacion igual que una
# negacion. Solo vale "si mas adelante"; una afirmacion real sigue saltando.
NEGACION = re.compile(r"\b(?:no|nunca|todav[ií]a\s+no|a[uú]n\s+no|sin|si\s+m[aá]s\s+adelante)\b", re.I)


def frase_de(texto, ini, fin):
    """El trozo de texto alrededor de la coincidencia, sin marcado y sin cruzar puntos.

    Los limites son el punto, los signos de cierre y las etiquetas de bloque: un <li> es
    una frase aunque no lleve punto final.
    """
    izq = max(
        (texto.rfind(c, 0, ini) for c in (". ", "! ", "? ", "<li", "<p", "<h", "<td", "<tr")),
        default=-1)
    der = min(
        (p for p in (texto.find(c, fin) for c in (". ", "! ", "? ", "</li", "</p", "</h", "</td"))
         if p != -1),
        default=len(texto))
    return re.sub(r"<[^>]+>", " ", texto[izq + 1:der])


DOMINIO = "https://miscuentasrd.com"
# href/src/content que apuntan a un fichero nuestro. Se ignoran anclas, mailto,
# tel, data: y todo lo que viva en otro dominio.
REF_ASSET = re.compile(r'(?:href|src|content)="([^"]+\.(?:png|jpg|jpeg|webp|avif|svg|ico|css|js|pdf))"', re.I)


# El JSON-LD referencia imagenes sin href/src/content ("screenshot": [...], "image": ...)
# y ahi vivia la mitad de los assets del sitio, sin comprobar. Hasta el 16-ago-2026
# apuntaban a raw.githubusercontent.com, que depende de que el repo siga publico.
REF_JSONLD = re.compile(r'"(?:https?://[^"]+\.(?:png|jpg|jpeg|webp|avif|svg|ico))"', re.I)


def referencias_locales(texto):
    candidatas = REF_ASSET.findall(texto) + [
        u.strip('"') for u in REF_JSONLD.findall(texto)
    ]
    for ref in candidatas:
        if ref.startswith(DOMINIO):
            ref = ref[len(DOMINIO):]
        elif "//" in ref or ref.startswith(("data:", "mailto:", "tel:", "#")):
            continue
        # /cdn-cgi/ lo inyecta y lo sirve Cloudflare, no vive en el repo.
        if ref.startswith("/cdn-cgi/"):
            continue
        yield ref


def htmls():
    for raiz, dirs, ficheros in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "graphify-out")]
        for f in ficheros:
            if f.endswith(".html") and ".bak" not in f:
                yield os.path.join(raiz, f)


fallos = []
paginas_con_precio = 0

for ruta in htmls():
    rel = os.path.relpath(ruta, RAIZ)
    t = open(ruta, encoding="utf-8", errors="replace").read()

    for texto, motivo in PROHIBIDO:
        if texto in t:
            fallos.append(f"{rel}: aparece {texto!r} — {motivo}")

    for m in CONCILIACION_FILA.finditer(t):
        celdas = re.findall(r"<td[^>]*>(.*?)</td>", m.group(1))
        if any("✓" in c for c in celdas[:2]):
            fallos.append(f"{rel}: conciliacion bancaria con ✓ en Free o Basico — es solo de Pro desde 3668c28")

    for patron, motivo in PROHIBIDO_REGEX:
        for m in re.finditer(patron, t, re.I):
            fallos.append(f"{rel}: aparece {m.group(0)!r} — {motivo}")

    for patron, motivo in PROHIBIDO_CERCA_DE_MISCUENTAS:
        for m in re.finditer(patron, t, re.I):
            ventana = t[max(0, m.start() - VENTANA_MISCUENTAS):m.end() + VENTANA_MISCUENTAS]
            if "MisCuentas" in ventana:
                fallos.append(f"{rel}: {m.group(0)!r} dicho de MisCuentas — {motivo}")

    for patron, motivo in PROHIBIDO_AFIRMADO_DE_MISCUENTAS:
        for m in re.finditer(patron, t, re.I):
            frase = frase_de(t, m.start(), m.end())
            if "MisCuentas" in frase and not NEGACION.search(frase):
                fallos.append(f"{rel}: {m.group(0)!r} afirmado de MisCuentas — {motivo}")

    # Que el fichero que la pagina promete exista de verdad. Hasta el 16-ago-2026
    # dos paginas anunciaban /screenshots/og.png y 13 pedian /favicon.ico: los dos
    # devolvian 404. Una imagen social rota no se ve al mirar la pagina, solo al
    # compartirla, asi que nadie lo nota.
    for ref in referencias_locales(t):
        destino = os.path.join(RAIZ, ref.lstrip("/")) if ref.startswith("/") \
            else os.path.normpath(os.path.join(os.path.dirname(ruta), ref))
        if not os.path.exists(destino):
            fallos.append(f"{rel}: apunta a {ref} y ese fichero no existe")

    if any(v in t for v in PRECIOS.values()):
        paginas_con_precio += 1

    # el marcado JSON-LD tiene que ser valido y no contradecir a la pagina
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            datos = json.loads(m.group(1))
        except json.JSONDecodeError as e:
            fallos.append(f"{rel}: JSON-LD invalido ({e})")
            continue

        # Que PARSEE no basta: hasta el 16-ago-2026 el schema publicaba 990 y 2490 en DOP
        # mientras la pagina cobraba US$19 y US$49, y este script daba verde. Google lee el
        # schema, no el texto: una oferta que contradice a la pagina es precio falso.
        for oferta in ofertas_de(datos):
            precio = str(oferta.get("price", "")).strip()
            moneda = str(oferta.get("priceCurrency", "")).strip()
            nombre = oferta.get("name") or "sin nombre"
            if moneda and moneda != MONEDA:
                fallos.append(
                    f"{rel}: JSON-LD oferta {nombre!r} en {moneda} — solo se cobra en {MONEDA}")
            if precio and precio not in PRECIOS_SCHEMA:
                fallos.append(
                    f"{rel}: JSON-LD oferta {nombre!r} con price={precio!r} — "
                    f"los precios reales son {sorted(PRECIOS_SCHEMA)}")
            if precio in {"190", "490"} and "Anual" not in str(nombre):
                fallos.append(
                    f"{rel}: JSON-LD oferta {nombre!r} con price={precio!r} — "
                    "190/490 solo valen como precio anual (nombre 'Anual')")

    # una MENSUALIDAD en dolares que no sea una de las nuestras. Se exige el "/mes" a
    # proposito: el sitio menciona cifras en dolares que no son precios (tasas, multas),
    # y marcarlas seria ruido. Los precios de competidores van como USD$29, no US$29.
    for m in re.finditer(r"US\$(\d+)\s*/\s*mes", t):
        if f"US${m.group(1)}" not in PRECIOS.values():
            ctx = re.sub(r"\s+", " ", t[max(0, m.start() - 70):m.start() + 40])
            fallos.append(f"{rel}: mensualidad US${m.group(1)}/mes desconocida — ...{ctx.strip()}...")
    for m in re.finditer(r"US\$(\d+)\s*/\s*año", t):
        if f"US${m.group(1)}" not in PRECIOS_ANUALES.values():
            ctx = re.sub(r"\s+", " ", t[max(0, m.start() - 70):m.start() + 40])
            fallos.append(f"{rel}: anualidad US${m.group(1)}/año desconocida — ...{ctx.strip()}...")

# e-CF: desde el anuncio DGII del 30-nov-2026 no hay fecha nueva. Estas frases presentan
# el 15-nov-2026 como plazo vigente o vencido con sanciones: si alguna vuelve, es que un
# articulo quedo desactualizado. Las menciones HISTORICAS ("la prorroga del Aviso 06-26
# vencio el 15 de noviembre de 2026") no estan en esta lista y siguen permitidas.
ECF_DESACTUALIZADO = [
    "Fecha límite: 15 nov 2026",
    "15 nov 2026",
    "El plazo del e-CF venció el 15 de noviembre de 2026",
    "El plazo venció el 15 de noviembre de 2026",
    "tienes hasta el 15 de noviembre de 2026",
    "tu fecha límite es la misma",
    "estás fuera de la norma",
    "el plazo del 15 de noviembre no se extiende",
    "Dentro de plazo",
]
for ruta in htmls():
    rel = os.path.relpath(ruta, RAIZ)
    t = open(ruta, encoding="utf-8", errors="replace").read()
    for frase in ECF_DESACTUALIZADO:
        if frase in t:
            fallos.append(f"{rel}: afirma fecha e-CF desactualizada {frase!r} — los plazos definitivos salen en el primer trimestre de 2027, sin fecha definida")

# llms.txt lo leen los bots de IA: un precio corrupto ahi se propaga a las respuestas.
_llms = os.path.join(RAIZ, "llms.txt")
if os.path.exists(_llms):
    _lt = open(_llms, encoding="utf-8").read()
    for malo in ("RD$", "/bin/bash"):
        if malo in _lt:
            fallos.append(f"llms.txt: contiene {malo!r} — precios en US$ (ver VERDAD-COMERCIAL.md)")
    for bueno in ("US$0", "US$19", "US$49", "US$190", "US$490"):
        if bueno not in _lt:
            fallos.append(f"llms.txt: falta el precio {bueno}")

# Datos estructurados de /precios (1-dic-2026): Search Console marco 2 avisos —
# 1 problema no critico de fragmentos de producto y 1 ficha de comercio no valida.
# Causa segun Google (developers.google.com/search/docs/appearance/structured-data/merchant-listing):
# - merchant listing exige `image` en Product (requerido): no estaba.
# - `availability` en cada Offer (recomendado, pero Search Console lo marca como
#   problema no critico en fragmentos de producto): no estaba.
# - merchant listing exige price > 0: la oferta Free (US$0) no es una compra y no
#   puede ir en las ofertas del Product. El plan Free sigue en la pagina y en el FAQ.
# Sin shippingDetails ni hasMerchantReturnPolicy: es un SaaS, no hay envio fisico
# ni politica de devolucion documentada; inventarlos seria mentir. Esos dos campos
# seguiran como aviso NO critico en Search Console y eso es lo correcto.
_PRECIOS_HTML = os.path.join(RAIZ, "precios.html")
_t_precios = open(_PRECIOS_HTML, encoding="utf-8", errors="replace").read()
_productos = []
for _m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', _t_precios, re.S):
    try:
        _d = json.loads(_m.group(1))
    except json.JSONDecodeError:
        continue
    if isinstance(_d, dict) and _d.get("@type") == "Product":
        _productos.append(_d)
if len(_productos) != 1:
    fallos.append(f"precios.html: se esperaba 1 JSON-LD Product y hay {len(_productos)}")
else:
    _prod = _productos[0]
    if not _prod.get("image") or not isinstance(_prod.get("image"), list):
        fallos.append("precios.html: Product sin `image` — Google lo exige para merchant listings (ficha no valida)")
    _ofertas = _prod.get("offers")
    if not isinstance(_ofertas, list) or not _ofertas:
        fallos.append("precios.html: Product sin `offers`")
    else:
        _vistos = set()
        for _o in _ofertas:
            _nombre = _o.get("name") or "sin nombre"
            try:
                _precio = float(_o.get("price", ""))
            except (TypeError, ValueError):
                _precio = -1
            _vistos.add(str(_o.get("price", "")).strip())
            if _precio <= 0:
                fallos.append(f"precios.html: oferta {_nombre!r} con price={_o.get('price')!r} — merchant listing exige price > 0; el plan Free no va en las ofertas del Product")
            if _o.get("availability") != "https://schema.org/InStock":
                fallos.append(f"precios.html: oferta {_nombre!r} sin availability InStock — Search Console lo marca como problema no critico de fragmentos de producto")
            if _o.get("itemCondition") != "https://schema.org/NewCondition":
                fallos.append(f"precios.html: oferta {_nombre!r} sin itemCondition NewCondition")
            if _o.get("url") != "https://miscuentasrd.com/precios":
                fallos.append(f"precios.html: oferta {_nombre!r} sin url a /precios")
        if _vistos != {"19", "49", "190", "490"}:
            fallos.append(f"precios.html: ofertas del Product con precios {sorted(_vistos)} — se esperan 19, 49, 190, 490 (planes de pago; Free fuera por price > 0)")

if paginas_con_precio == 0:
    fallos.append("ninguna pagina publica el precio: algo se borro de mas")

if fallos:
    print(f"✗ {len(fallos)} problema(s):")
    for f in fallos:
        print(f"   - {f}")
    sys.exit(1)

print(f"✓ precio coherente en las {paginas_con_precio} paginas que lo publican "
       f"({' · '.join(f'{k} {v}' for k, v in PRECIOS.items())})")
