# Soluciones de la práctica

**No lo leas hasta terminar cada paso.** Datos de demo, todo ficticio.

Estas respuestas están comprobadas por un test automático
(`backend/tests/test_practice_case.py`): si el código cambia y una respuesta deja de ser
verdad, el test falla.

## Paso 1 — Proveedores

Resultado: **4 filas válidas, 3 con errores, 3 avisos.** Se guardan 4.

| Fila | Proveedor | Qué pasa | Tipo |
|---|---|---|---|
| 2 | P-101 Altamira | "Portugal" se lee como `PT` | Aviso |
| 4 | P-103 Brenhal | DUNS con 7 dígitos (deben ser 9) | Aviso |
| 5 | P-104 Vintermark | "Czechia" se lee como `CZ` | Aviso |
| 6 | P-101 otra vez | Mismo código que la fila 2 | Error |
| 7 | P-105 | Falta la razón social | Error |
| 8 | P-106 Lusoflex | "Portgal" no es un país | Error |

Arreglo correcto: la fila 6 es **la misma empresa** escrita sin coma ("Lda" vs "Lda."), así
que se **borra la fila** (no se le inventa un código nuevo: eso crearía un proveedor
duplicado). P-105 recibe un nombre. P-106 pasa a `PT`.

Al volver a subir el archivo corregido: **2 nuevas (P-105, P-106), 4 sin cambios, 0 errores.**

Por qué una celda vacía no borra: un Excel exportado a menudo tiene columnas vacías o
recortadas. Si vacío significara "borrar", un archivo incompleto destruiría datos buenos
sin que nadie se diera cuenta. Para borrar hay que hacerlo a propósito.

## Paso 2 — Productos

Resultado: **4 válidas, 2 con errores, 1 aviso.** Se guardan 4.

| Fila | Producto | Qué pasa | Tipo |
|---|---|---|---|
| 7 | PX-5004 funda | Código HS "pending" (deben ser 6–10 dígitos) | Error |
| 8 | PX-5005 junta | El proveedor P-140 no existe: se importa sin enlace | Aviso |
| 9 | PX-5006 abrazadera | Relación "provides" no vale (manufactures / sells / distributes) | Error |

`PX-5001` tiene apuntado **PT** como país de origen.

P-140 es un aviso y no un error porque el producto en sí es válido; solo falta el enlace.
Bloquearlo haría perder el producto por un problema de otro registro. En la vida real
preguntarías a compras quién es P-140 (quizá un proveedor nuevo aún sin dar de alta).

## Paso 3 — Documentos

- Los tres tipos se detectan por el título: Factura, Declaración de origen, Certificado de origen.
- Campo no entendido: **"Republic of Türkiye"** en la declaración, confianza **0,40**: la
  etiqueta se encontró pero el valor no está en la lista de países.
- Confianza: 0,95 = etiqueta encontrada y valor entendido; 0,90 = entendido con una
  suposición (país sacado de "Porto, Portugal", la última parte tras la coma); 0,70 =
  entendido pero podría significar otra cosa (fechas como 10/05/2024); 0,40 = no
  entendido, lo tiene que revisar una persona. Es una regla explicable, no una probabilidad.

## Paso 4 — Primer análisis

**Tres alertas: R003, R005, R009.**

| Regla | Qué dice | Por qué |
|---|---|---|
| R003 | El origen apuntado (PT) puede ser solo el país de la sede del proveedor | ERP origen = PT = sede de Altamira, y ninguna planta en PT lo respalda; los papeles dicen TR |
| R005 | El número de pieza KH-2SN-08-0800 no es uno de PX-5001 | El certificado usa el código de la fábrica, no el del distribuidor |
| R009 | Revisar "Republic of Türkiye" (origen declarado) | Confianza 0,40, por debajo del mínimo |

Coincidencias: "Altamira Fluid Systems, Lda." → P-101 y "Korsvik Hidrolik Sanayi A.S." →
P-102, por **mismo nombre tras limpiarlo**. Solo un identificador exacto se confirma solo;
un nombre puede coincidir por casualidad (dos empresas con nombres parecidos), así que
decide una persona. Sin coincidencia: el número de pieza KH-2SN-08-0800.

Mapa de origen:

| Fuente | Qué dice |
|---|---|
| Tus registros (proveedor P-101) | Sede: PT |
| Tus registros (producto PX-5001) | Origen: PT |
| Factura | Enviado desde PT; origen declarado TR |
| Declaración | Planta de fabricación TR (Gebze); origen no entendido (aún) |
| Certificado | Origen declarado TR; fabricante Korsvik |

La explicación: alguien en el ERP rellenó el "país de origen" con el **país del
proveedor** (Portugal), no con el país donde se **fabrica** (Turquía). Es la confusión más
típica con distribuidores y comercializadoras: quien te vende no es quien fabrica.

No sale R008 ("se envía desde un país distinto del origen") porque hay una **planta de
fabricación conocida** en TR: eso explica por qué se envía desde Portugal (el almacén del
distribuidor).

## Paso 5 — Corregir el campo

Corregir a "Turkey" o "TR". Al volver a analizar: **R009 resuelta**, quedan **R003 y R005**.

Experimento mental: con "Portugal" saldría **R002** (declaraciones de origen en
conflicto: TR en la factura y el certificado, PT en la declaración). Tu corrección pasa a
ser una prueba más, con tu nombre, y la lectura original se conserva.

## Paso 6 — Excel de ida y vuelta

Cambios: PX-5001 `PT` → `TR`; PX-5004 código HS, por ejemplo `3926.90`; PX-5006 relación
`manufactures`.

Al subirlo: **2 nuevas (PX-5004, PX-5006), 1 con cambios (PX-5001: país de origen PT →
TR), 3 sin cambios.**

Al volver a analizar: **R003 resuelta**, porque el origen apuntado (TR) ya no es igual al
país de la sede (PT). Queda solo **R005**.

## Paso 7 — La alerta que queda

Decisión correcta: **Falta información**, con una nota como *"El certificado usa el código
de la fábrica KH-2SN-08-0800. Pedida a Altamira una tabla de equivalencias con PX-HA12-800."*

- No **Aceptar**: aceptar sería dar por buena la contradicción sin pruebas.
- No **Descartar**: no puedes demostrar con los papeles que son la misma pieza. Que sea
  "muy probable" no basta para un expediente de auditoría.

## Paso 8 — Informe

El resumen cita cada afirmación (EV = declaración de una fuente, FL = alerta, RS = la
ejecución de las reglas) y termina con el aviso de que no determina el origen legal. El
informe muestra pruebas, alertas, decisiones y huecos; **nunca** dice "el origen es TR".

## Paso 9 — Control de documentos

- Declaración de PX-5001: **Vence pronto**. Vale hasta el 29-01-2027; el 8-12-2026
  quedan **52 días** (menos de 60 = vence pronto). Desde el 30-01-2027 saldría *Vencido*.
- Certificado de PX-5002: **Falta**. Ningún caso de Altamira tiene un certificado para
  ese producto.
- El borrador de correo para Altamira pide los dos documentos en un solo correo.
  "Marcar como pedido" guarda la fecha (queda en la auditoría); no envía nada.

## Paso 10 — Respuestas modelo para la entrevista

1. **Flujo:** importo proveedores y productos desde el Excel del ERP con validación fila a
   fila; subo los PDF del proveedor y extraigo campos con su página, texto y confianza;
   un caso compara documentos y registros, y nueve reglas versionadas levantan alertas con
   sus pruebas; una persona revisa y decide; sale un informe trazable; y una lista de
   control vigila qué documentos caducan o faltan, con borradores de correo.
2. **Por qué no decide el origen:** el origen legal depende de normas (acuerdos
   comerciales, transformación sustancial) que exigen criterio experto y
   responsabilidad. La herramienta reduce el trabajo de buscar y cruzar pruebas; la
   decisión y la responsabilidad son de una persona.
3. **Si el lector se equivoca:** cada campo guarda su página, el texto exacto y una
   confianza explicada; por debajo de 0,80 no se usa sin revisión (regla R009); la
   persona corrige y se guardan las dos versiones.
4. **De dónde sale cada alerta:** cada alerta guarda el id y la versión de la regla, los
   valores que usó y referencias a las pruebas (documento, página, texto). Desde la
   pantalla se abre el documento con el texto resaltado.
5. **Proveedor que no contesta:** la lista de control lo deja visible (*Falta* o
   *Vencido*), guarda cuándo se pidió y la alerta queda en *Falta información*, así que
   nada se cierra en falso; se escala con la fecha del último aviso como prueba.
