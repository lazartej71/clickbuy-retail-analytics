"""Generar informe técnico, propuesta estratégica y presentación PDF desde datos reales."""

from hashlib import sha256
import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties

from src.audit import markdown_table
from src.cleaning import clean_dataset, load_clean_dataset, CLEAN_DATASET
from src.dashboard import metrics, segment_table, status_table, strategies
from src.eda import num
from src.ingestion import PROJECT_ROOT, DEFAULT_DATASET, load_dataset


def write_pdf(path, pages, slides=False):
    """PDF con texto seleccionable y páginas acotadas; sin timestamps variables."""
    with PdfPages(path, metadata={'Title': 'Click&Buy Latam — Hito 3',
                                 'Author': 'Jorge Exequiel Lazarte y Juan Díaz',
                                 'CreationDate': None, 'ModDate': None}) as pdf:
        for number, (title, paragraphs) in enumerate(pages, start=1):
            fig = plt.figure(figsize=(13.333, 7.5) if slides else (8.27, 11.69), facecolor='#f5f7fb')
            title_size, body_size = (26, 17) if slides else (20, 12)
            fig.text(.07, .94, 'CLICK&BUY LATAM  /  RETAIL ANALYTICS', fontsize=10, color='#087f8c', weight='bold')
            fig.text(.07, .87, title, fontsize=title_size, color='#14263d', weight='bold')
            y = .76 if slides else .79
            for paragraph in paragraphs:
                # Ajuste por ancho real de la tipografía; evita cortar hashes o palabras anchas.
                renderer = fig.canvas.get_renderer()
                font = FontProperties(size=body_size)
                maximum = fig.get_figwidth() * fig.dpi * .86
                lines, line = [], ''
                for word in paragraph.split():
                    candidate = (line + ' ' + word).strip()
                    width = renderer.get_text_width_height_descent(candidate, font, False)[0]
                    if line and width > maximum:
                        lines.append(line)
                        line = word
                    else:
                        line = candidate
                if line:
                    lines.append(line)
                fig.text(.07, y, '\n'.join(lines), fontsize=body_size, va='top', color='#14263d', linespacing=1.5)
                y -= (len(lines) * (.043 if slides else .024) + (.045 if slides else .035))
            if y < .08:
                plt.close(fig)
                raise ValueError(f'Contenido excesivo en página {number}; dividir antes de exportar.')
            fig.text(.07, .04, str(number), fontsize=12, color='#14263d')
            if slides and number == 3:
                # Requisito literal de la consigna: GAT junto al número, 50% más pequeño.
                fig.text(.085, .04, 'GAT', fontsize=6, color='#14263d')
            fig.text(.95, .04, 'Introducción al Análisis de Datos', fontsize=9, ha='right', color='#526477')
            pdf.savefig(fig)
            plt.close(fig)


def build_deliverables():
    """Recalcular evidencia y publicar entregables del Hito 3, sin tocar raw ni notebooks."""
    raw_path = PROJECT_ROOT / DEFAULT_DATASET
    digest = sha256(raw_path.read_bytes()).hexdigest()
    raw = load_dataset()
    prepared = clean_dataset(raw)
    data = load_clean_dataset()
    # Evitar un informe sobre una copia preparada desactualizada.
    import pandas as pd
    pd.testing.assert_frame_equal(data, prepared.data, check_dtype=False, check_exact=False)
    k = metrics(data)
    cat = segment_table(data, 'Categoria')
    top = cat.iloc[0]
    share = 100 * top.monto_entregado_usd / k['delivered_usd']
    money = lambda v: 'USD ' + num(v, 2)
    review_delivered = int((data.Cantidad.lt(0) & data.Estado_Pedido.eq('Entregado')).sum())
    summary = prepared.summary
    pages = [
        ('Informe técnico final', [
            'Trabajo Práctico Integrador — Introducción al Análisis de Datos. Proyecto: Click&Buy Latam — Retail Analytics.',
            'Integrantes: Jorge Exequiel Lazarte y Juan Díaz.',
            'Objetivo: evaluar el rendimiento comercial por categoría, canal y pago; describir cancelaciones y devoluciones; proponer decisiones que mejoren el negocio sin confundir montos registrados con ingresos contables o utilidad.',
            f"Alcance: {len(raw)} registros originales, {len(data)} transacciones preparadas, período {data.Fecha.min():%d/%m/%Y} a {data.Fecha.max():%d/%m/%Y}. Fuente exclusiva: {DEFAULT_DATASET.as_posix()}.",
            'Entregables: pipeline de ingesta/preparación, notebooks de auditoría y EDA, dashboard Streamlit, propuesta estratégica y presentación para la defensa. No se usaron datos externos ni se completaron costos inexistentes.',
        ]),
        ('Preparación y trazabilidad', [
            f"Se eliminaron {summary['duplicados_exactos']} copias exactas. Quedaron {len(data)} claves únicas, {len(data.columns)} columnas y {summary['nulos_finales']} nulos. Se recuperaron {summary['categorias_imputadas']} categorías por producto y {summary['descuentos_imputados']} descuentos, con validación monetaria.",
            'Las fechas ISO y DD/MM/AAAA se interpretan explícitamente; los precios se convierten a numéricos. Se preservan acentos, signos y estados. Los indicadores de imputación y outliers acompañan cada registro.',
            'La imputación de categoría usa la única categoría observada para el producto. En descuentos, la moda cero coincide con el descuento implícito de los cien registros faltantes; esto depende de la hipótesis total = precio × cantidad × (1 − descuento), sin cargos adicionales.',
            f"Se conservan {k['review']} operaciones con signos que requieren revisión. IQR y Z-score identifican extremos, pero no prueban errores y no justifican eliminarlos automáticamente.",
            'MCAR, MAR y MNAR describen mecanismos de ausencia, no etiquetas demostradas por poder reconstruir un valor. La posibilidad de imputar por producto no prueba MAR. No se afirma un mecanismo causal de los faltantes.',
            'Evidencias: reports/ficha_tecnica_calidad.md, reports/registro_transformaciones.csv y notebooks/01_ingesta_auditoria.ipynb y 02_preparacion_datos.ipynb.',
        ]),
        ('Criterios de los indicadores', [
            'Universo: todas las transacciones preparadas que cumplen los filtros inclusivos de fecha, categoría, canal, pago y estado. Cada selección modifica numeradores y denominadores.',
            'Monto entregado positivo: suma de Monto_Total_USD para Entregado con Cantidad > 0 y monto >= 0. Ticket entregado: ese monto dividido por sus pedidos. No representa utilidad ni reconocimiento contable confirmado.',
            'Tasa de cancelación/devolución: pedidos positivos Cancelado o Devuelto / todos los pedidos positivos seleccionados. La pestaña de canales compara ticket registrado de todos los estados seleccionados, distinto del ticket entregado.',
            'Revisión: Cantidad <= 0 o monto < 0. Se conservan y se separan; no se reclasifican como reintegros. Outliers se mantienen y sus flags se calculan sobre el universo original preparado, sin recalcular al filtrar.',
            'Escenario hipotético: monto entregado positivo + monto de operaciones en revisión. Solo sería interpretable como ajuste si comprobantes, fechas y tratamiento de devoluciones lo respaldaran. Se muestra aparte, no como ingreso neto definitivo.',
            'Diferencia respecto del Hito 2: aquel informe denomina reversiones a los negativos e ingreso neto al escenario. El Hito 3 adopta denominaciones condicionales; una identidad aritmética no confirma la naturaleza de una operación.',
        ]),
        ('Resultados descriptivos', [
            f"Monto entregado positivo: {money(k['delivered_usd'])}, en {k['delivered']} pedidos. Ticket entregado: {money(k['delivered_ticket'])}.",
            f"Cancelados/devueltos positivos: {k['lost']} pedidos, {num(k['lost_rate'])}% de los {k['positive']} pedidos positivos, por {money(k['lost_usd'])}. Son importes registrados asociados a esos estados, no pérdidas financieras demostradas.",
            f"En tránsito positivo: {money(k['pending_usd'])}. Operaciones en revisión: {k['review']} por {money(k['review_usd'])}; {review_delivered} aparecen como Entregado. Escenario entregados más ajustes hipotéticos: {money(k['hypothetical_net'])}.",
            f"{top.Categoria} concentra {num(share)}% del monto entregado positivo. Esto orienta una revisión de disponibilidad y servicio, pero faltan costos para concluir que sea la categoría más rentable.",
            'El EDA explora asociaciones entre categoría, canal, pago, descuentos y ticket. No encontrar evidencia estadística de diferencias no demuestra ausencia de efecto. La correlación descuento-cantidad no identifica elasticidad ni el efecto causal de promociones.',
            'No se conocen costos de productos, logística, comisiones, impuestos, tráfico, compradores que no compraron ni motivos de devolución. No se estima margen, retorno publicitario ni beneficio incremental.',
        ]),
        ('Propuesta estratégica', [
            'Prioridad 1 — Finanzas y operaciones: cotejar los negativos con comprobantes, fechas e identificadores de reintegro. Seguimiento: proporción revisada y saldo sin resolver. No cambiar estados automáticamente.',
            'Prioridad 2 — Operaciones: relevar motivos y etapas de cancelación/devolución por categoría; contrastar frecuencia y monto, sin atribuir causas logísticas aún no observadas. Seguimiento: tasas y tiempos de resolución.',
            'Prioridad 3 — Comercial: contrastar concentración de entregas con disponibilidad y costos. Evitar trasladar recursos solo por facturación. Incorporar quiebres de stock y margen por producto.',
            'Prioridad 4 — Comercial y analítica: diseñar prueba A/B de descuentos con grupos comparables, conversión, volumen y margen. Definir tamaño muestral y horizonte antes de intervenir; no prometer mejoras cuantitativas sin evidencia.',
            'Prioridad 5 — Finanzas: incorporar comisiones y costos por canal/pago para comparar contribución. Las diferencias descriptivas de ticket no justifican forzar un canal o medio de pago.',
            'No se fijan metas numéricas inventadas. Los responsables son roles sugeridos; cada acción requiere acuerdo operativo y una línea de base antes de evaluar resultados.',
        ]),
        ('Implementación y reproducción', [
            'Python, Pandas y NumPy para datos; Matplotlib/Seaborn para EDA; Plotly y Streamlit para interacción. src/dashboard.py centraliza filtros y fórmulas; app.py presenta indicadores, gráficos, tablas y descargas.',
            'Diseño: proximidad para agrupar KPI relacionados; similitud de color y escala; contraste para jerarquía y estados; etiquetas y unidades explícitas. La calidad se muestra separada de los indicadores comerciales, sin ocultar sus operaciones.',
            'Desde la raíz y con el entorno existente: python -m src.cleaning; python -m src.hito3; python -m streamlit run app.py. Verificaciones automatizadas: python -m pytest -q.',
            'Los filtros afectan todos los gráficos y el CSV descargado. Sin resultados se muestra un mensaje; los promedios sin base no se presentan como cero. Los PDF describen el dataset completo y no varían con los filtros.',
            f'Integridad de la fuente: SHA-256 {digest}. El generador contrasta la copia preparada con el pipeline antes de producir informes.',
            'Limitaciones pendientes de validación: criterios contables, moneda del precio unitario, convenciones de fecha, mecanismo de faltantes y naturaleza de los negativos. El Hito 3 proporciona una entrega técnica para revisión académica; la decisión comercial exige estas confirmaciones.',
        ]),
    ]
    slides = [
        ('De datos a decisiones', ['Click&Buy Latam — Retail Analytics', 'Jorge Exequiel Lazarte y Juan Díaz · Introducción al Análisis de Datos', 'Pregunta: ¿dónde se concentra el negocio y qué debemos verificar antes de actuar?']),
        ('Una base trazable', [f'{len(raw)} registros originales → {len(data)} transacciones únicas.', f"{summary['duplicados_exactos']} copias retiradas · 80 categorías y 100 descuentos recuperados.", f"{k['review']} operaciones negativas conservadas. Los outliers se marcan, no se borran."]),
        ('Qué medimos', ['Monto entregado positivo y ticket de esos pedidos.', 'Cancelados/devueltos sobre todos los pedidos positivos del filtro.', 'Negativos en revisión: separados de los indicadores. El neto con ajustes es solo un escenario.']),
        ('El panorama comercial', [f"Entregado positivo: {money(k['delivered_usd'])} · {k['delivered']} pedidos.", f"Ticket entregado: {money(k['delivered_ticket'])}.", f"{top.Categoria}: {num(share)}% del monto entregado positivo. Concentración no equivale a rentabilidad."]),
        ('La tensión: calidad y resultados', [f"{k['lost']} cancelados/devueltos positivos: {num(k['lost_rate'])}% de pedidos positivos.", f"{k['review']} operaciones en revisión por {money(k['review_usd'])}; {review_delivered} constan como Entregado.", 'No afirmar reversiones, pérdidas o efectos de descuentos sin evidencia adicional.']),
        ('La propuesta', ['Primero: conciliar negativos y documentar el criterio de reconocimiento.', 'Después: investigar motivos de cancelación y disponibilidad por categoría.', 'Evaluar descuentos con A/B y canales con costos. Sin promesas de mejora no medidas.']),
        ('Demo y próximos pasos', ['Demostrar filtros, indicadores, categorías, canales y tabla de revisión.', 'Cambiar un filtro de estado y explicar cómo cambia el denominador.', 'Descargar operaciones y explicar el escenario. Cerrar con datos faltantes y plan de validación.']),
    ]
    reports = PROJECT_ROOT / 'reports'
    write_pdf(reports / 'informe_tecnico_final.pdf', pages)
    write_pdf(reports / 'presentacion_hito3.pdf', slides, slides=True)
    report_text = '\n\n'.join('## ' + title + '\n\n' + '\n\n'.join(paragraphs) for title, paragraphs in pages)
    (reports / 'informe_tecnico_final.md').write_text(report_text + '\n', encoding='utf-8')
    (reports / 'propuesta_estrategica.md').write_text('# Propuesta estratégica\n\n' + markdown_table(strategies()) + '\n\nRoles propuestos, no asignaciones efectivas. Definir metas y horizontes luego de validar la línea de base; no se prometen mejoras causales.\n', encoding='utf-8')
    script = '# Guion de defensa — Hito 3\n\nDuración sugerida: 8–10 minutos, ajustable a la consigna del docente.\n\n'
    for i, (title, paragraphs) in enumerate(slides, 1):
        script += f'## Diapositiva {i}: {title}\n\n' + '\n\n'.join(paragraphs) + '\n\n'
    script += 'La diapositiva 3 incluye GAT en el ángulo inferior izquierdo, junto al número de página, con tamaño 6 pt frente a 12 pt del número.\n'
    (reports / 'guion_presentacion.md').write_text(script, encoding='utf-8')
    status_table(data).to_csv(reports / 'hito3_indicadores_estado.csv', index=False, encoding='utf-8')
    assert sha256(raw_path.read_bytes()).hexdigest() == digest, 'Cambió el archivo original.'
    return k


if __name__ == '__main__':
    print(build_deliverables())
