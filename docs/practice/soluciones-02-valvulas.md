# Soluciones — Práctica 2 (válvulas)

**No lo leas hasta terminar cada paso.** Datos de demo. Comprobado por
`backend/tests/test_practice_cases.py::test_case2_valves` (día de práctica fijo: 15-12-2026).

## Paso 1

- Proveedores: **3 válidas, 0 errores, 1 aviso** (fila 3, P-202: rol "OEM" desconocido). Se
  guardan las 3; P-202 queda con rol *desconocido*.
- OEM = *Original Equipment Manufacturer*. Según la empresa puede ser quien fabrica o quien
  pone su marca a lo que fabrica otro. Por eso no se adivina: lo decide una persona.
- Productos: **4 válidas, 1 aviso** (fila 7, PX-6004: dígito de control del GTIN). Es aviso
  porque el producto sigue siendo identificable por su código y su MPN; bloquearlo pararía
  el trabajo por un dato secundario.

## Paso 2

- Declaración 2025: válida del **2025-01-01 al 2025-12-31**.
- Facturas: **2025-11-18** (cubierta) y **2026-01-22** (no cubierta).

## Paso 3

- Coincidencia sugerida: "Brandt Pneumatik GmbH" → **P-201**. Está *por revisar* y no
  confirmada sola porque emparejar nombres puede fallar (filiales, nombres parecidos).
- **1 alerta: R006** (*documento caducado o antiguo*), en la declaración de 2025.
  Valores: `invoice_dates = ["2026-01-22"]`. Noviembre no sale porque está dentro del periodo.
- No hay alertas de origen porque todas las fuentes coinciden (DE) y la declaración nombra
  una planta en Alemania (Esslingen): R003 no se activa aunque el ERP diga lo mismo que el
  país de la sede.

## Paso 4

- Decisión: **Falta información**. El correo para Brandt incluye una línea para R006.
- En **Hoy** el caso pasa al grupo *Esperando respuesta* (paso *Esperando más información*).

## Paso 5

- R006 sigue abierta con `invoice_dates = ["2026-01-22", "2026-03-10"]` y vuelve a
  **sin revisar** (reabierta por el sistema). La decisión guardada se hizo con otros valores.

## Paso 6

- `31.12.2026` se lee como 2026-12-31 con confianza 0,95: los puntos indican día.mes.año.
- Tras analizar: sigue **1 alerta R006**, ahora en la declaración de 2025 por estar
  **caducada** en la fecha de revisión (`valid_to = 2025-12-31`). Vuelve a reabrirse porque
  los hechos cambiaron otra vez.
- Correcto: **Aceptar** con nota. No quitarla: es la prueba del envío de noviembre de 2025.

## Paso 7

- Declaración de origen para P-201 / PX-6001: **vence pronto**, 16 días (el 15-12-2026;
  cambia según el día). Hay que pedir ya la de 2027.

## Paso 8 (ideas para la respuesta)

1. "Vale hoy" mira la fecha de revisión; "cubre un envío" mira la fecha de cada factura. En
   una auditoría preguntan por los envíos.
2. Cada decisión guarda los valores que la persona vio. Si al volver a analizar los valores
   cambian, la decisión ya no describe la realidad y se pide otra revisión. Queda en el
   registro de auditoría.
3. Porque sigue siendo la prueba de envíos pasados. Borrar pruebas rompe el historial.
