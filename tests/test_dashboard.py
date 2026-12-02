"""Indicadores y flujos de interfaz verificados con el dataset oficial."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.cleaning import clean_dataset
from src.ingestion import PROJECT_ROOT, load_dataset
from src.dashboard import filter_data, metrics, segment_table, status_table, monthly_table, review_mask


@pytest.fixture(scope='module')
def data():
    return clean_dataset(load_dataset()).data


def test_metrics_denominators_and_partition(data):
    k = metrics(data)
    delivered = data.loc[(data.Cantidad > 0) & (data.Monto_Total_USD >= 0) & data.Estado_Pedido.eq('Entregado')]
    assert k['delivered_usd'] == pytest.approx(delivered.Monto_Total_USD.sum())
    assert k['delivered_ticket'] == pytest.approx(delivered.Monto_Total_USD.mean())
    assert k['positive'] + k['review'] == len(data)
    assert k['lost_rate'] == pytest.approx(100*k['lost']/k['positive'])
    partition = status_table(data)
    assert partition.pedidos.sum() == len(data)
    assert partition.monto_usd.sum() == pytest.approx(data.Monto_Total_USD.sum())


def test_state_filter_changes_denominator(data):
    filtered = filter_data(data, data.Fecha.min(), data.Fecha.max(), {'Estado_Pedido': ['Cancelado']})
    k = metrics(filtered)
    assert k['lost_rate'] == 100
    assert k['delivered_usd'] == 0
    assert k['delivered_ticket'] is None


def test_empty_filters_and_dates(data):
    empty = filter_data(data, data.Fecha.min(), data.Fecha.max(), {'Categoria': []})
    assert empty.empty
    assert metrics(empty)['lost_rate'] is None
    assert metrics(empty)['delivered_ticket'] is None
    assert monthly_table(empty).empty
    day = data.Fecha.min()
    assert len(filter_data(data, day, day, {})) == data.Fecha.eq(day).sum()


def test_group_and_month_totals(data):
    total = metrics(data)['delivered_usd']
    for col in ['Categoria', 'Canal_Venta', 'Metodo_Pago']:
        assert segment_table(data, col).monto_entregado_usd.sum() == pytest.approx(total)
    assert monthly_table(data)['Monto entregado (USD)'].sum() == pytest.approx(total)


def test_negative_only_and_no_mutation(data):
    original = data.copy(deep=True)
    negative = data.loc[review_mask(data)]
    k = metrics(negative)
    assert k['positive'] == 0 and k['review'] == len(negative)
    assert k['lost_rate'] is None and k['delivered_ticket'] is None
    assert k['hypothetical_net'] == pytest.approx(negative.Monto_Total_USD.sum())
    pd.testing.assert_frame_equal(original, data)


def test_app_default_and_empty_selection():
    app = AppTest.from_file(str(PROJECT_ROOT / 'app.py'), default_timeout=30).run()
    assert not app.exception
    assert len(app.metric) == 4
    app.multiselect[0].set_value([]).run()
    assert not app.exception
    assert any('No hay operaciones' in item.value for item in app.info)


def test_app_state_filter_and_quality_toggle():
    app = AppTest.from_file(str(PROJECT_ROOT / 'app.py'), default_timeout=30).run()
    app.multiselect[3].set_value(['Cancelado']).run()
    assert not app.exception
    assert app.metric[2].value == '100,0 %'
    assert app.metric[1].value == 'Sin datos'
    app.checkbox[0].set_value(False).run()
    app.radio[0].set_value('Metodo_Pago').run()
    assert not app.exception


def test_pdf_deliverables_and_required_slide_mark():
    from pypdf import PdfReader
    report = PdfReader(PROJECT_ROOT / 'reports/informe_tecnico_final.pdf')
    slides = PdfReader(PROJECT_ROOT / 'reports/presentacion_hito3.pdf')
    assert len(report.pages) == 6
    assert len(slides.pages) == 7
    assert 'GAT' in slides.pages[2].extract_text()
    assert all(page.extract_text().strip() for page in report.pages)
