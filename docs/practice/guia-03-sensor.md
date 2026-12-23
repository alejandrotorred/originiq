# Práctica 3 (media): la fábrica se mudó de China a Vietnam

**Datos de demo.** Todas las empresas, productos y documentos son ficticios.

Tiempo: unos 60–90 minutos. Archivos: `data/practice/03-sensor/`. Soluciones:
`soluciones-03-sensor.md`. Mismo formato: "hecho paso N", yo compruebo y te explico.

---

## Qué se hace en este puesto (lo que aprendes hoy)

Desde que subieron los aranceles a productos chinos, muchas fábricas han trasladado
producción a Vietnam, Tailandia o México. Para el analista eso trae dos trabajos:

1. **Actualizar los datos.** El ERP se rellenó hace años y nadie lo cambia solo. Si dice
   "China" y los papeles dicen "Vietnam", alguien tiene que comprobarlo y corregirlo.
2. **Comprobar que el cambio es real.** El origen (no preferencial) no es "desde dónde se
   envía", sino, en general, **dónde ocurre la última transformación sustancial**. Si en
   Vietnam solo se pone una etiqueta y se empaqueta, el producto sigue siendo chino, y
   declararlo vietnamita sería un problema grave con la aduana. Para saberlo se mira la
   **lista de materiales (BOM)** y **qué se hace en la planta**.

Tu trabajo no es dar la respuesta legal: es reunir esas pruebas y dejar claro qué falta.

## La historia

Compras un **sensor inductivo M18** (`PX-7001`) a **Kestrel Sensortech** (`P-301`), una
empresa de Taiwán. Hasta 2026 lo fabricaba en Shenzhen (China). Tu ERP dice **CN**. Los
papeles nuevos dicen **Vietnam**.

## Los archivos

| Carpeta / archivo | Qué es en la vida real |
|---|---|
| `suppliers_sensor.csv` | Exportación de proveedores (4 filas) |
| `products_sensor.xlsx` | Exportación de productos (5 filas) |
| `documents/sensor_invoice.pdf` | Factura de octubre de 2026 |
| `documents/sensor_declaration.pdf` | Declaración de origen del proveedor |
| `documents/sensor_bom_r3.pdf` | Lista de materiales, revisión 3 |
| `arrive-later/…` | **No los abras todavía.** La respuesta del proveedor. |

Copia la carpeta `03-sensor` a tu escritorio y trabaja con la copia.

---

## Paso 1 — Importar

1. **Proveedores** → `suppliers_sensor.csv`. Valida. Hay un error y dos avisos. ¿Cuál impide
   guardar la fila y cuál no?
2. Fíjate en la columna *Ships from* de Kestrel. ¿Qué dice? Apúntalo: volverás a ello.
3. Guarda. **Productos** → `products_sensor.xlsx`. Valida, lee los problemas y guarda.
4. Apunta el *País de origen (según tus registros)* de `PX-7001` y de `PX-7002`.

---

## Paso 2 — Documentos y caso

1. **Documentos**: sube los tres PDF de `documents/`. Revisa y **confirma** los campos de
   cada uno.
2. En la BOM, mira las líneas: ¿cuántos componentes vienen de China? ¿Hay alguna línea
   incompleta?
3. En la declaración, lee la frase en cursiva del final.
4. **Casos** → **Nuevo caso**: `Practice 3: M18 sensor from Kestrel`, proveedor `P-301`,
   producto `PX-7001`. Adjunta los tres PDF. **Analizar caso**.
5. **Nombres y campos**: revisa y confirma las coincidencias sugeridas.

---

## Paso 3 — Leer las alertas

Deberías ver tres. Para cada una escribe una línea: qué dice, y si es un **error en tus
datos**, **algo que falta** o **algo que hay que explicar**.

- Una dice que tu ERP tiene un origen que **ningún papel** respalda.
- Otra es sobre el **fabricante**. ¿Quién fabrica según la declaración? ¿Coincide con el
  nombre de tu proveedor? ¿Es raro en la vida real?
- Otra es sobre la **BOM**.

**Pregunta trampa:** ¿cambiarías ya el ERP a Vietnam? Piénsalo antes del paso 4.

---

## Paso 4 — Decidir mientras preguntas

1. Alerta del **ERP sin respaldo**: **Falta información**. No cambies el ERP todavía: los
   papeles dicen Vietnam, pero la BOM dice que casi todo viene de China. Antes de cambiar
   un dato que usa aduanas, quieres saber **qué se hace en Bac Ninh**.
2. Alerta de la **BOM**: **Falta información** (falta el origen de una línea).
3. Alerta del **fabricante**: ¿puedes explicarla con los papeles que tienes? Si sí,
   **Aceptar** con una nota que lo explique.
4. **Control de documentos** → **Pedir a proveedores**: lee el borrador para Kestrel. ¿Salen
   tus dos preguntas? Añade a mano, al copiarlo, lo que el borrador no pregunta (qué
   procesos se hacen en Vietnam).

---

## Paso 5 — Llega la respuesta

1. Sube y adjunta los dos PDF de `arrive-later/` y confirma sus campos.
2. La BOM revisión 4 **sustituye** a la revisión 3. En el caso, en la lista de documentos,
   pulsa **Quitar** en `sensor_bom_r3.pdf` (no se borra: sigue en **Documentos** y en el
   registro de auditoría).
3. **Analizar caso**. ¿Qué alerta se resolvió y con qué motivo?
4. Lee la **declaración del proceso de fabricación**. OriginIQ la guarda como tipo
   *otro*: no hay regla que la entienda. Eso es trabajo tuyo. Apunta:
   - qué pasos se hacen en Vietnam,
   - qué porcentaje del precio se añade en Vietnam.

**Piensa:** con esto, ¿parece una fábrica de verdad o solo un almacén que etiqueta?

---

## Paso 6 — Ahora sí, corregir el ERP

1. En **tu copia** de `products_sensor.xlsx`:
   - `PX-7001`: origen `VN`.
   - `PX-7005`: ponle un nombre (tenía error).
   - `PX-7002` (el sensor M12, el otro producto de Kestrel): **¿lo cambias también?**
     Decide y justifícalo antes de mirar las soluciones.
2. Importa, lee **Qué cambia en tus datos guardados**, guarda y **Analizar caso**.

---

## Paso 7 — Tu conclusión

En la pestaña **Conclusión** registras **tu** conclusión de analista (OriginIQ nunca la pone).

1. País `VN`, tipo **no preferencial**.
2. Elige como pruebas lo que dice la declaración (origen y planta).
3. En la **Nota** escribe en qué te basas y **qué queda pendiente** (por ejemplo, que el
   agente de aduanas confirme que esos procesos son la última transformación sustancial).

---

## Paso 8 — Cierre (en voz alta)

1. "¿Por qué no cambiaste el ERP en cuanto viste la factura de Vietnam?"
2. "¿Qué es una BOM y para qué la necesita un analista de origen?"
3. "¿Por qué no tocaste el producto M12?"
4. "¿Qué parte de este caso no puede hacer tu herramienta?"
