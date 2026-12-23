# Soluciones — Práctica 3 (sensor)

**No lo leas hasta terminar cada paso.** Datos de demo. Comprobado por
`backend/tests/test_practice_cases.py::test_case3_sensor`.

## Paso 1

- Proveedores: **3 válidas, 1 error, 2 avisos.**
  - Fila 2, P-301: "Taiwan" → `TW` (aviso).
  - Fila 4, P-303 Marlow: falta el país de la sede (aviso: se guarda, pero sin país).
  - Fila 5: falta el código de proveedor (**error**: sin código no se puede guardar).
- *Ships from* de Kestrel = **CN**. Otro dato antiguo del ERP: ahora envían desde Vietnam.
  Ninguna regla lo usa aquí (la declaración nombra la planta), pero un buen analista lo
  apunta para corregirlo.
- Productos: **4 válidas, 1 error, 1 aviso.** Fila 4, PX-7001: "China" → `CN` (aviso).
  Fila 8, PX-7005: falta el nombre (error).
- `PX-7001` = CN, `PX-7002` = CN.

## Paso 2

- BOM r3: 7 líneas; **4 de China** (bobina, ASIC, placa, pasivos), 1 de Vietnam (carcasa),
  1 de Taiwán (conector), **1 sin origen** (resina).
- Frase final de la declaración: la producción se trasladó de Shenzhen a Bac Ninh en abril
  de 2026.
- Coincidencias: los nombres de Kestrel en los PDF → **P-301**.

## Paso 3

Tres alertas:

| Regla | Qué dice | Tipo |
|---|---|---|
| **R010** (alta) | Tu ERP dice CN; los papeles solo declaran VN | Error probable en tus datos, **pero hay que comprobarlo** |
| **R004** (alta) | Fabricante "Kestrel Sensortech (Vietnam)" ≠ tu proveedor "Kestrel Sensortech" | Hay que explicarla. Es normal: filial que fabrica |
| **R007** (media) | La BOM tiene 1 de 7 líneas sin origen | Falta algo |

Pregunta trampa: **no**. Los papeles del proveedor son una afirmación, no una prueba de que
el cambio sea real. Con 4 de 7 componentes chinos, antes quieres saber qué se hace en Vietnam.

## Paso 4

- R010 → Falta información. R007 → Falta información.
- R004 → **Aceptar**. Nota de ejemplo: "Kestrel Sensortech (Vietnam) es la planta de Kestrel
  en Bac Ninh; la declaración la nombra como fabricante".
- El correo para Kestrel trae **2 líneas** (R010 y R007). R004 no sale porque ya la
  aceptaste. La pregunta sobre los procesos la añades tú: ninguna regla la genera.

## Paso 5

- Tras quitar la r3 y analizar: **R007 resuelta**, motivo *Se quitó del caso un documento de sus pruebas*. Quedan
  R004 (aceptada) y R010.
- Pasos en Vietnam: montaje SMT y soldadura de la placa, montaje en la carcasa, encapsulado,
  calibración, prueba al 100 %, marcado y embalaje. **41 %** del precio se añade en Vietnam.
- Parece fabricación real (montaje de placa, calibración), no solo etiquetado. Aun así, si es
  "transformación sustancial" lo decide alguien con base legal.

## Paso 6

- Cambiar `PX-7001` a VN y arreglar PX-7005: **1 nueva, 1 con cambios, 3 sin cambios.**
- `PX-7002`: **no se cambia.** No tienes ningún papel del M12. Que un producto se mudara no
  prueba que se mudaran todos. Lo correcto es pedir papeles del M12 (otro caso).
- Tras analizar: **R010 resuelta**. Queda solo R004, ya aceptada.

## Paso 7

- Conclusión VN, no preferencial, con 2 pruebas (origen declarado y planta de la
  declaración). La nota es lo que la hace defendible: en qué te basas y qué falta.

## Paso 8 (ideas para la respuesta)

1. Porque un dato de origen se usa en aduanas; cambiarlo sin comprobar puede ser peor que
   dejarlo. Primero las pruebas, luego el cambio, y el cambio queda trazado.
2. La lista de componentes con su origen. Sin ella no se puede ver si el último país hizo
   una transformación real.
3. No había pruebas para ese producto.
4. Leer la declaración del proceso y juzgar si es transformación sustancial. La herramienta
   reúne y ordena; la persona juzga.
