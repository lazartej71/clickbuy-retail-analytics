# Auditoría inicial — Click&Buy Latam

## Alcance y procedencia

Fuente exclusiva: `data/raw/unidad6-grupo1-ecommerce-retail.csv`. Consigna: `reports/E-Commerce y Retail.pdf`.
Esta entrega cubre ingesta y auditoría; no completa todavía el Data Wrangling del Hito 1.
No se eliminaron filas, imputaron nulos ni generaron datos limpios. Las conversiones auxiliares
se realizan exclusivamente en memoria y no sustituyen los valores originales.

- Dimensiones: **2040 filas × 12 columnas**.
- Codificación: UTF-8 válida, sin BOM; comprobación estricta de todos los bytes.
- CSV separado por comas; comillas dobles; encabezado y ancho de todos los registros validados.
- SHA-256: `868431e72410c5ad7fe06c688568666248662b2f663aa4974a5012aaf35d6bfe`.
- Clave candidata: `ID_Transaccion`; 2000 valores distintos y 0 nulos.
  No cumple unicidad en el archivo original. Confirmar que cada fila representa una transacción y no una línea de pedido.

## Duplicación

Hay **40 copias completas adicionales** y
**40 repeticiones adicionales por clave**.
Participan 80 filas de 40 claves repetidas.
Se encontraron 0 claves con atributos contradictorios y
0 filas asociadas. Los nulos cuentan como valores
distintos de los no nulos al comparar atributos. Estos conteos se solapan: no deben sumarse.

## Nulos

Solo campos vacíos se consideran nulos en la ingesta; no se infiere ausencia por otras etiquetas.
Los porcentajes usan las 2040 filas originales, incluidos duplicados.

| Variable | nulos | porcentaje |
| --- | --- | --- |
| ID_Transaccion | 0 | 0.0 |
| Fecha | 0 | 0.0 |
| ID_Cliente | 0 | 0.0 |
| Categoria | 80 | 3.9216 |
| Producto | 0 | 0.0 |
| Precio_Unitario | 0 | 0.0 |
| Cantidad | 0 | 0.0 |
| Descuento_Pct | 100 | 4.902 |
| Monto_Total_USD | 0 | 0.0 |
| Metodo_Pago | 0 | 0.0 |
| Canal_Venta | 0 | 0.0 |
| Estado_Pedido | 0 | 0.0 |

## Matriz completa de controles

Los conteos representan filas, salvo que se explicite copias adicionales. No sumar controles
solapados. Un cero significa que el control no encontró casos, no una garantía universal.
La matriz CSV contiene además impacto y propuesta por control.

| control | filas_afectadas | base_filas | porcentaje | naturaleza |
| --- | --- | --- | --- | --- |
| nulos_ID_Transaccion | 0 | 2040 | 0.0 | Comprobado |
| nulos_Fecha | 0 | 2040 | 0.0 | Comprobado |
| nulos_ID_Cliente | 0 | 2040 | 0.0 | Comprobado |
| nulos_Categoria | 80 | 2040 | 3.9216 | Comprobado |
| nulos_Producto | 0 | 2040 | 0.0 | Comprobado |
| nulos_Precio_Unitario | 0 | 2040 | 0.0 | Comprobado |
| nulos_Cantidad | 0 | 2040 | 0.0 | Comprobado |
| nulos_Descuento_Pct | 100 | 2040 | 4.902 | Comprobado |
| nulos_Monto_Total_USD | 0 | 2040 | 0.0 | Comprobado |
| nulos_Metodo_Pago | 0 | 2040 | 0.0 | Comprobado |
| nulos_Canal_Venta | 0 | 2040 | 0.0 | Comprobado |
| nulos_Estado_Pedido | 0 | 2040 | 0.0 | Comprobado |
| duplicados_completos_excedentes | 40 | 2040 | 1.9608 | Comprobado |
| duplicados_clave_excedentes | 40 | 2040 | 1.9608 | Comprobado |
| duplicados_clave_contradictorios | 0 | 2040 | 0.0 | Comprobado |
| fechas_formato_dmy | 138 | 2040 | 6.7647 | Comprobado |
| fechas_invalidas | 0 | 2040 | 0.0 | Comprobado |
| fechas_dmy_ambiguas | 39 | 2040 | 1.9118 | Riesgo de interpretación |
| precios_simbolo | 58 | 2040 | 2.8431 | Comprobado |
| precios_no_interpretables | 0 | 2040 | 0.0 | Comprobado |
| precios_no_positivos | 0 | 2040 | 0.0 | Comprobado |
| cantidades_no_numericas | 0 | 2040 | 0.0 | Comprobado |
| cantidades_negativas | 27 | 2040 | 1.3235 | Comprobado; significado pendiente |
| cantidades_cero | 0 | 2040 | 0.0 | Comprobado |
| cantidades_no_enteras | 0 | 2040 | 0.0 | Comprobado |
| descuentos_no_numericos | 0 | 2040 | 0.0 | Comprobado |
| descuentos_fuera_rango | 0 | 2040 | 0.0 | Control bajo hipótesis de escala |
| montos_no_interpretables | 0 | 2040 | 0.0 | Comprobado |
| montos_negativos | 27 | 2040 | 1.3235 | Comprobado; significado pendiente |
| montos_discrepantes | 0 | 1940 | 0.0 | Resultado bajo hipótesis de fórmula |
| montos_no_evaluables | 100 | 2040 | 4.902 | Comprobado |
| espacios_extremos | 0 | 2040 | 0.0 | Comprobado |
| variantes_categoricas | 0 | 2040 | 0.0 | Comprobado |
| producto_multicategoria | 0 | 2040 | 0.0 | Comprobado |

## Formatos e inconsistencias

Fechas: 1902 registros AAAA-MM-DD y 138 DD/MM/AAAA;
0 no interpretables bajo esos formatos. La lectura DD/MM se apoya
en el patrón observado y en días mayores a 12; debe confirmarse. Hay
39 fechas que cambiarían con una interpretación MM/DD.
Intervalo auxiliar interpretado: 2025-01-01 00:00:00 a 2025-12-31 00:00:00.

Precios: 58 filas contienen símbolos monetarios. El dtype textual
impide usar directamente esa columna para cálculos. El símbolo '$' por sí solo no prueba
que la moneda sea USD; esa unidad se supone por el nombre del total y requiere confirmación.

Cantidades negativas: 27; cantidades cero: 0.
Montos negativos: 27. No se clasifican automáticamente como errores:

| Estado | Filas con cantidad negativa |
| --- | --- |
| Entregado | 24 |
| Devuelto | 2 |
| Cancelado | 1 |

### Conciliación monetaria preliminar

Hipótesis: total = precio × cantidad × (1 − descuento), descuento como fracción [0,1],
sin cargos adicionales. Se usa Decimal, sin redondeo intermedio, y tolerancia absoluta de
USD 0.01 (diferencia estrictamente mayor). Se admite '$' inicial solo en vistas auxiliares.
De 1940 filas evaluables, 0 exceden la tolerancia.
Quedan 100 filas sin evaluar; no se reemplazan descuentos nulos por cero.
La concordancia aritmética no prueba que el importe sea ingreso neto reconocido ni valida los signos.

## Dominios categóricos observados

Son valores presentes en el archivo, no catálogos oficiales; no se inventan dominios permitidos.

### Categoria

| Categoria | filas |
| --- | --- |
| Hogar | 418 |
| Deportes | 413 |
| Indumentaria | 396 |
| Belleza | 385 |
| Electrónica | 348 |
| nan | 80 |

### Producto

| Producto | filas |
| --- | --- |
| Smart TV 55" | 100 |
| Cafetera Express | 100 |
| Tablet 10" | 95 |
| Lámpara LED | 95 |
| Colchoneta Yoga | 93 |
| Perfume Floral | 88 |
| Campera Impermeable | 87 |
| Auriculares Bluetooth | 85 |
| Serum Facial | 85 |
| Mancuernas 10kg | 83 |
| Bicicleta MTB | 82 |
| Aspiradora Robot | 80 |
| Pantalón Jean | 79 |
| Buzo con Capucha | 79 |
| Remera Algodón | 79 |
| Pelota Fútbol | 79 |
| Kit Maquillaje | 77 |
| Zapatillas Running | 76 |
| Set de Sartenes | 75 |
| Smartphone Pro | 74 |
| Teclado Mecánico | 74 |
| Vestido Casual | 72 |
| Crema Antiage | 69 |
| Batidora Planetaria | 68 |
| Secador de Pelo | 66 |

### Metodo_Pago

| Metodo_Pago | filas |
| --- | --- |
| Transferencia | 556 |
| MercadoPago | 515 |
| Tarjeta Débito | 492 |
| Tarjeta Crédito | 477 |

### Canal_Venta

| Canal_Venta | filas |
| --- | --- |
| App Mobile | 707 |
| Sitio Web | 675 |
| Marketplace | 658 |

### Estado_Pedido

| Estado_Pedido | filas |
| --- | --- |
| Entregado | 1672 |
| En Tránsito | 189 |
| Cancelado | 94 |
| Devuelto | 85 |

## Impacto comercial y próximos pasos propuestos

1. Validar granularidad y deduplicar con una política trazable: las copias pueden inflar ventas y tickets.
2. Investigar categorías faltantes. La correspondencia producto–categoría observada puede orientar
   una regla, pero necesita validación antes de imputar y no demuestra el mecanismo de ausencia.
3. Investigar descuentos faltantes; no equivalen automáticamente a cero. No afirmar MCAR/MAR/MNAR sin evidencia.
4. Confirmar moneda, escala del descuento, formato de fecha y reglas de redondeo; normalizar en un dataset derivado.
5. Revisar cantidades y montos negativos por estado. Separar cancelaciones, devoluciones y pedidos
   en tránsito antes de definir ingresos netos; el CSV no documenta la política de reconocimiento.
6. Resolver o documentar las discrepancias aritméticas contra la fuente; no sobrescribir montos por una fórmula supuesta.
7. En Data Wrangling, evaluar outliers (IQR/Z-score) por contexto comercial sin eliminarlos automáticamente,
   registrar filas iniciales/finales y cambios, y ejecutar pruebas de integridad.

Estas propuestas no se aplicaron. No se obtuvieron conclusiones causales ni se calcularon KPI comerciales definitivos.
