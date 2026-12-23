# Práctica 4 (difícil): el reductor del intermediario inglés

**Datos de demo.** Todas las empresas, productos y documentos son ficticios.

Tiempo: unos 90–120 minutos (se puede hacer en dos sesiones: pasos 1–4 y 5–9). Archivos:
`data/practice/04-gearbox/`. Soluciones: `soluciones-04-reductor.md`.

---

## Qué se hace en este puesto (lo que aprendes hoy)

Este es el tipo de caso que hace que una empresa contrate a un analista:

- **Un intermediario** (trader) vende algo que no fabrica. Su país no dice nada del origen,
  pero los ERP lo copian a menudo (ya lo viste en la práctica 1).
- **Un grupo con varias plantas.** La matriz está en Italia, pero la pieza se hace en su
  planta de Rumanía. La matriz firma "Italia" por costumbre; la cámara de comercio rumana
  certifica "Rumanía". Dos papeles oficiales que no coinciden.
- **Dos preguntas distintas sobre el origen.** El **origen no preferencial** responde a
  "¿dónde se hizo?" (estadísticas, aranceles normales, "Made in"). El **origen preferencial**
  responde a "¿tiene derecho a un arancel rebajado por un acuerdo comercial?". Un papel puede
  decir "origen preferencial UE" y otro "origen Rumanía", y **no se contradicen**: responden
  a preguntas diferentes. OriginIQ no los mezcla.
- **Fechas ambiguas.** `04/05/2026` es 4 de mayo en Europa y 5 de abril en EE. UU.
- **Una empresa que no está en tus datos.**

## La historia

Compras un **reductor de engranajes** (`PX-8001`) a **Harwick Trading Ltd** (`P-401`), un
intermediario de Ipswich (Reino Unido). Lo fabrica el grupo italiano **Officine Meccaniche
Orsolini** (`P-402`). Tu ERP dice **GB**.

## Los archivos

| Carpeta / archivo | Qué es en la vida real |
|---|---|
| `suppliers_gearbox.csv` | Exportación de proveedores (4 filas) |
| `products_gearbox.xlsx` | Exportación de productos (5 filas) |
| `documents/gearbox_invoice.pdf` | Factura de Harwick, con una declaración de origen preferencial |
| `documents/gearbox_declaration.pdf` | Declaración de origen de Orsolini |
| `documents/gearbox_certificate.pdf` | Certificado de origen de una cámara de comercio rumana |
| `arrive-later/…` | **No lo abras todavía.** |

Copia la carpeta `04-gearbox` a tu escritorio y trabaja con la copia.

---

## Paso 1 — Importar

1. **Proveedores** → `suppliers_gearbox.csv`. Valida. Un país escrito como "UK" se acepta;
   otro escrito como "England" no. ¿Por qué uno sí y otro no?
2. **Productos** → `products_gearbox.xlsx`. Valida. Un producto tiene como origen **"EU"**.
   ¿Por qué OriginIQ lo rechaza? (Pista: ¿"la UE" es un país donde se fabrica algo?)
3. Guarda las filas válidas de los dos.

---

## Paso 2 — Documentos y caso

1. **Documentos**: sube los tres PDF de `documents/`.
2. Lee cada uno con calma y **confirma solo los campos de los que estés seguro**. En el
   certificado hay una fecha con confianza baja: **no la confirmes todavía**.
3. Responde antes de analizar:
   - ¿Quién **fabrica** según cada documento? ¿Cuántas empresas distintas salen?
   - ¿Qué **país de origen** dice cada documento? ¿La factura habla del mismo tipo de origen
     que los otros dos?
   - ¿El número de pieza del certificado es el tuyo?
4. **Casos** → **Nuevo caso**: `Practice 4: RH90 gearbox via Harwick`, proveedor `P-401`,
   producto `PX-8001`. Adjunta los tres. **Analizar caso**.

---

## Paso 3 — Cinco alertas

1. Pestaña **Alertas**: ¿cuántas hay? Ordénalas tú de más a menos importante y escribe una
   línea por cada una.
2. Pestaña **Quién dice qué**: busca la línea del origen **preferencial** (UE, con su
   acuerdo). ¿Por qué no entra en la alerta de orígenes contradictorios?
3. Pestaña **Nombres y campos**:
   - Confirma a Harwick (`P-401`) y Orsolini (`P-402`).
   - Hay una empresa **sin coincidencia**. ¿Cuál? ¿Qué harías con ella en la vida real?
   - OriginIQ sugiere que el número `RH90-20` del certificado es tu producto `PX-8001`.
     ¿Puedes **demostrarlo** hoy con los papeles? Si no, **déjalo por revisar**.

---

## Paso 4 — La fecha y el correo

1. Abre la alerta de la **fecha**. ¿Qué dos fechas podría ser? El certificado lo emite una
   cámara de **Rumanía**. ¿Qué orden usan allí? Si estás de acuerdo con la lectura,
   **confírmala**. **Analizar caso**: ¿qué alerta desaparece?
2. Las otras cuatro no las puedes resolver con lo que tienes. Pulsa **Falta información** en
   cada una, con una nota.
3. **Control de documentos** → **Pedir a proveedores**: el correo va a **Harwick**, no a
   Orsolini. ¿Por qué? ¿Qué hará Harwick con tus preguntas?
4. Mira **Hoy**: ¿qué dice del caso? ¿Por qué no dice todavía "esperando respuesta"?

---

## Paso 5 — Llega la declaración corregida

1. Sube y adjunta `arrive-later/gearbox_declaration_r1.pdf`. Léela entera, sobre todo las
   frases en cursiva del final. Confirma sus campos.
2. Dice que **sustituye** a la anterior. Quita `gearbox_declaration.pdf` del caso
   (**Quitar**; no se borra).
3. Ahora sí puedes demostrar que `RH90-20` es tu `PX-8001`: en **Nombres y campos**
   confirma esa coincidencia (y la de Orsolini en el documento nuevo).
4. **Analizar caso**. ¿Qué alerta se resolvió? ¿Cuál se **reabrió** y por qué?

---

## Paso 6 — Corregir el ERP

1. En **tu copia** de `products_gearbox.xlsx`:
   - `PX-8001`: el origen que ahora dicen **todos** los papeles no preferenciales.
   - `PX-8005`: borra "EU". El origen se queda vacío hasta que tengas papeles.
   - `PX-8002` (el motor, también de Harwick): ¿lo cambias? Recuerda la práctica 3.
2. Importa, revisa los cambios, guarda. **Analizar caso**.

---

## Paso 7 — Las dos alertas que quedan

Quedan dos alertas que **no son errores**: son cosas que tenían que estar explicadas, y
ahora lo están.

1. **Fabricante**: dos empresas fabricantes. ¿Qué frase de la declaración corregida lo
   explica? **Aceptar** con una nota que cite el documento.
2. **Número de pieza**: el número sigue sin ser el tuyo, pero ya está explicado. **Aceptar**.
3. Mira **Hoy**: ¿qué toca ahora?

---

## Paso 8 — Conclusión e informe

1. **Conclusión**: país `RO`, **no preferencial**. Elige como pruebas el origen de la
   declaración corregida y el del certificado. En la nota, deja escrito que el **origen
   preferencial UE** de la factura es **otra pregunta** que debe revisar el agente de aduanas
   (¿puede un intermediario británico emitir esa declaración para mercancía de la UE?).
2. **Abrir informe**. Léelo como lo leería tu jefe. ¿Se entiende la historia en un minuto?

---

## Paso 9 — Cierre (en voz alta)

1. "Explícame la diferencia entre origen preferencial y no preferencial con este caso."
2. "Dos documentos oficiales dicen países distintos. ¿Qué haces?"
3. "¿Por qué no confirmaste el número de pieza el primer día?"
4. "¿Qué cambió en tus datos maestros y qué dejaste igual, y por qué?"
5. "Si tu jefe te pregunta '¿entonces el reductor es rumano?', ¿qué le contestas?"
