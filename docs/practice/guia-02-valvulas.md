# Práctica 2 (fácil): la declaración que caducó en diciembre

**Datos de demo.** Todas las empresas, productos y documentos son ficticios.

Tiempo: unos 45–60 minutos. Archivos: `data/practice/02-valves/`. Soluciones:
`soluciones-02-valvulas.md` (no las mires hasta terminar cada paso).

Cómo trabajamos: igual que en la práctica 1. Haces un paso, me escribes "hecho paso N" y lo
que viste; yo lo compruebo en la base de datos y te explico qué está bien y por qué.

---

## Qué se hace en este puesto (lo que aprendes hoy)

Muchos proveedores de la UE no mandan un certificado con cada envío. Mandan **una
declaración a largo plazo**: un papel que dice "todo lo que te vendamos de este producto
entre el 1 de enero y el 31 de diciembre es originario de tal país". Es cómodo, pero tiene
una trampa: **caduca**. Diciembre y enero son la "temporada de renovaciones" en los
departamentos de compras y aduanas, y una parte real del trabajo del analista es perseguir
esas renovaciones.

Lo que cuenta en una auditoría no es si el papel vale hoy, sino si **cubría la fecha de
cada envío**. Un envío sin declaración que lo cubra es un envío sin prueba de origen.

## La historia

Compras **electroválvulas** (`PX-6001`) directamente al fabricante **Brandt Pneumatik GmbH**
(`P-201`, Stuttgart, Alemania). Es el caso fácil: el proveedor es el fabricante, todo dice
Alemania y nadie se ha equivocado en el ERP. El problema es solo de **fechas**.

## Los archivos

| Carpeta / archivo | Qué es en la vida real |
|---|---|
| `suppliers_valves.csv` | Exportación de proveedores del ERP (3 filas) |
| `products_valves.xlsx` | Exportación de productos del ERP (4 filas) |
| `documents/valves_declaration_2025.pdf` | Declaración a largo plazo de 2025 |
| `documents/valves_invoice_2025-11.pdf` | Factura de noviembre de 2025 |
| `documents/valves_invoice_2026-01.pdf` | Factura de enero de 2026 |
| `arrive-later/…` | **No los abras todavía.** Llegan después; te diré cuándo. |

Copia la carpeta `02-valves` a tu escritorio y trabaja con la copia.

---

## Paso 1 — Importar proveedores y productos

1. **Importar datos** → **Proveedores** → `suppliers_valves.csv`. Valida.
2. Lee el aviso. Un proveedor tiene como rol **"OEM"**. ¿Qué significa OEM en compras? ¿Por
   qué OriginIQ no lo convierte solo en "fabricante"?
3. Guarda. Luego **Productos** → `products_valves.xlsx`. Valida y lee el aviso del código
   GTIN. Guarda.

**Piensa:** un GTIN con el dígito de control mal casi siempre es un error al teclear. ¿Por
qué es un aviso y no un error que bloquee la fila?

---

## Paso 2 — Subir los tres documentos y crear el caso

1. **Documentos**: sube los tres PDF de `documents/`.
2. Abre la declaración. Busca **Válida desde** y **Válida hasta**. Apunta las fechas.
3. Abre las dos facturas. Apunta la **fecha** de cada una.
4. En cada documento, compara cada campo con el PDF y pulsa **Confirmar** si está bien. Es
   lento a propósito: OriginIQ no trata como hecho nada que una persona no haya mirado. En
   la vida real, leer bien los papeles es la mitad del trabajo.
5. **Casos** → **Nuevo caso**: título `Practice 2: solenoid valve from Brandt`, proveedor
   `P-201`, producto `PX-6001`. Adjunta los tres PDF.

**Antes de analizar, predice:** con las fechas que has apuntado, ¿qué envío está cubierto
por la declaración y cuál no?

---

## Paso 3 — Analizar

1. Pulsa **Analizar caso**.
2. Pestaña **Nombres y campos**: OriginIQ sugiere que "Brandt Pneumatik GmbH" de los PDF es
   tu proveedor `P-201`. Compruébalo y **confírmalo**.
3. ¿Cuántas alertas hay? Abre la que salga. Lee *Por qué se activó* y *Valores que usó la
   regla*. ¿Qué fecha de factura aparece? ¿Por qué **no** aparece la de noviembre?
4. Mira **Quién dice qué**: todos dicen Alemania. ¿Por qué entonces no hay ninguna alerta de
   origen?

---

## Paso 4 — Pedir la renovación

1. En la alerta, pulsa **Falta información** y escribe una nota que se entienda en seis
   meses (qué falta y a quién se lo pediste).
2. Ve a **Control de documentos**. En **Pedir a proveedores** busca el borrador para Brandt.
   ¿Aparece la línea de tu alerta? Léelo y pulsa **Copiar correo** (no se envía nada).
3. Vuelve a **Hoy**. ¿En qué grupo aparece ahora tu caso?

---

## Paso 5 — Mientras esperas, llega otro envío

En la vida real el proveedor tarda, y los camiones siguen llegando.

1. Sube y adjunta al caso `arrive-later/valves_invoice_2026-03.pdf` (factura de marzo).
   Confirma sus campos, como antes.
2. Pulsa **Analizar caso**. Abre la alerta.

**Qué debería pasar:** la alerta vuelve a **sin revisar** y dice "Reabierta por el sistema".
¿Por qué? Tú decidiste sobre **un** envío sin cubrir; ahora hay **dos**. Tu decisión ya no
describe los hechos actuales, así que OriginIQ te la vuelve a pedir. Decide otra vez
(**Falta información**) con una nota que mencione los dos envíos.

**Pregunta de entrevista:** "¿Qué pasa con una decisión humana si cambian los datos?"

---

## Paso 6 — El proveedor contesta

1. Sube y adjunta `arrive-later/valves_declaration_2026.pdf`. Ábrelo antes: las fechas están
   escritas al estilo alemán (`31.12.2026`). ¿Cómo las leyó OriginIQ? ¿Con qué confianza?
   Confirma sus campos.
2. **Analizar caso**.
3. La alerta de fechas sin cubrir desaparece… pero queda **una** alerta sobre la declaración
   de 2025, ahora por otro motivo. Léela.

**Qué decides:** ¿quitas la declaración de 2025 del caso? **No.** Sigue siendo la prueba de
origen del envío de noviembre de 2025. Si la quitas, ese envío se queda sin prueba. Pulsa
**Aceptar** con una nota del tipo "sustituida por BP-LTD-2026-0042; se conserva para el envío
de 2025".

---

## Paso 7 — Control de documentos

1. **Control de documentos** → **Añadir un documento que necesitas**: proveedor `P-201`,
   producto `PX-6001`, **Declaración de origen**.
2. ¿Qué estado sale y cuántos días quedan? ¿Qué tendrás que hacer en las próximas semanas?

(Haz esta práctica en diciembre de 2026: después del 31 de diciembre la declaración de 2026
también estaría caducada y saldría otra alerta.)

---

## Paso 8 — Cierre (en voz alta)

1. "Explícame la diferencia entre una declaración que **vale hoy** y una que **cubre un
   envío**."
2. "¿Por qué tu sistema reabrió una decisión que ya estaba tomada?"
3. "¿Por qué no borraste la declaración vieja?"
