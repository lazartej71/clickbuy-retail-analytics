# Ficha técnica de calidad — Click&Buy Latam

Hito 1: Ingesta, Auditoría y Preparación de Datos. Generada por `src/cleaning.py`
a partir de `data/raw/unidad6-grupo1-ecommerce-retail.csv` (el archivo original no se modifica).
Salida: `data/processed/ecommerce_retail_limpio.csv`.

## Resumen

| Indicador | Valor |
| --- | --- |
| Filas iniciales | 2040 |
| Filas finales | 2000 |
| Filas eliminadas | 40 (40 copias exactas + 0 por clave) |
| Columnas iniciales / finales | 12 / 24 |
| Nulos iniciales / finales | 180 / 0 |
| Fechas DD/MM/AAAA convertidas | 134 |
| Precios con símbolo '$' convertidos | 58 |
| Montos que no concilian tras la limpieza | 0 |
| Cantidades negativas conservadas y marcadas | 26 |
| Período cubierto | 2025-01-01 a 2025-12-31 |

Los nulos iniciales se cuentan sobre las 2040 filas originales (incluidas las copias).
180 se corrigieron por imputación y
0 desaparecieron al eliminar duplicados.

## Nulos corregidos

| variable | nulos_iniciales | nulos_finales | nulos_corregidos |
| --- | --- | --- | --- |
| Categoria | 80 | 0 | 80 |
| Descuento_Pct | 100 | 0 | 100 |

- **Categoria (80 filas imputadas):** es categórica, por lo que media y mediana no
  aplican. Cada producto pertenece siempre a una sola categoría, así que se imputa la **moda de la
  categoría dentro del mismo producto**. La regla reconstruye el valor en lugar de estimarlo.
- **Descuento_Pct (100 filas imputadas):** se usa la **moda global (0.00)**.
  La variable solo toma 5 valores (0, 5, 10, 15 y 20 %). La media (0.0997) generaría un valor
  inexistente y la mediana (0.10) no coincide con el monto registrado. El descuento
  implícito en el total (1 − total / (precio × cantidad)) es igual a la moda en
  100 de 100 filas, lo que confirma la elección.
- **Mecanismo de ausencia:** la categoría faltante es recuperable desde el producto (variable observada),
  compatible con un mecanismo MAR. En el descuento, el valor implícito indica que el faltante corresponde
  a "sin descuento" no registrado. No se afirma un mecanismo MNAR, porque no hay evidencia de que la
  ausencia dependa del propio valor no observado.

## Variables transformadas

| Variable | Tipo original | Tipo final | Transformación |
| --- | --- | --- | --- |
| ID_Transaccion | texto | texto (clave única) | Deduplicación por clave primaria |
| Fecha | texto con 2 formatos | datetime (AAAA-MM-DD) | Parseo explícito de ISO y DD/MM/AAAA |
| Precio_Unitario | texto con '$' | float (USD) | Eliminación del símbolo y conversión |
| Categoria | texto con nulos | texto sin nulos | Moda condicionada al Producto |
| Descuento_Pct | float con nulos | float sin nulos | Moda global validada por conciliación |
| Textos (7 columnas) | texto | texto normalizado | NFC, trim y espacios colapsados |
| Anio_Mes | — | texto AAAA-MM | Nueva: período de la venta |
| Monto_Bruto_USD | — | float | Nueva: precio × cantidad |
| Descuento_USD | — | float | Nueva: bruto − total |
| Flag_* / Outlier_* | — | booleano | Nuevas: trazabilidad de imputaciones, negativos y outliers |

## Outliers (detección; no se eliminan)

| variable | limite_inferior_iqr | limite_superior_iqr | outliers_iqr | outliers_z | minimo | maximo |
| --- | --- | --- | --- | --- | --- | --- |
| Precio_Unitario | -280.42 | 641.23 | 48 | 0 | 31.62 | 673.85 |
| Cantidad | -0.5 | 3.5 | 151 | 37 | -1.0 | 5.0 |
| Monto_Total_USD | -368.22 | 828.57 | 128 | 46 | -605.7 | 2943.27 |

IQR usa los límites de Tukey (k = 1.5) y Z-score marca |z| > 3. Los valores altos de
`Monto_Total_USD` corresponden a productos caros comprados en varias unidades, y los negativos a las
cantidades −1. Todos concilian con la fórmula, por lo que son registros comercialmente posibles: se
**marcan** con columnas `Outlier_*` y quedan para el EDA en lugar de borrarse.

## Registro de transformaciones

| paso | etapa | variable | accion | filas_afectadas | justificacion |
| --- | --- | --- | --- | --- | --- |
| 1 | Normalización de strings | ID_Transaccion | Unicode NFC, trim y espacios internos colapsados | 0 | Evita que variantes tipográficas fragmenten grupos y claves. |
| 2 | Normalización de strings | ID_Cliente | Unicode NFC, trim y espacios internos colapsados | 0 | Evita que variantes tipográficas fragmenten grupos y claves. |
| 3 | Normalización de strings | Categoria | Unicode NFC, trim y espacios internos colapsados | 0 | Evita que variantes tipográficas fragmenten grupos y claves. |
| 4 | Normalización de strings | Producto | Unicode NFC, trim y espacios internos colapsados | 0 | Evita que variantes tipográficas fragmenten grupos y claves. |
| 5 | Normalización de strings | Metodo_Pago | Unicode NFC, trim y espacios internos colapsados | 0 | Evita que variantes tipográficas fragmenten grupos y claves. |
| 6 | Normalización de strings | Canal_Venta | Unicode NFC, trim y espacios internos colapsados | 0 | Evita que variantes tipográficas fragmenten grupos y claves. |
| 7 | Normalización de strings | Estado_Pedido | Unicode NFC, trim y espacios internos colapsados | 0 | Evita que variantes tipográficas fragmenten grupos y claves. |
| 8 | Deduplicación | Todas | Eliminación de copias exactas (se conserva la primera) | 40 | Las filas idénticas duplican ventas e inflan el ticket promedio. |
| 9 | Deduplicación | ID_Transaccion | Eliminación de repeticiones de la clave primaria | 0 | La clave debe ser única; no había versiones contradictorias. |
| 10 | Parseo de fechas | Fecha | AAAA-MM-DD y DD/MM/AAAA a datetime64 | 134 | Formatos mezclados impiden ordenar y agrupar por período; se adopta DD/MM por el patrón observado (días > 12). |
| 11 | Conversión de tipos | Precio_Unitario | Quitar '$' y convertir texto a float | 58 | El símbolo vuelve textual la columna y bloquea cualquier cálculo; se asume USD como el total. |
| 12 | Imputación de nulos | Categoria | Moda de la categoría dentro del mismo Producto | 80 | Variable categórica (no admite media/mediana). 25 de 25 productos tienen una única categoría observada, por lo que la moda condicional reconstruye el valor. |
| 13 | Imputación de nulos | Descuento_Pct | Moda global (0.00) | 100 | Variable discreta de 5 niveles. Media (0.0997) y mediana (0.10) generan valores que no concilian con el monto. El descuento implícito coincide con la moda en 100 de 100 filas. |
| 14 | Validación | Monto_Total_USD | Conciliación precio × cantidad × (1 − descuento) ≤ USD 0.01 | 0 | Comprueba que las conversiones e imputaciones son coherentes con el total registrado. |
| 15 | Variables derivadas | Anio_Mes, Monto_Bruto_USD, Descuento_USD | Columnas calculadas para el EDA | 2000 | Facilitan el análisis temporal y del efecto del descuento sin alterar las variables originales. |
| 16 | Marcado | Cantidad | Flag_Cantidad_Negativa (se conservan las filas) | 26 | Montos negativos coherentes con la cantidad: posibles reversiones. Se aíslan para el cálculo de ingresos netos. |
| 17 | Outliers | Precio_Unitario | Marcado IQR (k=1.5) y Z-score (\|z\|>3) | 48 | Se marcan y no se eliminan: son importes posibles (precio alto × varias unidades o reversiones). |
| 18 | Outliers | Cantidad | Marcado IQR (k=1.5) y Z-score (\|z\|>3) | 151 | Se marcan y no se eliminan: son importes posibles (precio alto × varias unidades o reversiones). |
| 19 | Outliers | Monto_Total_USD | Marcado IQR (k=1.5) y Z-score (\|z\|>3) | 128 | Se marcan y no se eliminan: son importes posibles (precio alto × varias unidades o reversiones). |

## Supuestos a confirmar

1. Las fechas `DD/MM/AAAA` se leen día/mes, por coherencia con los registros cuyo día es mayor que 12.
2. `Precio_Unitario` está en USD, igual que `Monto_Total_USD`.
3. Las cantidades −1 con monto negativo representan reversiones. Se conservan para que el EDA defina
   los ingresos netos por estado del pedido.
