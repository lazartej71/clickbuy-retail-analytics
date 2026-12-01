"""Preparación reproducible (Data Wrangling) del CSV oficial de Click&Buy Latam.

Parte del DataFrame entregado por ``src.ingestion.load_dataset`` y devuelve una
copia limpia junto con un registro trazable de cada transformación. Nunca
modifica el archivo de ``data/raw/``: los resultados se escriben en
``data/processed/`` y ``reports/``.

Decisiones principales (justificadas en la ficha técnica y el notebook 02):

1. Normalización de textos: Unicode NFC, sin espacios extremos ni repetidos.
2. Deduplicación: copias exactas y luego por clave primaria ``ID_Transaccion``
   (se conserva la primera aparición). Si una clave repetida tuviera atributos
   contradictorios se detiene el proceso en lugar de elegir una versión.
3. Fechas: se parsean explícitamente ``AAAA-MM-DD`` y ``DD/MM/AAAA``.
4. Precios: se elimina el ``$`` inicial y se convierten a número.
5. ``Categoria`` nula: moda de la categoría del mismo ``Producto``.
6. ``Descuento_Pct`` nulo: moda global, validada con la conciliación de montos.
7. Outliers: se detectan con IQR (1,5) y Z-score (|z| > 3) y se marcan; no se eliminan.
8. Cantidades negativas: se conservan y se marcan para el análisis de ingresos netos.
"""

from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata

import numpy as np
import pandas as pd

from src.audit import markdown_table
from src.ingestion import DEFAULT_DATASET, PROJECT_ROOT, load_dataset

KEY = "ID_Transaccion"
TEXT_COLUMNS = ["ID_Transaccion", "ID_Cliente", "Categoria", "Producto",
                "Metodo_Pago", "Canal_Venta", "Estado_Pedido"]
OUTLIER_COLUMNS = ["Precio_Unitario", "Cantidad", "Monto_Total_USD"]
IQR_FACTOR = 1.5
Z_THRESHOLD = 3.0
TOLERANCE_USD = 0.01
CLEAN_DATASET = Path("data/processed/ecommerce_retail_limpio.csv")
OUTPUT_COLUMNS = [
    "ID_Transaccion", "Fecha", "Anio_Mes", "ID_Cliente", "Categoria", "Producto",
    "Precio_Unitario", "Cantidad", "Descuento_Pct", "Monto_Bruto_USD", "Descuento_USD",
    "Monto_Total_USD", "Metodo_Pago", "Canal_Venta", "Estado_Pedido",
    "Flag_Cantidad_Negativa", "Flag_Categoria_Imputada", "Flag_Descuento_Imputado",
    "Outlier_IQR_Precio_Unitario", "Outlier_IQR_Cantidad", "Outlier_IQR_Monto_Total_USD",
    "Outlier_Z_Precio_Unitario", "Outlier_Z_Cantidad", "Outlier_Z_Monto_Total_USD",
]


class CleaningError(ValueError):
    """Los datos no permiten aplicar una regla de limpieza de forma segura."""


@dataclass
class CleaningResult:
    """Dataset limpio y evidencias de cada transformación."""

    data: pd.DataFrame
    log: pd.DataFrame
    nulls: pd.DataFrame
    outliers: pd.DataFrame
    summary: dict


def normalize_text(value):
    """NFC, sin espacios extremos y con espacios internos colapsados."""
    if pd.isna(value):
        return value
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(value))).strip()


def parse_dates(series: pd.Series) -> tuple[pd.Series, int]:
    """Parsear ISO y DD/MM/AAAA explícitamente; error si queda alguna sin interpretar."""
    text = series.astype("string")
    iso = text.str.fullmatch(r"\d{4}-\d{2}-\d{2}", na=False)
    dmy = text.str.fullmatch(r"\d{2}/\d{2}/\d{4}", na=False)
    parsed = pd.to_datetime(text.where(iso), format="%Y-%m-%d", errors="coerce").combine_first(
        pd.to_datetime(text.where(dmy), format="%d/%m/%Y", errors="coerce"))
    invalid = parsed.isna()
    if invalid.any():
        raise CleaningError(f"Fechas no interpretables: {series[invalid].tolist()[:5]}")
    return parsed, int(dmy.sum())


def parse_prices(series: pd.Series) -> tuple[pd.Series, int]:
    """Quitar un '$' inicial y convertir a número; error si el formato no es reconocible."""
    text = series.astype("string").str.strip()
    valid = text.str.fullmatch(r"\$?\d+(?:\.\d+)?", na=False)
    if not valid.all():
        raise CleaningError(f"Precios no interpretables: {series[~valid].tolist()[:5]}")
    with_symbol = int(text.str.startswith("$").sum())
    return text.str.removeprefix("$").astype(float), with_symbol


def iqr_bounds(series: pd.Series, factor: float = IQR_FACTOR) -> tuple[float, float]:
    """Límites de Tukey: Q1 − k·IQR y Q3 + k·IQR."""
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    return float(q1 - factor * iqr), float(q3 + factor * iqr)


def zscores(series: pd.Series) -> pd.Series:
    """Z-score poblacional; cero si la variable es constante."""
    std = series.std(ddof=0)
    return (series - series.mean()) / std if std else pd.Series(0.0, index=series.index)


def reconciliation_gap(df: pd.DataFrame) -> pd.Series:
    """|total − precio × cantidad × (1 − descuento)| para cada fila."""
    expected = df["Precio_Unitario"] * df["Cantidad"] * (1 - df["Descuento_Pct"])
    return (df["Monto_Total_USD"] - expected).abs()


def clean_dataset(raw: pd.DataFrame) -> CleaningResult:
    """Aplicar el pipeline completo sobre una copia del DataFrame original."""
    df = raw.copy(deep=True)
    initial_rows, initial_cols = df.shape
    nulls_before = df.isna().sum()
    log = []

    def record(step, variable, action, rows, justification):
        log.append({"paso": len(log) + 1, "etapa": step, "variable": variable, "accion": action,
                    "filas_afectadas": int(rows), "justificacion": justification})

    # 1. Normalización de strings (antes de deduplicar para no ocultar copias).
    for col in TEXT_COLUMNS:
        normalized = df[col].map(normalize_text)
        changed = (normalized.ne(df[col]) & df[col].notna()).sum()
        df[col] = normalized.astype("string")
        record("Normalización de strings", col, "Unicode NFC, trim y espacios internos colapsados", changed,
               "Evita que variantes tipográficas fragmenten grupos y claves.")

    # 2. Deduplicación: copias exactas y luego por clave primaria.
    exact = df.duplicated()
    df = df.loc[~exact]
    record("Deduplicación", "Todas", "Eliminación de copias exactas (se conserva la primera)", exact.sum(),
           "Las filas idénticas duplican ventas e inflan el ticket promedio.")
    repeated = df[KEY].duplicated(keep=False)
    if repeated.any():
        conflicts = df.loc[repeated].groupby(KEY).nunique(dropna=False).gt(1).any(axis=1)
        if conflicts.any():
            raise CleaningError(f"Claves con atributos contradictorios: {conflicts[conflicts].index.tolist()[:5]}")
    by_key = df[KEY].duplicated()
    df = df.loc[~by_key].reset_index(drop=True)
    record("Deduplicación", KEY, "Eliminación de repeticiones de la clave primaria", by_key.sum(),
           "La clave debe ser única; no había versiones contradictorias.")
    if not df[KEY].is_unique:
        raise CleaningError("La clave primaria sigue sin ser única.")

    # 3. Parseo de fechas con formatos mezclados.
    df["Fecha"], dmy_rows = parse_dates(df["Fecha"])
    record("Parseo de fechas", "Fecha", "AAAA-MM-DD y DD/MM/AAAA a datetime64", dmy_rows,
           "Formatos mezclados impiden ordenar y agrupar por período; se adopta DD/MM por el patrón observado (días > 12).")

    # 4. Precios con símbolo monetario.
    df["Precio_Unitario"], symbol_rows = parse_prices(df["Precio_Unitario"])
    record("Conversión de tipos", "Precio_Unitario", "Quitar '$' y convertir texto a float", symbol_rows,
           "El símbolo vuelve textual la columna y bloquea cualquier cálculo; se asume USD como el total.")

    # 5. Imputación de Categoria por moda condicionada al Producto.
    mapping = df.dropna(subset=["Categoria"]).groupby("Producto")["Categoria"].agg(lambda s: s.mode().iloc[0])
    purity = df.dropna(subset=["Categoria"]).groupby("Producto")["Categoria"].nunique()
    missing_cat = df["Categoria"].isna()
    df["Categoria"] = df["Categoria"].fillna(df["Producto"].map(mapping)).astype("string")
    record("Imputación de nulos", "Categoria", "Moda de la categoría dentro del mismo Producto",
           missing_cat.sum() - df["Categoria"].isna().sum(),
           f"Variable categórica (no admite media/mediana). {int((purity == 1).sum())} de {len(purity)} productos "
           "tienen una única categoría observada, por lo que la moda condicional reconstruye el valor.")

    # 6. Imputación de Descuento_Pct por moda global, validada por conciliación.
    missing_disc = df["Descuento_Pct"].isna()
    implied = (1 - df["Monto_Total_USD"] / (df["Precio_Unitario"] * df["Cantidad"])).round(2)
    discount_mode = float(df["Descuento_Pct"].mode().iloc[0])
    discount_mean = float(df["Descuento_Pct"].mean())
    discount_median = float(df["Descuento_Pct"].median())
    df["Descuento_Pct"] = df["Descuento_Pct"].fillna(discount_mode)
    implied_matches = int((implied[missing_disc] == discount_mode).sum())
    record("Imputación de nulos", "Descuento_Pct", f"Moda global ({discount_mode:.2f})", missing_disc.sum(),
           f"Variable discreta de 5 niveles. Media ({discount_mean:.4f}) y mediana ({discount_median:.2f}) "
           f"generan valores que no concilian con el monto. El descuento implícito coincide con la moda "
           f"en {implied_matches} de {int(missing_disc.sum())} filas.")

    # 7. Verificación aritmética posterior a la imputación.
    gap = reconciliation_gap(df)
    discrepant = int((gap > TOLERANCE_USD).sum())
    record("Validación", "Monto_Total_USD", f"Conciliación precio × cantidad × (1 − descuento) ≤ USD {TOLERANCE_USD}",
           discrepant, "Comprueba que las conversiones e imputaciones son coherentes con el total registrado.")

    # 8. Variables derivadas y tipos finales.
    df["Cantidad"] = df["Cantidad"].astype("int64")
    df["Anio_Mes"] = df["Fecha"].dt.strftime("%Y-%m")
    df["Monto_Bruto_USD"] = (df["Precio_Unitario"] * df["Cantidad"]).round(2)
    df["Descuento_USD"] = (df["Monto_Bruto_USD"] - df["Monto_Total_USD"]).round(2)
    df["Flag_Cantidad_Negativa"] = df["Cantidad"] < 0
    df["Flag_Categoria_Imputada"] = missing_cat.to_numpy()
    df["Flag_Descuento_Imputado"] = missing_disc.to_numpy()
    record("Variables derivadas", "Anio_Mes, Monto_Bruto_USD, Descuento_USD", "Columnas calculadas para el EDA",
           len(df), "Facilitan el análisis temporal y del efecto del descuento sin alterar las variables originales.")
    record("Marcado", "Cantidad", "Flag_Cantidad_Negativa (se conservan las filas)", df["Flag_Cantidad_Negativa"].sum(),
           "Montos negativos coherentes con la cantidad: posibles reversiones. Se aíslan para el cálculo de ingresos netos.")

    # 9. Outliers: IQR y Z-score, solo marcado.
    outlier_rows = []
    for col in OUTLIER_COLUMNS:
        low, high = iqr_bounds(df[col])
        iqr_mask = (df[col] < low) | (df[col] > high)
        z_mask = zscores(df[col]).abs() > Z_THRESHOLD
        df[f"Outlier_IQR_{col}"] = iqr_mask
        df[f"Outlier_Z_{col}"] = z_mask
        outlier_rows.append({"variable": col, "limite_inferior_iqr": round(low, 2), "limite_superior_iqr": round(high, 2),
                             "outliers_iqr": int(iqr_mask.sum()), "outliers_z": int(z_mask.sum()),
                             "minimo": float(df[col].min()), "maximo": float(df[col].max())})
        record("Outliers", col, f"Marcado IQR (k={IQR_FACTOR}) y Z-score (|z|>{Z_THRESHOLD:g})",
               int((iqr_mask | z_mask).sum()),
               "Se marcan y no se eliminan: son importes posibles (precio alto × varias unidades o reversiones).")
    outliers = pd.DataFrame(outlier_rows)

    df = df[OUTPUT_COLUMNS]
    nulls = pd.DataFrame({"nulos_iniciales": nulls_before,
                          "nulos_finales": df.reindex(columns=nulls_before.index).isna().sum()})
    nulls["nulos_corregidos"] = nulls["nulos_iniciales"] - nulls["nulos_finales"]
    summary = {
        "filas_iniciales": initial_rows, "columnas_iniciales": initial_cols,
        "filas_finales": len(df), "columnas_finales": df.shape[1],
        "filas_eliminadas": initial_rows - len(df),
        "duplicados_exactos": int(exact.sum()), "duplicados_clave": int(by_key.sum()),
        "nulos_iniciales": int(nulls["nulos_iniciales"].sum()), "nulos_finales": int(df.isna().sum().sum()),
        "fechas_dmy_convertidas": dmy_rows, "precios_con_simbolo": symbol_rows,
        "categorias_imputadas": int(missing_cat.sum()), "descuentos_imputados": int(missing_disc.sum()),
        "moda_descuento": discount_mode, "media_descuento": discount_mean, "mediana_descuento": discount_median,
        "descuento_implicito_coincide": implied_matches,
        "montos_discrepantes": discrepant, "cantidades_negativas": int(df["Flag_Cantidad_Negativa"].sum()),
        "fecha_minima": df["Fecha"].min().date().isoformat(), "fecha_maxima": df["Fecha"].max().date().isoformat(),
    }
    return CleaningResult(df, pd.DataFrame(log), nulls.rename_axis("variable").reset_index(), outliers, summary)


def render_quality_sheet(result: CleaningResult) -> str:
    """Ficha técnica de calidad (Hito 1, entregable 3)."""
    s = result.summary
    nulls = result.nulls[result.nulls["nulos_iniciales"] > 0]
    transformed = pd.DataFrame([
        ("ID_Transaccion", "texto", "texto (clave única)", "Deduplicación por clave primaria"),
        ("Fecha", "texto con 2 formatos", "datetime (AAAA-MM-DD)", "Parseo explícito de ISO y DD/MM/AAAA"),
        ("Precio_Unitario", "texto con '$'", "float (USD)", "Eliminación del símbolo y conversión"),
        ("Categoria", "texto con nulos", "texto sin nulos", "Moda condicionada al Producto"),
        ("Descuento_Pct", "float con nulos", "float sin nulos", "Moda global validada por conciliación"),
        ("Textos (7 columnas)", "texto", "texto normalizado", "NFC, trim y espacios colapsados"),
        ("Anio_Mes", "—", "texto AAAA-MM", "Nueva: período de la venta"),
        ("Monto_Bruto_USD", "—", "float", "Nueva: precio × cantidad"),
        ("Descuento_USD", "—", "float", "Nueva: bruto − total"),
        ("Flag_* / Outlier_*", "—", "booleano", "Nuevas: trazabilidad de imputaciones, negativos y outliers"),
    ], columns=["Variable", "Tipo original", "Tipo final", "Transformación"])
    return f"""# Ficha técnica de calidad — Click&Buy Latam

Hito 1: Ingesta, Auditoría y Preparación de Datos. Generada por `src/cleaning.py`
a partir de `data/raw/unidad6-grupo1-ecommerce-retail.csv` (el archivo original no se modifica).
Salida: `{CLEAN_DATASET.as_posix()}`.

## Resumen

| Indicador | Valor |
| --- | --- |
| Filas iniciales | {s['filas_iniciales']} |
| Filas finales | {s['filas_finales']} |
| Filas eliminadas | {s['filas_eliminadas']} ({s['duplicados_exactos']} copias exactas + {s['duplicados_clave']} por clave) |
| Columnas iniciales / finales | {s['columnas_iniciales']} / {s['columnas_finales']} |
| Nulos iniciales / finales | {s['nulos_iniciales']} / {s['nulos_finales']} |
| Fechas DD/MM/AAAA convertidas | {s['fechas_dmy_convertidas']} |
| Precios con símbolo '$' convertidos | {s['precios_con_simbolo']} |
| Montos que no concilian tras la limpieza | {s['montos_discrepantes']} |
| Cantidades negativas conservadas y marcadas | {s['cantidades_negativas']} |
| Período cubierto | {s['fecha_minima']} a {s['fecha_maxima']} |

Los nulos iniciales se cuentan sobre las {s['filas_iniciales']} filas originales (incluidas las copias).
{s['categorias_imputadas'] + s['descuentos_imputados']} se corrigieron por imputación y
{s['nulos_iniciales'] - s['categorias_imputadas'] - s['descuentos_imputados']} desaparecieron al eliminar duplicados.

## Nulos corregidos

{markdown_table(nulls)}

- **Categoria ({s['categorias_imputadas']} filas imputadas):** es categórica, por lo que media y mediana no
  aplican. Cada producto pertenece siempre a una sola categoría, así que se imputa la **moda de la
  categoría dentro del mismo producto**. La regla reconstruye el valor en lugar de estimarlo.
- **Descuento_Pct ({s['descuentos_imputados']} filas imputadas):** se usa la **moda global ({s['moda_descuento']:.2f})**.
  La variable solo toma 5 valores (0, 5, 10, 15 y 20 %). La media ({s['media_descuento']:.4f}) generaría un valor
  inexistente y la mediana ({s['mediana_descuento']:.2f}) no coincide con el monto registrado. El descuento
  implícito en el total (1 − total / (precio × cantidad)) es igual a la moda en
  {s['descuento_implicito_coincide']} de {s['descuentos_imputados']} filas, lo que confirma la elección.
- **Mecanismo de ausencia:** la categoría faltante es recuperable desde el producto (variable observada),
  compatible con un mecanismo MAR. En el descuento, el valor implícito indica que el faltante corresponde
  a "sin descuento" no registrado. No se afirma un mecanismo MNAR, porque no hay evidencia de que la
  ausencia dependa del propio valor no observado.

## Variables transformadas

{markdown_table(transformed)}

## Outliers (detección; no se eliminan)

{markdown_table(result.outliers)}

IQR usa los límites de Tukey (k = {IQR_FACTOR}) y Z-score marca |z| > {Z_THRESHOLD:g}. Los valores altos de
`Monto_Total_USD` corresponden a productos caros comprados en varias unidades, y los negativos a las
cantidades −1. Todos concilian con la fórmula, por lo que son registros comercialmente posibles: se
**marcan** con columnas `Outlier_*` y quedan para el EDA en lugar de borrarse.

## Registro de transformaciones

{markdown_table(result.log)}

## Supuestos a confirmar

1. Las fechas `DD/MM/AAAA` se leen día/mes, por coherencia con los registros cuyo día es mayor que 12.
2. `Precio_Unitario` está en USD, igual que `Monto_Total_USD`.
3. Las cantidades −1 con monto negativo representan reversiones. Se conservan para que el EDA defina
   los ingresos netos por estado del pedido.
"""


def write_outputs(result: CleaningResult) -> Path:
    """Guardar dataset limpio, ficha técnica y registros. Devuelve la ruta del CSV limpio."""
    target = PROJECT_ROOT / CLEAN_DATASET
    target.parent.mkdir(parents=True, exist_ok=True)
    result.data.to_csv(target, index=False, encoding="utf-8", date_format="%Y-%m-%d")
    reports = PROJECT_ROOT / "reports"
    (reports / "ficha_tecnica_calidad.md").write_text(render_quality_sheet(result), encoding="utf-8")
    result.log.to_csv(reports / "registro_transformaciones.csv", index=False, encoding="utf-8")
    result.outliers.to_csv(reports / "outliers_resumen.csv", index=False, encoding="utf-8")
    return target


def load_clean_dataset(path: str | Path = CLEAN_DATASET) -> pd.DataFrame:
    """Leer el CSV limpio restaurando tipos (fecha y booleanos)."""
    source = Path(path)
    source = source if source.is_absolute() else PROJECT_ROOT / source
    df = pd.read_csv(source, encoding="utf-8", parse_dates=["Fecha"])
    flags = [c for c in df.columns if c.startswith(("Flag_", "Outlier_"))]
    df[flags] = df[flags].astype(bool)
    return df


if __name__ == "__main__":
    outcome = clean_dataset(load_dataset(DEFAULT_DATASET))
    path = write_outputs(outcome)
    print(f"{outcome.summary['filas_iniciales']} → {outcome.summary['filas_finales']} filas. Dataset limpio: {path}")
