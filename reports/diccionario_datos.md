# Diccionario inicial de datos

Tipos actuales inferidos por Pandas sobre el CSV original. Tipos esperados y restricciones son propuestas de esquema, no transformaciones aplicadas. Nulos: campos vacíos. Las observaciones cuentan filas originales, incluyendo duplicados.

| Variable | Descripción | Tipo actual | Tipo esperado | Unidad | Nulos | Restricciones | Observaciones de calidad |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ID_Transaccion | Identificador de transacción | str | string | Identificador | 0 | No nulo y único; candidato a clave primaria | duplicados_clave_excedentes: 40 |
| Fecha | Fecha registrada de la transacción | str | datetime64[ns] | Fecha calendario | 0 | Fecha válida; formato único ISO 8601 | fechas_formato_dmy: 138; fechas_dmy_ambiguas: 39; ISO: 1902; DMY: 138 |
| ID_Cliente | Identificador del cliente | str | string | Identificador | 0 | No nulo; puede repetirse | Sin incidencias en los controles aplicables; no implica calidad garantizada |
| Categoria | Categoría comercial del producto | str | string/categórico | Categoría | 80 | No nula; catálogo por confirmar | nulos_Categoria: 80 |
| Producto | Nombre del producto | str | string/categórico | Producto | 0 | No nulo; consistencia con categoría | Sin incidencias en los controles aplicables; no implica calidad garantizada |
| Precio_Unitario | Precio por unidad | str | decimal | USD por unidad (por confirmar) | 0 | Numérico y positivo; sin símbolos en campo numérico | precios_simbolo: 58 |
| Cantidad | Unidades registradas | int64 | int64 | Unidades | 0 | Entero positivo para ventas; validar excepciones de devoluciones | cantidades_negativas: 27 |
| Descuento_Pct | Fracción de descuento observada | float64 | float64/decimal | Fracción: 0.20 equivale a 20% | 100 | Entre 0 y 1; confirmar escala y significado de faltantes | nulos_Descuento_Pct: 100 |
| Monto_Total_USD | Importe total registrado | float64 | decimal | USD | 0 | Consistencia aritmética; política de signos según estado por confirmar | montos_negativos: 27 |
| Metodo_Pago | Medio de pago | str | string/categórico | Medio | 0 | No nulo; dominio observado, no catálogo oficial | Sin incidencias en los controles aplicables; no implica calidad garantizada |
| Canal_Venta | Canal de origen | str | string/categórico | Canal | 0 | No nulo; dominio observado, no catálogo oficial | Sin incidencias en los controles aplicables; no implica calidad garantizada |
| Estado_Pedido | Estado del pedido | str | string/categórico | Estado | 0 | No nulo; confirmar tratamiento contable por estado | Sin incidencias en los controles aplicables; no implica calidad garantizada |
