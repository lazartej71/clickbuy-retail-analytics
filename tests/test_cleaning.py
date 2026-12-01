"""Pruebas del pipeline de preparación (Hito 1) sobre el CSV oficial y casos sintéticos mínimos."""

import pandas as pd
import pytest

from src.cleaning import (
    OUTPUT_COLUMNS, CleaningError, clean_dataset, iqr_bounds, normalize_text,
    parse_dates, parse_prices, reconciliation_gap,
)
from src.ingestion import load_dataset


@pytest.fixture(scope="module")
def raw():
    return load_dataset()


@pytest.fixture(scope="module")
def result(raw):
    return clean_dataset(raw)


def test_original_not_modified(raw):
    before = raw.copy(deep=True)
    clean_dataset(raw)
    pd.testing.assert_frame_equal(raw, before)


def test_rows_and_unique_key(raw, result):
    df = result.data
    assert result.summary["filas_iniciales"] == len(raw)
    assert len(df) == raw["ID_Transaccion"].nunique()
    assert df["ID_Transaccion"].is_unique
    assert list(df.columns) == OUTPUT_COLUMNS


def test_no_nulls_and_types(result):
    df = result.data
    assert df.isna().sum().sum() == 0
    assert pd.api.types.is_datetime64_any_dtype(df["Fecha"])
    assert pd.api.types.is_float_dtype(df["Precio_Unitario"])
    assert pd.api.types.is_integer_dtype(df["Cantidad"])
    assert df["Fecha"].dt.year.eq(2025).all()


def test_category_imputation_consistent_with_product(result):
    df = result.data
    assert df.groupby("Producto")["Categoria"].nunique().eq(1).all()
    assert df["Flag_Categoria_Imputada"].sum() == result.summary["categorias_imputadas"] > 0


def test_discount_imputation_reconciles(result):
    df = result.data
    assert set(df["Descuento_Pct"].round(2).unique()) <= {0.0, 0.05, 0.1, 0.15, 0.2}
    assert reconciliation_gap(df).le(0.01).all()
    assert result.summary["descuento_implicito_coincide"] == result.summary["descuentos_imputados"]


def test_negative_quantities_kept_and_flagged(raw, result):
    df = result.data
    negatives = df["Cantidad"] < 0
    assert negatives.sum() > 0
    assert df["Flag_Cantidad_Negativa"].equals(negatives)
    assert (df.loc[negatives, "Monto_Total_USD"] < 0).all()


def test_outlier_flags_match_summary(result):
    for row in result.outliers.itertuples():
        assert result.data[f"Outlier_IQR_{row.variable}"].sum() == row.outliers_iqr
        assert result.data[f"Outlier_Z_{row.variable}"].sum() == row.outliers_z


def test_nulls_table_balances(result):
    table = result.nulls
    assert (table["nulos_iniciales"] - table["nulos_finales"]).equals(table["nulos_corregidos"])
    assert table["nulos_finales"].sum() == 0


def test_helpers():
    assert normalize_text("  Sitio   Web ") == "Sitio Web"
    dates, dmy = parse_dates(pd.Series(["2025-03-01", "13/02/2025"]))
    assert dates.tolist() == [pd.Timestamp("2025-03-01"), pd.Timestamp("2025-02-13")] and dmy == 1
    prices, symbols = parse_prices(pd.Series(["$10.50", "3"]))
    assert prices.tolist() == [10.5, 3.0] and symbols == 1
    assert iqr_bounds(pd.Series([1, 2, 3, 4, 5])) == (-1.0, 7.0)


def test_invalid_inputs_raise():
    with pytest.raises(CleaningError):
        parse_dates(pd.Series(["2025/31/12"]))
    with pytest.raises(CleaningError):
        parse_prices(pd.Series(["10,50 USD"]))


def test_contradictory_duplicates_raise(raw):
    broken = pd.concat([raw.head(1), raw.head(1).assign(Cantidad=99)], ignore_index=True)
    with pytest.raises(CleaningError):
        clean_dataset(broken)
