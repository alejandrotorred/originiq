# Práctica: tú eres el analista

**Datos de demo.** Todas las empresas, productos y documentos de esta práctica son ficticios.

Objetivo: hacer un caso completo con tus propias manos, de la hoja de cálculo al informe,
y poder explicarlo en una entrevista. Tiempo: unos 60–90 minutos.

Cómo trabajamos: haces un paso, me escribes "hecho paso N" (y lo que viste), yo compruebo
el resultado en la base de datos y en las pantallas, te corrijo si hace falta y te explico
el porqué. No mires `soluciones.md` hasta terminar cada paso.

---

## La historia

Trabajas en compras/cumplimiento en *Demo Buyer Industrial Ltd*. Compras una **manguera
hidráulica** (producto `PX-5001`) a **Altamira Fluid Systems** (`P-101`), un
**distribuidor** de Oporto, Portugal. Altamira no la fabrica: la compra a una fábrica.

Un cliente te pregunta: *"¿De qué país es originaria esta manguera?"*. Tu ERP dice una
cosa; los papeles del proveedor dicen otra. Tu trabajo **no es decidir el origen legal**
(eso lo hace una persona experta con base legal); tu trabajo es **reunir las pruebas,
encontrar las contradicciones y dejar todo trazado** para que esa decisión sea fácil y
defendible.

## Los archivos (en `data/practice/`)

| Archivo | Qué es en la vida real | Qué hay dentro |
|---|---|---|
| `practice_suppliers.csv` | Exportación de proveedores del ERP | 7 filas, algunas con errores |
| `practice_products.xlsx` | Exportación de productos del ERP | 6 filas; la columna *Country of origin* es lo que el ERP tiene apuntado |
| `documents/practice_invoice.pdf` | Factura comercial de Altamira | Quién vende, desde dónde se envía, país de origen |
| `documents/practice_declaration.pdf` | Declaración de origen del proveedor | Quién fabrica, dónde está la planta, hasta cuándo vale |
| `documents/practice_certificate.pdf` | Certificado de origen de una cámara de comercio | Lo que certifica un tercero sobre el origen |

**Antes de empezar:** copia la carpeta `data/practice/` a tu escritorio (por ejemplo
`Escritorio\practica`) y trabaja siempre con esa copia. Así los originales quedan intactos.

## Paso 0 — Preparar

1. Pídeme que arranque la app (o arráncala tú: backend en el puerto 8000 y frontend en el 3000).
2. Abre `http://localhost:3000` y pulsa **ES** arriba a la derecha.
3. Mira la pantalla **Hoy**: ya hay tres casos de demo. Los nuestros se añadirán al lado.

---

## Paso 1 — Importar los proveedores

**Dónde:** menú **Importar datos**.

1. En *¿Qué contiene el archivo?* elige **Proveedores** y sube `practice_suppliers.csv`.
2. Mira la tabla *Revisa qué columna va a cada campo*. Fíjate en que OriginIQ ha adivinado
   cada columna. Pulsa **Validar todas las filas**.
3. Lee el resultado: cuántas filas válidas, cuántas con errores, cuántos avisos, y la tabla
   *Problemas y avisos* (cada problema con su fila).

**Qué decides:** ¿guardas ya las filas válidas o esperas a tenerlo todo limpio? En la vida
real se guardan las válidas: los errores no bloquean al resto. Pulsa **Guardar … filas nuevas**.

4. Pulsa **Descargar archivo corregido**. Ábrelo en Excel.
   - Amarillo: lo que OriginIQ ya arregló solo (por ejemplo, "Portugal" → `PT`).
   - Rojo: errores que tienes que arreglar tú. Pasa el ratón por encima de la celda para
     leer la nota.
   - Mira también la hoja **OriginIQ** del final.
5. Arregla las tres filas rojas en Excel, como lo haría un analista:
   - Una fila repite el código de otro proveedor. ¿Es otra empresa o la misma escrita de
     otra forma? Decide y actúa (pista: compara los nombres).
   - A un proveedor le falta la razón social. Inventa una (es ficticio), por ejemplo
     `Ferrantelli Valvole S.p.A.`
   - Un país está mal escrito. Pon el código correcto de dos letras.
6. Guarda el archivo corregido y súbelo otra vez en **Importar datos** → **Proveedores**.
   Valida. Mira los contadores *Filas nuevas* / *Filas sin cambios*.

**Antes de seguir, contesta (por escrito, dos líneas):** ¿por qué una celda vacía en el
Excel nunca borra un dato guardado? ¿Qué problema evita eso?

---

## Paso 2 — Importar los productos

1. **Importar datos** → **Productos** → sube `practice_products.xlsx`.
2. Fíjate: la cabecera real no está en la fila 1 (hay un título encima). OriginIQ la encuentra.
3. Valida y lee los problemas.
4. **Mira la columna "País de origen (según tus registros)" de `PX-5001`.** Apunta qué dice.
   Todavía no tienes motivos para dudar de ella.
5. Guarda las filas válidas. **No arregles todavía el Excel de productos**: volverás a él
   en el paso 6, cuando tengas más información.

**Piensa:** un producto tiene un proveedor (`P-140`) que no existe. OriginIQ lo importa
igualmente, sin enlace. ¿Por qué es mejor un aviso que un error aquí? ¿A quién preguntarías
en la vida real?

---

## Paso 3 — Subir los documentos

**Dónde:** menú **Documentos**.

1. Sube los tres PDF de `documents/`, uno a uno (deja *Detectar por el título*).
2. Abre cada uno. Para cada campo mira: el **texto en el documento**, cómo se **leyó**, la
   **confianza** y el motivo. Pulsa un campo para ver dónde está resaltado en la página.
3. En la declaración hay un campo que **no se entendió** (confianza baja). Encuéntralo.
   **No lo corrijas todavía.**

**Pregunta para ti:** la confianza no es una probabilidad. ¿Qué significa entonces 0,95,
0,90 o 0,40? (Está explicado al pasar el ratón / en el motivo de cada campo.)

---

## Paso 4 — Crear el caso y analizarlo

**Dónde:** menú **Casos**.

1. En **Nuevo caso**: título `Practice: hydraulic hose from Altamira` (en inglés: lo verá cualquiera que abra la app), proveedor
   `P-101` (Altamira), producto `PX-5001`. Pulsa **Crear caso**.
2. Dentro del caso, en **Adjuntar un documento**, adjunta los tres PDF.
3. Pulsa **Analizar caso**.
4. Recorre la página de arriba abajo y apunta:
   - **Coincidencias con tus registros:** ¿qué nombres de los documentos se han emparejado
     con qué proveedores? ¿Por qué están *Por revisar* y no confirmadas solas?
     Confírmalas si estás de acuerdo.
   - **Sin coincidencia:** ¿qué se quedó sin emparejar?
   - **Mapa de origen:** quién dice qué país. Hay al menos cinco fuentes; escribe una línea
     por cada una (fuente → país).
   - **Alertas:** ¿cuántas hay y de qué reglas? Abre cada una y lee *Por qué se activó*,
     *Valores que usó la regla* y *Pruebas* (pulsa **abrir** en una prueba: te lleva al
     documento con el texto resaltado).

**Antes de seguir, contesta con tus palabras:** según las pruebas, ¿por qué el ERP dice el
país que dice? ¿Qué error humano típico explica esa alerta?

---

## Paso 5 — Revisar el campo que no se entendió

1. En el caso, en **Campos para revisar primero**, pulsa **revisar** (o abre la declaración
   desde **Documentos**).
2. Pulsa **Corregir** en ese campo y escribe el país tal como lo entiendes (en inglés o con
   su código de dos letras). **Guardar**.
3. Vuelve al caso y pulsa **Analizar caso** otra vez. Mira el mensaje: cuántas alertas
   nuevas y cuántas resueltas. Abre **Resueltas** al final de las alertas.

**Experimento mental (no lo hagas):** si en vez del país correcto hubieras escrito
"Portugal", ¿qué alerta nueva saldría y por qué? Esto enseña que **la corrección humana
también es una prueba**: queda guardada con tu nombre y la lectura original.

---

## Paso 6 — Volver al Excel (el viaje de ida y vuelta)

Ahora sabes algo que el ERP no sabía. Arréglalo en la fuente.

1. Abre **tu copia** de `practice_products.xlsx` en Excel y cambia:
   - `PX-5001`, columna *Country of origin*: pon el país que dicen los papeles (código de
     dos letras).
   - Las dos filas que tenían error en el paso 2 (mira tus notas o descarga el archivo
     corregido de esa importación). Inventa valores razonables: un código HS de 6 dígitos
     para la funda y una relación válida para la abrazadera.
2. Guarda y sube el archivo en **Importar datos** → **Productos**. Valida.
3. Lee la tabla **Qué cambia en tus datos guardados**: ¿qué código, qué campo, antes →
   después? Comprueba los contadores (nuevas / con cambios / sin cambios).
4. Guarda. Vuelve al caso y pulsa **Analizar caso**.

**Qué debería pasar:** una alerta más se resuelve. ¿Cuál, y por qué ya no se activa?

---

## Paso 7 — Decidir la alerta que queda

Queda una alerta sobre un **número de pieza** que no es el tuyo.

1. Ábrela. Mira el documento: ¿quién emite ese papel? ¿De quién es ese número de pieza?
2. Tienes tres botones: **Aceptar**, **Descartar** (exige nota), **Falta información**.
3. Decide y escribe una nota corta que otra persona entienda dentro de seis meses.

**Pista:** ¿puedes demostrar con los papeles que `KH-2SN-08-0800` y `PX-HA12-800` son la
misma pieza? Si no puedes, ¿qué le pedirías al proveedor?

---

## Paso 8 — Resumen e informe

1. En el caso, en **Resumen del caso**, pulsa **Escribir resumen**. Fíjate en que cada frase
   cita pruebas (EV, FL, RS) y en el aviso final.
2. Pulsa **Abrir informe**. Léelo como si fueras el cliente que hizo la pregunta.

**Comprueba:** ¿el informe dice en algún sitio "el origen es X"? (No debería: OriginIQ
nunca decide el origen legal. Muestra pruebas, contradicciones y decisiones humanas.)

---

## Paso 9 — Control de documentos y correo al proveedor

**Dónde:** menú **Control de documentos**.

1. En **Añadir un documento que necesitas**, añade dos:
   - Proveedor `P-101`, producto `PX-5001`, documento **Declaración de origen**.
   - Proveedor `P-101`, producto `PX-5002`, documento **Certificado de origen**.
2. Mira el estado de cada uno y los días que quedan. ¿Por qué uno sale como *vence pronto*
   y el otro como *falta*? (El número de días depende del día en que hagas la práctica.)
3. En **Pedir a proveedores** aparece un borrador de correo para Altamira. Léelo. Pulsa
   **Copiar correo** (no se envía nada: OriginIQ nunca envía correos).
4. Si quieres, pulsa **Ya lo envié: marcar como pedido** y mira qué cambia.

---

## Paso 10 — Cierre

1. Vuelve a **Hoy**. ¿Qué te dice ahora de tu caso de práctica?
2. Prepara en voz alta las respuestas a estas preguntas de entrevista (te las corrijo):
   1. "Explícame el flujo completo de tu herramienta en dos minutos."
   2. "¿Por qué tu sistema no decide el país de origen?"
   3. "¿Qué pasa si el lector de PDF se equivoca?"
   4. "¿Cómo sabes de dónde sale cada alerta?"
   5. "¿Qué harías con un proveedor que no contesta?"

## Limpiar al terminar

En **Hoy**, **Restablecer datos de demo** borra todo lo de la práctica (y también tus
decisiones sobre los casos de demo) y vuelve a cargar los tres casos preparados. El
registro de auditoría se conserva. Hazlo solo cuando hayamos revisado juntos el resultado.
