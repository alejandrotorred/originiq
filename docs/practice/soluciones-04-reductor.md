# Soluciones — Práctica 4 (reductor)

**No lo leas hasta terminar cada paso.** Datos de demo. Comprobado por
`backend/tests/test_practice_cases.py::test_case4_gearbox`.

## Paso 1

- Proveedores: **3 válidas, 1 error, 1 aviso.** Fila 2, P-401: "UK" → `GB` (aviso: "UK" es
  un nombre habitual del Reino Unido). Fila 5, P-404: "England" (**error**). Inglaterra no es
  un país en la lista ISO: el país es el Reino Unido (`GB`).
- Productos: **4 válidas, 1 error, 1 aviso.** Fila 7, PX-8004: proveedor P-404 desconocido
  (aviso, porque P-404 falló arriba). Fila 8, PX-8005: origen "EU" (**error**). La UE no es
  un país de fabricación. "EU" solo tiene sentido como origen **preferencial** y con un
  acuerdo concreto, no en el campo "hecho en" de tu ERP.

## Paso 2

- Fabricantes: la factura y la declaración dicen **Orsolini**; el certificado dice **OMR
  Drives S.R.L.** Son dos empresas.
- Orígenes: declaración **Italia**, certificado **Rumanía**. La factura dice **UE
  preferencial** (acuerdo UE-Reino Unido): es otro tipo de origen.
- Número de pieza del certificado: `RH90-20`, no el tuyo (`OMO-RH90-20`).

## Paso 3

Cinco alertas, por importancia:

| Regla | Qué dice |
|---|---|
| **R002** (alta) | La declaración (IT) y el certificado (RO) se contradicen |
| **R004** (alta) | Dos fabricantes distintos: Orsolini y OMR Drives |
| **R003** (media) | Tu ERP dice GB = país de la sede de Harwick, y no hay planta en GB |
| **R005** (media) | `RH90-20` no es ninguno de tus números de `PX-8001` |
| **R009** (baja) | La fecha `04/05/2026` del certificado es ambigua |

- El origen preferencial UE no entra en R002 porque responde a otra pregunta. Compararlo con
  IT o RO sería mezclar "¿dónde se hizo?" con "¿tiene arancel rebajado?".
- Sin coincidencia: **OMR Drives S.R.L.** En la vida real la darías de alta como fabricante
  (con su relación con Orsolini) para que los próximos papeles se emparejen solos.
- `RH90-20` → `PX-8001`: **déjalo por revisar.** Que el número se parezca no prueba que sea
  la misma pieza.

## Paso 4

- Fecha: 4 de mayo de 2026 o 5 de abril de 2026. Rumanía usa día/mes, así que se confirma
  **2026-05-04** (la lectura de OriginIQ). Tras analizar: **R009 resuelta**.
- R002, R003, R004 y R005 → Falta información. El correo trae **4 líneas**.
- Va a **Harwick** porque es tu proveedor: con él tienes el contrato. Harwick reenvía las
  preguntas al fabricante. En la vida real esto tarda más, y es una razón para pedir los
  papeles al fabricante desde el principio.
- **Hoy** dice *Revisar campos y coincidencias de nombres*, no *Esperando más información*, porque la coincidencia
  `RH90-20` → `PX-8001` sigue por revisar. Es lo correcto: hay algo sin decidir.

## Paso 5

- La declaración R1 dice **Rumanía**, nombra a **OMR Drives** como fabricante, explica que es
  del grupo Orsolini y que `RH90-20` es su referencia para `OMO-RH90-20`.
- Tras quitar la declaración vieja y analizar:
  - **R002 resuelta** (motivo: *Se quitó del caso un documento de sus pruebas*).
  - **R005 reabierta**: al confirmar la coincidencia, cambió un valor de la alerta (estado de
    la coincidencia: *confirmada*). Tu decisión se tomó con otros datos.
  - R004 **no** se reabre: sus valores son los mismos (Orsolini en la factura, OMR en el
    certificado y en la R1).
  - R003 sigue: el ERP aún dice GB.

## Paso 6

- `PX-8001` → `RO`; `PX-8005` sin origen: **1 nueva, 1 con cambios, 3 sin cambios.**
- `PX-8002`: **no se cambia**. No hay papeles del motor en este caso; es probable que tenga
  el mismo error (GB copiado del trader), así que lo correcto es abrir otro caso y pedir sus
  papeles.
- Tras analizar: **R003 resuelta**. Quedan R004 y R005.

## Paso 7

- R004 → Aceptar: "OMR Drives (Timisoara) es la planta del grupo Orsolini que fabrica la serie
  RH; lo dice la declaración OMO-DO-2026-0077-R1".
- R005 → Aceptar: "RH90-20 es la referencia de OMR para OMO-RH90-20, según la nota de la R1".
- **Hoy**: el caso pasa a *Listo: exportar el informe*.

## Paso 8

- La conclusión pide nota porque quedan alertas **altas** abiertas (R004, aunque esté
  aceptada). Bien hecho: la nota explica por qué siguen abiertas y no importan.
- El origen preferencial es otra conclusión, con su acuerdo, y no la registras tú: la revisa
  el experto.

## Paso 9 (ideas para la respuesta)

1. No preferencial = dónde se hizo (RO). Preferencial = si tiene arancel rebajado por un
   acuerdo (UE según la factura, bajo el acuerdo UE-Reino Unido). Son dos preguntas y dos
   respuestas, y pueden ser verdad las dos a la vez.
2. No elijo yo: pregunto a quien firmó, guardo la respuesta como prueba y dejo trazado qué
   documento sustituye a cuál.
3. Porque confirmar es afirmar que es la misma pieza, y no tenía pruebas. Lo confirmé
   cuando el fabricante lo puso por escrito.
4. Cambié PX-8001 (tenía pruebas). No toqué PX-8002 (no tenía). Quité "EU" de PX-8005
   porque no es un país.
5. "Las pruebas apuntan a Rumanía como origen no preferencial: declaración corregida y
   certificado de cámara coinciden, y el fabricante lo explica. La conclusión es mía y está
   documentada; el origen preferencial lo debe confirmar el agente de aduanas."
