"""Contrato de ingesta; los casos negativos usan copias temporales del CSV oficial."""

import csv
from hashlib import sha256
import io

import pandas as pd
import pytest

from src.ingestion import (
    DEFAULT_DATASET, EXPECTED_COLUMNS, PROJECT_ROOT, IngestionError, load_dataset,
)
from src.audit import audit_dataset


@pytest.fixture
def official_bytes():
    return (PROJECT_ROOT / DEFAULT_DATASET).read_bytes()


def write_copy(tmp_path, content):
    target = tmp_path / "copia_prueba.csv"
    target.write_bytes(content)
    return target


def test_load_preserves_source(official_bytes):
    frame = load_dataset()
    expected = pd.read_csv(io.BytesIO(official_bytes), encoding="utf-8", keep_default_na=False, na_values=[""])
    pd.testing.assert_frame_equal(frame, expected)
    rows = list(csv.reader(io.StringIO(official_bytes.decode("utf-8-sig"))))
    assert frame.shape == (len(rows) - 1, len(EXPECTED_COLUMNS))
    assert tuple(frame.columns) == EXPECTED_COLUMNS
    assert sha256((PROJECT_ROOT / DEFAULT_DATASET).read_bytes()).digest() == sha256(official_bytes).digest()


def test_relative_path_independent_of_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pd.testing.assert_frame_equal(load_dataset(DEFAULT_DATASET), load_dataset(PROJECT_ROOT / DEFAULT_DATASET))


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="No existe"):
        load_dataset(tmp_path / "ausente.csv")


def test_directory_rejected(tmp_path):
    with pytest.raises(IngestionError, match="archivo"):
        load_dataset(tmp_path)


def test_invalid_encoding(tmp_path, official_bytes):
    with pytest.raises(IngestionError, match="UTF-8"):
        load_dataset(write_copy(tmp_path, official_bytes + b"\xff"))


def test_utf8_bom(tmp_path, official_bytes):
    pd.testing.assert_frame_equal(load_dataset(write_copy(tmp_path, b"\xef\xbb\xbf" + official_bytes)), load_dataset())


@pytest.mark.parametrize("case", ["empty", "header_only", "missing_column", "extra_column", "duplicate_column", "reordered", "short_row", "long_row", "blank_row", "broken_quote"])
def test_invalid_structure(tmp_path, official_bytes, case):
    rows = list(csv.reader(io.StringIO(official_bytes.decode("utf-8-sig"))))[:2]
    if case == "empty":
        rows = []
    elif case == "header_only":
        rows = rows[:1]
    elif case == "missing_column":
        rows[0] = rows[0][:-1]
    elif case == "extra_column":
        rows[0].append("adicional")
    elif case == "duplicate_column":
        rows[0][-1] = rows[0][0]
    elif case == "reordered":
        rows[0][0], rows[0][1] = rows[0][1], rows[0][0]
    elif case == "short_row":
        rows[1].pop()
    elif case == "long_row":
        rows[1].append(rows[1][-1])
    elif case == "blank_row":
        rows.append([])
    buffer = io.StringIO(newline="")
    csv.writer(buffer).writerows(rows)
    content = buffer.getvalue()
    if case == "broken_quote":
        content += '"'
    with pytest.raises(IngestionError):
        load_dataset(write_copy(tmp_path, content.encode("utf-8")))


def test_read_error(tmp_path, monkeypatch, official_bytes):
    target = write_copy(tmp_path, official_bytes)
    def denied(self):
        raise PermissionError("Acceso denegado")
    monkeypatch.setattr(type(target), "read_bytes", denied)
    with pytest.raises(IngestionError, match="No se pudo leer"):
        load_dataset(target)


def test_audit_does_not_mutate_and_reconciles_counts():
    frame = load_dataset()
    before = frame.copy(deep=True)
    audit = audit_dataset(frame)
    pd.testing.assert_frame_equal(frame, before)
    counts = audit["matrix"].set_index("control")["filas_afectadas"]
    assert counts["duplicados_completos_excedentes"] == int(frame.duplicated().sum())
    assert counts["duplicados_clave_excedentes"] == int(frame.duplicated("ID_Transaccion").sum())
    assert audit["evaluable_rows"] + counts["montos_no_evaluables"] == len(frame)
    for column in frame:
        assert counts[f"nulos_{column}"] == int(frame[column].isna().sum())
    for check in audit["matrix"].itertuples():
        assert check.filas_afectadas == int(audit["masks"][check.control].sum())
