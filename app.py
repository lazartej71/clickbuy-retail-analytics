"""Dashboard ejecutivo local: ejecutar con python -m streamlit run app.py."""

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from src.cleaning import CLEAN_DATASET, load_clean_dataset
from src.ingestion import PROJECT_ROOT
from src.dashboard import (
    DIMENSIONS, eligible, filter_data, metrics, monthly_table, review_mask,
    segment_table, status_table, strategies,
)
from src.eda import num

st.set_page_config(page_title='Click&Buy | Retail Analytics', page_icon='🛒', layout='wide')
st.markdown('''<style>
.stApp {background:#f5f7fb; color:#14263d;}
h1,h2,h3 {letter-spacing:-.025em;}
[data-testid="stMetric"] {background:white;padding:1.1rem;border-radius:12px;border-top:3px solid #087f8c;}
[data-testid="stMetricLabel"] {font-size:1rem;}
[data-testid="stSidebar"] {background:#eaf0f7;}
</style>''', unsafe_allow_html=True)


@st.cache_data
def read_data(modified_ns, size):
    """Invalidar caché cuando cambia el archivo preparado."""
    return load_clean_dataset()


def chart(fig):
    fig.update_layout(template='plotly_white', font=dict(size=14, color='#14263d'),
                      margin=dict(l=16, r=16, t=35, b=20), paper_bgcolor='rgba(0,0,0,0)',
                      colorway=['#087f8c', '#254b78', '#e58945', '#775aa6'])
    st.plotly_chart(fig, width='stretch')


def usd(value):
    return 'Sin datos' if value is None else 'USD ' + num(value, 2)


source = PROJECT_ROOT / CLEAN_DATASET
if not source.exists():
    st.error('Falta el dataset preparado. Ejecutá `.venv\\Scripts\\python.exe -m src.cleaning` desde el repositorio.')
    st.stop()
try:
    data = read_data(source.stat().st_mtime_ns, source.stat().st_size)
except (ValueError, OSError, KeyError) as exc:
    st.error(f'No se pudo leer el dataset preparado: {exc}')
    st.stop()

st.caption('CLICK&BUY LATAM  /  RETAIL ANALYTICS')
st.title('De los pedidos a las decisiones')
st.write('Rendimiento comercial, estado de las operaciones y calidad de los datos en una misma vista.')

with st.sidebar:
    st.header('Explorar el negocio')
    st.caption('Todos los indicadores y descargas respetan estos filtros.')
    dates = st.date_input('Período', value=(data.Fecha.min().date(), data.Fecha.max().date()),
                          min_value=data.Fecha.min().date(), max_value=data.Fecha.max().date())
    labels = ['Categorías', 'Canales de venta', 'Métodos de pago', 'Estados del pedido']
    selections = {}
    for column, label in zip(DIMENSIONS, labels):
        options = sorted(data[column].dropna().unique())
        selections[column] = st.multiselect(label, options, default=options)
    st.divider()
    st.caption('Trabajo Práctico Integrador · Introducción al Análisis de Datos')
    st.caption('Jorge Exequiel Lazarte · Juan Díaz')

if len(dates) != 2:
    st.info('Seleccioná la fecha de inicio y fin del período.')
    st.stop()
filtered = filter_data(data, dates[0], dates[1], selections)
if filtered.empty:
    st.info('No hay operaciones para esta combinación de filtros. Ampliá el período o las selecciones.')
    st.stop()
k = metrics(filtered)
st.caption(f'{num(len(filtered), 0)} de {num(len(data), 0)} operaciones · {dates[0]:%d/%m/%Y} a {dates[1]:%d/%m/%Y} · Moneda: USD asumida por el campo del total')
cols = st.columns(4)
cols[0].metric('Monto entregado positivo', usd(k['delivered_usd']), help='Suma de totales de pedidos Entregado con cantidad positiva y monto no negativo. No equivale a utilidad ni a ingreso contable confirmado.')
cols[1].metric('Ticket de entregados', usd(k['delivered_ticket']), help='Monto entregado positivo dividido por número de pedidos entregados positivos; no es promedio de todos los estados.')
cols[2].metric('Cancelados / devueltos', 'Sin base' if k['lost_rate'] is None else num(k['lost_rate']) + ' %', help='Pedidos positivos Cancelado o Devuelto / todos los pedidos positivos del filtro. Si se filtra por estado, el denominador cambia.')
cols[3].metric('Operaciones en revisión', str(k['review']), help='Cantidad <= 0 o monto < 0. Se conservan y se muestran por separado; su causa no está confirmada.')

overview, channels, quality, decisions = st.tabs(['Panorama comercial', 'Canales y pagos', 'Calidad y operaciones', 'Decisiones y criterios'])
with overview:
    st.subheader('Cómo evoluciona el monto entregado')
    chart(px.line(monthly_table(filtered), x='Mes', y='Monto entregado (USD)', markers=True))
    left, right = st.columns(2)
    with left:
        st.subheader('Aporte por categoría')
        summary = segment_table(filtered, 'Categoria')
        chart(px.bar(summary, y='Categoria', x='monto_entregado_usd', orientation='h',
                     labels={'monto_entregado_usd': 'Monto entregado (USD)', 'Categoria': 'Categoría'}))
    with right:
        st.subheader('Montos por estado y revisión')
        chart(px.bar(status_table(filtered), x='Grupo', y='monto_usd',
                     labels={'Grupo': 'Estado / revisión', 'monto_usd': 'Monto registrado (USD)'}))
    st.caption('Los montos de cancelados y devueltos describen operaciones registradas; no prueban pérdida financiera. No se suman al monto entregado.')
    st.dataframe(summary, hide_index=True, width='stretch')

with channels:
    st.subheader('Comparar el ticket con su contexto')
    st.write('Estas comparaciones usan pedidos positivos de todos los estados seleccionados. El ticket aquí difiere del KPI de entregados.')
    group = st.radio('Agrupar por', ['Canal_Venta', 'Metodo_Pago'], format_func=lambda x: {'Canal_Venta': 'Canal de venta', 'Metodo_Pago': 'Método de pago'}[x], horizontal=True)
    summary = segment_table(filtered, group)
    a, b = st.columns(2)
    with a:
        chart(px.bar(summary, x=group, y='ticket_registrado_usd', labels={group: 'Grupo', 'ticket_registrado_usd': 'Ticket registrado (USD)'}))
    with b:
        chart(px.bar(summary, x=group, y='tasa_cancelacion_devolucion_pct', labels={group: 'Grupo', 'tasa_cancelacion_devolucion_pct': 'Cancelados/devueltos (%)'}))
    st.dataframe(summary, hide_index=True, width='stretch')
    st.info('Una diferencia observada no demuestra que el canal o el pago causen un cambio en el ticket. Faltan costos y comisiones para evaluar rentabilidad.')

with quality:
    st.subheader('Operaciones que necesitan contexto')
    st.write(f"{k['review']} operaciones conservadas, por {usd(k['review_usd'])}. No se cambia su signo ni su estado.")
    only_review = st.checkbox('Mostrar solo operaciones en revisión', value=True)
    displayed = filtered.loc[review_mask(filtered)] if only_review else filtered
    st.dataframe(displayed, hide_index=True, width='stretch')
    st.download_button('Descargar operaciones visibles', displayed.to_csv(index=False, date_format='%Y-%m-%d').encode('utf-8'),
                       file_name='clickbuy_operaciones_filtradas.csv', mime='text/csv')
    st.caption('Los indicadores IQR y Z-score provienen del Hito 1 y se calcularon sobre las 2.000 transacciones; no se recalculan al filtrar.')
    flags = [c for c in filtered if c.startswith(('Outlier_', 'Flag_'))]
    st.dataframe(filtered[flags].sum().rename('Filas marcadas').to_frame(), width='stretch')

with decisions:
    st.subheader('Acciones propuestas, evidencia por validar')
    st.dataframe(strategies(), hide_index=True, width='stretch')
    st.subheader('Escenario de sensibilidad: negativos como ajustes')
    st.write(f"Si todas las operaciones en revisión fueran ajustes imputables al período, el monto entregado más esos ajustes sería **{usd(k['hypothetical_net'])}**.")
    st.warning('Es un escenario, no un ingreso neto definitivo. Requiere confirmar los comprobantes, el período de imputación y si las devoluciones ya están reflejadas. No se conocen costos, impuestos ni comisiones.')
    with st.expander('Fórmulas y alcance de los indicadores', expanded=False):
        st.markdown('''- **Universo:** transacciones deduplicadas del dataset oficial, con los filtros visibles.
- **Monto entregado positivo:** suma de Monto_Total_USD con Estado_Pedido = Entregado, Cantidad > 0 y monto >= 0.
- **Ticket entregado:** ese monto / número de esas transacciones. Sin pedidos se muestra “Sin datos”.
- **Tasa cancelados/devueltos:** número de pedidos positivos en esos estados / todos los pedidos positivos seleccionados.
- **Revisión:** Cantidad <= 0 o monto < 0. No significa error confirmado.
- **Outlier:** indicador estadístico, no motivo automático de exclusión.
- **Fuente:** CSV oficial preparado por el pipeline de Hito 1. Descuentos y categorías imputados mantienen sus flags.
- **Límites:** no se mide margen ni causalidad. Las propuestas requieren validación con datos operativos adicionales.''')
    for filename, label in [('informe_tecnico_final.pdf', 'Descargar informe técnico'), ('presentacion_hito3.pdf', 'Descargar presentación')]:
        path = PROJECT_ROOT / 'reports' / filename
        if path.exists():
            st.download_button(label, path.read_bytes(), file_name=filename, mime='application/pdf')
    st.caption('Los documentos describen el dataset completo; no cambian con los filtros del tablero.')
