## Informe técnico final

Trabajo Práctico Integrador — Introducción al Análisis de Datos. Proyecto: Click&Buy Latam — Retail Analytics.

Integrantes: Jorge Exequiel Lazarte y Juan Díaz.

Objetivo: evaluar el rendimiento comercial por categoría, canal y pago; describir cancelaciones y devoluciones; proponer decisiones que mejoren el negocio sin confundir montos registrados con ingresos contables o utilidad.

Alcance: 2040 registros originales, 2000 transacciones preparadas, período 01/01/2025 a 31/12/2025. Fuente exclusiva: data/raw/unidad6-grupo1-ecommerce-retail.csv.

Entregables: pipeline de ingesta/preparación, notebooks de auditoría y EDA, dashboard Streamlit, propuesta estratégica y presentación para la defensa. No se usaron datos externos ni se completaron costos inexistentes.

## Preparación y trazabilidad

Se eliminaron 40 copias exactas. Quedaron 2000 claves únicas, 24 columnas y 0 nulos. Se recuperaron 80 categorías por producto y 100 descuentos, con validación monetaria.

Las fechas ISO y DD/MM/AAAA se interpretan explícitamente; los precios se convierten a numéricos. Se preservan acentos, signos y estados. Los indicadores de imputación y outliers acompañan cada registro.

La imputación de categoría usa la única categoría observada para el producto. En descuentos, la moda cero coincide con el descuento implícito de los cien registros faltantes; esto depende de la hipótesis total = precio × cantidad × (1 − descuento), sin cargos adicionales.

Se conservan 26 operaciones con signos que requieren revisión. IQR y Z-score identifican extremos, pero no prueban errores y no justifican eliminarlos automáticamente.

MCAR, MAR y MNAR describen mecanismos de ausencia, no etiquetas demostradas por poder reconstruir un valor. La posibilidad de imputar por producto no prueba MAR. No se afirma un mecanismo causal de los faltantes.

Evidencias: reports/ficha_tecnica_calidad.md, reports/registro_transformaciones.csv y notebooks/01_ingesta_auditoria.ipynb y 02_preparacion_datos.ipynb.

## Criterios de los indicadores

Universo: todas las transacciones preparadas que cumplen los filtros inclusivos de fecha, categoría, canal, pago y estado. Cada selección modifica numeradores y denominadores.

Monto entregado positivo: suma de Monto_Total_USD para Entregado con Cantidad > 0 y monto >= 0. Ticket entregado: ese monto dividido por sus pedidos. No representa utilidad ni reconocimiento contable confirmado.

Tasa de cancelación/devolución: pedidos positivos Cancelado o Devuelto / todos los pedidos positivos seleccionados. La pestaña de canales compara ticket registrado de todos los estados seleccionados, distinto del ticket entregado.

Revisión: Cantidad <= 0 o monto < 0. Se conservan y se separan; no se reclasifican como reintegros. Outliers se mantienen y sus flags se calculan sobre el universo original preparado, sin recalcular al filtrar.

Escenario hipotético: monto entregado positivo + monto de operaciones en revisión. Solo sería interpretable como ajuste si comprobantes, fechas y tratamiento de devoluciones lo respaldaran. Se muestra aparte, no como ingreso neto definitivo.

Diferencia respecto del Hito 2: aquel informe denomina reversiones a los negativos e ingreso neto al escenario. El Hito 3 adopta denominaciones condicionales; una identidad aritmética no confirma la naturaleza de una operación.

## Resultados descriptivos

Monto entregado positivo: USD 478.817,52, en 1617 pedidos. Ticket entregado: USD 296,11.

Cancelados/devueltos positivos: 173 pedidos, 8,8% de los 1974 pedidos positivos, por USD 48.160,18. Son importes registrados asociados a esos estados, no pérdidas financieras demostradas.

En tránsito positivo: USD 48.025,82. Operaciones en revisión: 26 por USD -5.734,83; 23 aparecen como Entregado. Escenario entregados más ajustes hipotéticos: USD 473.082,69.

Electrónica concentra 51,1% del monto entregado positivo. Esto orienta una revisión de disponibilidad y servicio, pero faltan costos para concluir que sea la categoría más rentable.

El EDA explora asociaciones entre categoría, canal, pago, descuentos y ticket. No encontrar evidencia estadística de diferencias no demuestra ausencia de efecto. La correlación descuento-cantidad no identifica elasticidad ni el efecto causal de promociones.

No se conocen costos de productos, logística, comisiones, impuestos, tráfico, compradores que no compraron ni motivos de devolución. No se estima margen, retorno publicitario ni beneficio incremental.

## Propuesta estratégica

Prioridad 1 — Finanzas y operaciones: cotejar los negativos con comprobantes, fechas e identificadores de reintegro. Seguimiento: proporción revisada y saldo sin resolver. No cambiar estados automáticamente.

Prioridad 2 — Operaciones: relevar motivos y etapas de cancelación/devolución por categoría; contrastar frecuencia y monto, sin atribuir causas logísticas aún no observadas. Seguimiento: tasas y tiempos de resolución.

Prioridad 3 — Comercial: contrastar concentración de entregas con disponibilidad y costos. Evitar trasladar recursos solo por facturación. Incorporar quiebres de stock y margen por producto.

Prioridad 4 — Comercial y analítica: diseñar prueba A/B de descuentos con grupos comparables, conversión, volumen y margen. Definir tamaño muestral y horizonte antes de intervenir; no prometer mejoras cuantitativas sin evidencia.

Prioridad 5 — Finanzas: incorporar comisiones y costos por canal/pago para comparar contribución. Las diferencias descriptivas de ticket no justifican forzar un canal o medio de pago.

No se fijan metas numéricas inventadas. Los responsables son roles sugeridos; cada acción requiere acuerdo operativo y una línea de base antes de evaluar resultados.

## Implementación y reproducción

Python, Pandas y NumPy para datos; Matplotlib/Seaborn para EDA; Plotly y Streamlit para interacción. src/dashboard.py centraliza filtros y fórmulas; app.py presenta indicadores, gráficos, tablas y descargas.

Diseño: proximidad para agrupar KPI relacionados; similitud de color y escala; contraste para jerarquía y estados; etiquetas y unidades explícitas. La calidad se muestra separada de los indicadores comerciales, sin ocultar sus operaciones.

Desde la raíz y con el entorno existente: python -m src.cleaning; python -m src.hito3; python -m streamlit run app.py. Verificaciones automatizadas: python -m pytest -q.

Los filtros afectan todos los gráficos y el CSV descargado. Sin resultados se muestra un mensaje; los promedios sin base no se presentan como cero. Los PDF describen el dataset completo y no varían con los filtros.

Integridad de la fuente: SHA-256 868431e72410c5ad7fe06c688568666248662b2f663aa4974a5012aaf35d6bfe. El generador contrasta la copia preparada con el pipeline antes de producir informes.

Limitaciones pendientes de validación: criterios contables, moneda del precio unitario, convenciones de fecha, mecanismo de faltantes y naturaleza de los negativos. El Hito 3 proporciona una entrega técnica para revisión académica; la decisión comercial exige estas confirmaciones.
