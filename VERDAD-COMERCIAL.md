# Verdad comercial de MisCuentas

Fuente única de lo que cada plan cobra y permite. **Si esto y la web no coinciden, manda
esto** — y si esto y el código no coinciden, manda el código y hay que corregir este
archivo.

- **Verificado:** 1 de diciembre de 2026 (re-verificación parcial: precios, anual y conciliación)
- **Contra:** `Stiwall/Miscuentas-Contable-App`, rama `develop`, HEAD `4982762` (consultado el 1-dic-2026). La verificación original fue el 16-ago-2026 contra el commit `f716ac2`.
- **Ficheros leídos:** `lib/plans.js`, `lib/planPermissions.js`, `routes/reports.js`, `routes/polarCheckout.js`
- **Responsable de mantenerlo al día:** Starlin

Cada vez que se toque un precio, un límite o un permiso de plan en el código, se actualiza
este archivo en el mismo cambio. `scripts/verificar-precios.py` comprueba automáticamente
la parte de precios y moneda.

---

## Precios

| Plan | Precio | Moneda |
|---|---|---|
| Free | 0 | USD |
| Básico | 19 / mes | USD |
| Pro | 49 / mes | USD |
| Básico Anual | 190 / año | USD |
| Pro Anual | 490 / año | USD |

**Solo se cobra en dólares.** `lib/plans.js` conserva un campo `price` con 990 y 2490 en
pesos, pero **ningún camino de cobro lo usa**: el único checkout self-service es
`routes/polarCheckout.js`, que llama a `usdPriceFor()` y cobra en USD. El valor en pesos
solo alimenta el cálculo de MRR en `routes/cron.js:324` y una suma del panel admin.

> ⚠️ **Sin verificar:** si `cron.js:324` suma `price` en pesos mientras los clientes pagan
> en dólares, el MRR reportado está mal. Está el camino de código, falta la reproducción.

**Descuento por volumen** (`usdPriceFor`): se factura 1, 3 o 12 meses. A 12 meses se cobran
**10** (dos gratis): Básico Anual US$190, Pro Anual US$490. A 1 y 3 meses no hay descuento.

**Contratación:** registro en la app → `/upgrade` → Polar (checkout self-service con tarjeta).
No se contrata por WhatsApp. El +1 (829) 443-2019 es contacto/soporte, no vía de contratación.

---

## Límites por plan

De `lib/planPermissions.js`. `null` significa sin límite.

Actualizada el 17-dic-2026 (beneficios de planes, rama `feat/beneficios-planes-20261217`
de la app; rige cuando esa rama llegue a `main`).

| | Free | Trial (14 días) | Básico | Pro |
|---|---|---|---|---|
| Empresas | 1 | 1 | 1 | **10** |
| Usuarios (config `max_users`) | 2 | 3 | 2 | 5 |
| Facturas / mes | 30 | sin límite | 300 | sin límite |
| Clientes | 25 | sin límite | sin límite | sin límite |
| Proveedores | 15 | sin límite | sin límite | sin límite |
| Cotizaciones / mes | 15 | sin límite | sin límite | sin límite |
| Activos fijos | 10 | sin límite | 50 | sin límite |
| Asientos / mes | 50 | sin límite | sin límite | sin límite |
| Inventario | no | sí | **sí** | sí |
| Reportes avanzados | no | sí | **no** | sí |
| Conciliación bancaria | no | no | no | **sí** (desde 3668c28, 30-nov-2026) |
| Exportación CSV | sí | sí | sí | sí (desde cc931451) |
| Panel multiempresa | no | no | no | **sí** |
| Soporte | no | — | no | **sí** |

**Usuarios: no se anuncian.** `max_users` solo se consulta en `POST /api/user-roles`, que
exige `is_admin` global y crea empleados de la cuenta del admin. Anunciar "Hasta N usuarios"
sigue siendo vender algo que no existe.

**Contador invitado gratis (sí se anuncia, desde 18-dic-2026).** `max_contadores` en
`lib/planPermissions.js` de la app, en `main` desde 56148c0e: Free 1, Básico 1, Pro 3 (trial 3).
El dueño invita a su contador por correo (rol `contador_invitado`); entra con su cuenta, solo
lectura, reportes y exportación (606/607/IT-1), no toca facturas y se puede revocar. No cuenta
contra `max_users`. No confundir con el panel multiempresa Pro (hasta 10 empresas que lleva el contador).

**OCR de facturas de compra para el 606 (`ocr_gastos`): solo Pro y trial.** Foto de la factura,
la app lee RNC, NCF, fecha, monto e ITBIS y el usuario revisa antes de guardar. WhatsApp no se anuncia (sigue en staging).

Y Pro no es "empresas ilimitadas": son 10.

**Bot de Telegram en los 3 planes (19-dic-2026, Lote 2 Plan 100).** La tabla de
precios ya lo prometía en Free/Básico/Pro; el código de la app lo negaba en Free
(bot_access false y cálculo atado a suscripción/trial). La rama
lote2-primera-factura-20261219 de la app lo honra: Free incluido de verdad,
con test guardia (coherenciaComercial20261219) que fija lo publicado contra
PLAN_FEATURES. Sin cambio de cifras en esta landing; publicación de esta nota
pendiente del OK de Starlin.

### Qué es "reportes avanzados"

La línea que de verdad separa Básico de Pro, y que hoy **no se nombra en la web**. Tras
`requireFeature('reportes_avanzados')` en `routes/reports.js`:

- Estado de Resultados (`/api/income-statement`)
- Balanza de comprobación (`/api/trial-balance`)
- Libro mayor por cuenta (`/api/account-ledger`)
- Cierre mensual y cierre anual, con sus previsualizaciones e historial
- **Todas las exportaciones CSV**: cuentas, clientes, proveedores, CxC, CxP, diario, transacciones (~~solo Pro~~: en todos los planes desde cc931451, develop 17-dic-2026)

Es decir: **quien paga Básico no puede sacar un Estado de Resultados ni exportar nada.**

---

## Qué NO está cerrado por plan

Comprobado ruta por ruta en `routes/reports.js`: estas llevan solo `authMiddleware`, así que
funcionan **en todos los planes, Free incluido**.

- **Reportes DGII 606, 607 y 608.** Ningún plan tiene más DGII que otro. Decir "Todos los
  reportes DGII" como ventaja de Pro es falso.
- ~~Reconciliación bancaria~~: **ya no.** Desde 3668c28 (30-nov-2026, en `main`) las rutas
  `/api/conciliacion*` llevan `requireFeature('conciliacion')`: solo Pro con suscripción activa.
- Balance General (`/api/balance`)
- Flujo de caja (`/api/cashflow`)
- Estadísticas del dashboard, alertas y vencimientos

---

## Trial

- **14 días** al registrarse, con las funciones de una empresa: todo salvo el panel multiempresa (1 empresa, sin límites de volumen). No se anuncian usuarios: el cliente no puede invitar a nadie.
- Al acabar **no se corta el acceso: se cae a Free** con sus límites.
- Si alguien paga durante el trial, manda el plan pagado desde ese momento.
- Red de seguridad en el código: si `trial_ends_at` quedó vacío, se calcula desde
  `created_at`. Existe porque hubo caminos de registro que no lo guardaban.

---

## Discrepancias con la web — corregidas el 16-ago-2026

1. **"Reconciliación bancaria" figuraba como función de Pro** sin estar cerrada en el
   código. Se **quitó de la lista de Pro**, no se cerró por plan: cerrarla habría quitado
   a los usuarios Free y Básico actuales una función que ya usan, y eso es una regresión
   para clientes reales. Si algún día se quiere cerrar, es decisión de producto y toca
   avisar antes a quien la esté usando.
2. **Pro decía "Todos los reportes DGII"** frente al "606, 607, 608" de Básico, como si
   trajera más. Sustituido por el diferenciador real: Estado de Resultados, cierres y
   exportar a CSV.
3. **Básico no avisaba de que no lleva Estado de Resultados ni exportaciones.** Ahora
   aparece explícito en su lista, marcado como no incluido.
4. **Free no mencionaba que genera 606/607/608.** Añadido.

`scripts/verificar-precios.py` prohíbe ya las cadenas "Todos los reportes DGII" y
"Reconciliación bancaria" para que no vuelvan a colarse.

5. **"Conciliación bancaria" reapareció como función de Pro** (commit `6efd736`, 29-nov-2026)
   en `index.html` y `precios.html`, pese a estar prohibida desde el 16-ago-2026. Se quitó de
   nuevo el 1-dic-2026. El script prohibía "Reconciliación bancaria" (con "Re", como se
   escribía en agosto) pero la web dice "Conciliación bancaria": por eso no saltó. Desde el
   1-dic-2026 el script prohíbe **las dos** grafías. También prohíbe afirmar una fecha e-CF
   distinta de "primer trimestre de 2027, sin fecha definida" y valida los precios anuales
   (US$190/US$490) y `llms.txt` (sin `RD$` ni `/bin/bash`).
