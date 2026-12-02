"""Pruebas de las funciones estadísticas del Hito 2."""

import numpy as np
import pandas as pd
import pytest

from src.cleaning import clean_dataset
from src.eda import (
    cramers_v, descriptive_table, eta_squared, key_figures, net_revenue, num,
    permutation_pvalue, render_findings, revenue_by_status, sales, skew_label,
)
from src.ingestion import load_dataset


@pytest.fixture(scope="module")
def clean():
    return clean_dataset(load_dataset()).data


def test_descriptive_table_matches_pandas(clean):
    table = descriptive_table(clean)
    col = clean["Monto_Total_USD"]
    assert table.loc["Monto_Total_USD", "media"] == pytest.approx(col.mean(), abs=1e-4)
    assert table.loc["Monto_Total_USD", "mediana"] == pytest.approx(col.median(), abs=1e-4)
    assert table.loc["Monto_Total_USD", "iqr"] == pytest.approx(col.quantile(0.75) - col.quantile(0.25), abs=1e-4)
    assert table.loc["Monto_Total_USD", "asimetria"] == pytest.approx(col.skew(), abs=1e-4)


def test_skew_labels():
    assert skew_label(0.2) == "aprox. simétrica"
    assert skew_label(0.7).startswith("moderada positiva")
    assert skew_label(-2).startswith("fuerte negativa")


def test_eta_squared_bounds():
    assert eta_squared([1, 1, 5, 5], ["a", "a", "b", "b"]) == pytest.approx(1.0)
    assert eta_squared([1, 5, 1, 5], ["a", "a", "b", "b"]) == pytest.approx(0.0)


def test_cramers_v_bounds():
    assert cramers_v(["a", "a", "b", "b"], ["x", "x", "y", "y"]) == pytest.approx(1.0)
    assert cramers_v(["a", "b", "a", "b"], ["x", "x", "y", "y"]) == pytest.approx(0.0)


def test_permutation_pvalue_detects_strong_effect():
    values = np.r_[np.zeros(30), np.ones(30) * 10] + np.linspace(0, 1, 60)
    groups = np.r_[["a"] * 30, ["b"] * 30]
    assert permutation_pvalue(eta_squared, values, groups, n=200) < 0.05


def test_revenue_split_is_complete(clean):
    table = revenue_by_status(clean)
    assert table["pedidos"].sum() == len(clean)
    assert table["monto_usd"].sum() == pytest.approx(clean["Monto_Total_USD"].sum(), abs=0.05)
    assert net_revenue(clean) < sales(clean)["Monto_Total_USD"].sum()


def test_findings_are_data_driven(clean):
    figures = key_figures(clean)
    text = render_findings(clean)
    assert figures["top_categoria"] in text
    assert text.count("## ") >= 5
    assert figures["eta2_canal"] < 0.01 and figures["p_canal"] > 0.05


def test_number_format():
    assert num(1234567.891, 2) == "1.234.567,89"
    assert num(0.5, 1) == "0,5"
