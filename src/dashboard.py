"""Indicadores del Hito 3: universos explícitos y escenarios, sin reclasificar datos."""

import pandas as pd

LOST = ['Cancelado', 'Devuelto']
DIMENSIONS = ['Categoria', 'Canal_Venta', 'Metodo_Pago', 'Estado_Pedido']


def filter_data(df, start, end, selections):
    """Fechas inclusivas y listas explícitas; una lista vacía produce cero filas."""
    mask = df.Fecha.between(pd.Timestamp(start), pd.Timestamp(end))
    for column, values in selections.items():
        if column not in DIMENSIONS:
            raise ValueError(f'Filtro no permitido: {column}')
        mask &= df[column].isin(values)
    return df.loc[mask].copy()


def review_mask(df):
    """Separar cantidades no positivas o importes negativos, sin inferir su causa."""
    return df.Cantidad.le(0) | df.Monto_Total_USD.lt(0)


def eligible(df):
    """Operaciones positivas para comparar pedidos; conserva todos los estados."""
    return df.loc[~review_mask(df)]


def metrics(df):
    """KPI del subconjunto filtrado. Neto hipotético separado del monto entregado."""
    positive = eligible(df)
    delivered = positive.loc[positive.Estado_Pedido.eq('Entregado')]
    lost = positive.loc[positive.Estado_Pedido.isin(LOST)]
    review = df.loc[review_mask(df)]
    delivered_amount = float(delivered.Monto_Total_USD.sum())
    review_amount = float(review.Monto_Total_USD.sum())
    return dict(rows=len(df), positive=len(positive), delivered=len(delivered),
                delivered_usd=delivered_amount,
                delivered_ticket=float(delivered.Monto_Total_USD.mean()) if len(delivered) else None,
                lost=len(lost), lost_usd=float(lost.Monto_Total_USD.sum()),
                lost_rate=100 * len(lost) / len(positive) if len(positive) else None,
                review=len(review), review_usd=review_amount,
                hypothetical_net=delivered_amount + review_amount,
                pending_usd=float(positive.loc[positive.Estado_Pedido.eq('En Tránsito'), 'Monto_Total_USD'].sum()))


def segment_table(df, column):
    """Comparaciones sobre pedidos positivos; tasas sobre todos sus estados."""
    data = eligible(df).assign(
        entregado=lambda d: d.Estado_Pedido.eq('Entregado'),
        cancelado_devuelto=lambda d: d.Estado_Pedido.isin(LOST))
    table = data.groupby(column).agg(
        pedidos=('ID_Transaccion', 'size'), ticket_registrado_usd=('Monto_Total_USD', 'mean'),
        cancelados_devueltos=('cancelado_devuelto', 'sum'))
    delivered = data.loc[data.entregado].groupby(column).Monto_Total_USD.sum()
    table['monto_entregado_usd'] = delivered.reindex(table.index, fill_value=0)
    table['tasa_cancelacion_devolucion_pct'] = 100 * table.cancelados_devueltos / table.pedidos
    return table.reset_index().sort_values('monto_entregado_usd', ascending=False)


def status_table(df):
    """Partición exhaustiva; las operaciones en revisión no se duplican por estado."""
    labels = df.Estado_Pedido.where(~review_mask(df), 'En revisión (signos)')
    return df.groupby(labels.rename('Grupo')).Monto_Total_USD.agg(pedidos='size', monto_usd='sum').reset_index()


def monthly_table(df):
    """Serie de entregados positivos; incluye meses sin entregas dentro del filtro."""
    if df.empty:
        return pd.DataFrame(columns=['Mes', 'Monto entregado (USD)'])
    data = eligible(df)
    data = data.loc[data.Estado_Pedido.eq('Entregado')]
    monthly = data.groupby(data.Fecha.dt.to_period('M')).Monto_Total_USD.sum()
    periods = pd.period_range(df.Fecha.min(), df.Fecha.max(), freq='M')
    monthly = monthly.reindex(periods, fill_value=0)
    return pd.DataFrame({'Mes': periods.astype(str), 'Monto entregado (USD)': monthly.values})


def strategies():
    """Propuestas a validar, sin inventar objetivos cuantitativos o resultados causales."""
    return pd.DataFrame([
        ['1', 'Resolver operaciones con signos negativos', 'Finanzas y operaciones',
         'Cruzar con comprobantes y movimientos de pago antes de reconocer ingresos.',
         'Operaciones revisadas / operaciones pendientes'],
        ['2', 'Investigar cancelaciones y devoluciones', 'Operaciones',
         'Relevar motivos por categoría y etapa logística; priorizar por monto y frecuencia.',
         'Tasa de cancelación/devolución y monto asociado'],
        ['3', 'Proteger disponibilidad en categorías de mayor monto', 'Comercial',
         'Contrastar concentración de entregas con stock, costos y nivel de servicio.',
         'Pedidos entregados y quiebres de stock (dato a incorporar)'],
        ['4', 'Evaluar descuentos con un experimento', 'Comercial y analítica',
         'Diseñar prueba A/B con conversión y margen; la correlación actual no mide causalidad.',
         'Conversión y margen incremental (datos a incorporar)'],
        ['5', 'Comparar canales y pagos con sus costos', 'Finanzas',
         'Incorporar comisiones y costos logísticos antes de recomendar migraciones de canal.',
         'Contribución por pedido (dato a incorporar)'],
    ], columns=['Prioridad', 'Acción', 'Responsable sugerido', 'Próximo paso', 'Seguimiento'])
