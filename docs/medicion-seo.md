# Medición SEO: de la búsqueda a la primera factura

Complementa `MEDICION-FUNNEL.md` (qué eventos debe medir la landing). Este documento dice qué se
puede leer hoy en cada eslabón de la cadena y qué todavía no. Última revisión: 21-dic-2026.

## La cadena

`impresiones (GSC)` → `clics (GSC)` → `clic en CTA de la landing` → `registro en la app` → `primera factura`

Un eslabón no se da por medido hasta que se puede leer con un comando. Los marcados «bloqueado» no
se estiman: se dejan sin cifra.

## Cifras de partida (medidas por stick, 21-dic-2026)

| Dato | Valor | Fuente y ventana |
|---|---|---|
| Impresiones | 14.995 (+62,5 %) | Search Console, 28 días, 2026-11-21 a 2026-12-18 |
| Clics | 46 (+9,5 %) | igual |
| CTR | 0,31 % | igual |
| Posición media | 8,90 | igual |
| Consultas | 339 | igual |
| URLs indexadas | 36 de 36 | igual |
| Página con más impresiones | `/blog/que-es-el-ncf-republica-dominicana`: 8.000 impresiones, CTR 0,05 %, posición 8,2 | igual |
| Home | 380 impresiones, posición 17, CTR 2,89 % | igual |
| Embudo de la app (65 elegibles) | 10 con primera factura (15 %), 1 cobro | producción, agregados, medidos por stick el 21-dic-2026 |

Antes de este cambio, los 136 enlaces de la landing hacia la app no llevaban UTM.

## Cómo se lee cada eslabón

1. **Impresiones y clics (listo).** `python3 /root/projects/miscuentas-seo/gsc_oportunidades.py --dry-run`
   consulta Search Console y muestra el informe sin tocar la base ni Telegram. Sin `--dry-run`
   guarda en `gsc.db` y manda el resumen al tema `negocio`.
2. **Clic en el CTA (parcial).** Cada enlace de registro lleva ahora
   `?registro=1&utm_source=landing&utm_medium=cta&utm_campaign=<página>`, donde `<página>` es
   `home`, `precios`, `contadores`, `ecf`, `blog` o `blog-<slug del artículo>`. La landing envía
   `cta_register_click` a GA4 (`G-FD6BFT38R9`), pero ese evento no lleva el UTM como campo propio.
   Sin verificar si GA4 registra la URL de destino por la medición mejorada.
3. **Registro con origen (bloqueado hasta que la app lo guarde).** La landing ya manda el UTM en
   la URL. En la rama de la app que se revisó para este documento no hay lectura ni columna de
   `utm_*`; el encargo hermano de la app (columnas `registro_utm_*`) lo cubre, hoy solo en rama y
   staging. Hasta que llegue a producción, cualquier cifra de «registros por artículo» sería
   inventada.
4. **Primera factura (listo, sin origen).** El endpoint admin `GET /api/admin/primera-factura`
   (en `routes/admin.js` de la app) devuelve `embudo.registrados`, `con_factura`, `con_compra` y la
   mediana de minutos hasta la primera factura. El desglose por `utm_source`/`utm_campaign`
   depende del punto 3.

## Bloqueo: GA4 no se puede leer por programa

La API de administración de GA4 está deshabilitada en el proyecto de Google de la cuenta de
servicio que usa Search Console. Por eso las visitas de GA4 no se pueden leer desde aquí y este
documento no da ninguna cifra de visitas. Para desbloquearlo hace falta que Starlin habilite la API
en ese proyecto de Google Cloud y dé acceso de lectura a la cuenta de servicio en la propiedad GA4.

## Mantenimiento

- `python3 scripts/actualizar-sitemap.py` pone en `sitemap.xml` el `lastmod` de cada URL a partir
  del último commit de su archivo. Se corre después de commitear cambios de contenido, y con
  `--check` solo comprueba.
- El `utm_campaign` sale del nombre del archivo. Si se renombra una página, cambia la campaña y se
  parte la serie histórica.
