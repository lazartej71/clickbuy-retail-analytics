"""Diagnósticos reproducibles sobre vistas temporales; nunca modifica el dataset."""

from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path
import re

import pandas as pd

from src.ingestion import PROJECT_ROOT, DEFAULT_DATASET, load_dataset

CATEGORICAL = ["Categoria", "Producto", "Metodo_Pago", "Canal_Venta", "Estado_Pedido"]
SCHEMA = {
    "ID_Transaccion": ("Identificador de transacción", "string", "Identificador", "No nulo y único; candidato a clave primaria"),
    "Fecha": ("Fecha registrada de la transacción", "datetime64[ns]", "Fecha calendario", "Fecha válida; formato único ISO 8601"),
    "ID_Cliente": ("Identificador del cliente", "string", "Identificador", "No nulo; puede repetirse"),
    "Categoria": ("Categoría comercial del producto", "string/categórico", "Categoría", "No nula; catálogo por confirmar"),
    "Producto": ("Nombre del producto", "string/categórico", "Producto", "No nulo; consistencia con categoría"),
    "Precio_Unitario": ("Precio por unidad", "decimal", "USD por unidad (por confirmar)", "Numérico y positivo; sin símbolos en campo numérico"),
    "Cantidad": ("Unidades registradas", "int64", "Unidades", "Entero positivo para ventas; validar excepciones de devoluciones"),
    "Descuento_Pct": ("Fracción de descuento observada", "float64/decimal", "Fracción: 0.20 equivale a 20%", "Entre 0 y 1; confirmar escala y significado de faltantes"),
    "Monto_Total_USD": ("Importe total registrado", "decimal", "USD", "Consistencia aritmética; política de signos según estado por confirmar"),
    "Metodo_Pago": ("Medio de pago", "string/categórico", "Medio", "No nulo; dominio observado, no catálogo oficial"),
    "Canal_Venta": ("Canal de origen", "string/categórico", "Canal", "No nulo; dominio observado, no catálogo oficial"),
    "Estado_Pedido": ("Estado del pedido", "string/categórico", "Estado", "No nulo; confirmar tratamiento contable por estado"),
}


def markdown_table(frame: pd.DataFrame) -> str:
    """Renderizar una tabla Markdown sin dependencias opcionales."""
    def escape(value):
        return str(value).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(map(escape, frame.columns)) + " |",
             "| " + " | ".join(["---"] * len(frame.columns)) + " |"]
    lines += ["| " + " | ".join(map(escape, row)) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join(lines)


def _decimal(value):
    """Interpretación auxiliar conservadora: decimal con punto y '$' opcional."""
    if pd.isna(value):
        return None
    text = str(value)
    if not re.fullmatch(r"\$?-?\d+(?:\.\d+)?", text):
        return None
    try:
        result = Decimal(text.removeprefix("$"))
        return result if result.is_finite() else None
    except InvalidOperation:
        return None


def audit_dataset(df: pd.DataFrame) -> dict:
    """Calcular controles, máscaras y vistas sin alterar filas, valores o dtypes.

    Los conteos incluyen duplicados del origen y pueden solaparse. Las reglas
    monetarias y de dominio son hipótesis explícitas, no correcciones.
    """
    n = len(df)
    checks, masks = [], {}

    def add(code, columns, mask, description, impact, proposal, nature="Comprobado", denominator=None):
        mask = pd.Series(mask, index=df.index).fillna(False).astype(bool)
        masks[code] = mask
        count = int(mask.sum())
        base = n if denominator is None else int(denominator)
        checks.append({"control": code, "variables": columns, "descripcion": description,
                       "filas_afectadas": count, "base_filas": base,
                       "porcentaje": round(100 * count / base, 4) if base else None,
                       "naturaleza": nature, "impacto": impact, "propuesta": proposal})

    nulls = df.isna().sum().rename("nulos").to_frame()
    nulls["porcentaje"] = (nulls["nulos"] / n * 100).round(4)
    for col in df:
        add(f"nulos_{col}", col, df[col].isna(), "Campos vacíos interpretados como nulos",
            "Sesgo o exclusión en agregaciones", "Investigar origen; no imputar automáticamente")

    add("duplicados_completos_excedentes", "Todas", df.duplicated(),
        "Copias adicionales después de la primera fila idéntica", "Sobreconteo de ventas",
        "Deduplicar con trazabilidad en la siguiente etapa")
    add("duplicados_clave_excedentes", "ID_Transaccion", df.duplicated("ID_Transaccion"),
        "Repeticiones adicionales de la clave candidata", "Clave no única",
        "Validar granularidad transaccional y regla de conservación")
    repeated = df["ID_Transaccion"].notna() & df.duplicated("ID_Transaccion", keep=False)
    grouped = df.loc[repeated].groupby("ID_Transaccion").nunique(dropna=False)
    conflict_ids = grouped.index[grouped.gt(1).any(axis=1)].tolist()
    add("duplicados_clave_contradictorios", "ID_Transaccion y atributos",
        df["ID_Transaccion"].isin(conflict_ids), "Filas de claves repetidas con algún atributo distinto (nulo incluido)",
        "Ambigüedad al consolidar transacciones", "Investigar contra la fuente antes de elegir una versión")

    dates = df["Fecha"].astype("string")
    iso = dates.str.fullmatch(r"\d{4}-\d{2}-\d{2}", na=False)
    dmy = dates.str.fullmatch(r"\d{2}/\d{2}/\d{4}", na=False)
    parsed_iso = pd.to_datetime(dates.where(iso), format="%Y-%m-%d", errors="coerce")
    parsed_dmy = pd.to_datetime(dates.where(dmy), format="%d/%m/%Y", errors="coerce")
    parsed = parsed_iso.combine_first(parsed_dmy)
    add("fechas_formato_dmy", "Fecha", dmy, "Formato DD/MM/AAAA coexistente con AAAA-MM-DD",
        "Agrupación temporal incorrecta si se parsea un solo formato", "Parsear ambos formatos explícitamente en una copia")
    add("fechas_invalidas", "Fecha", parsed.isna(), "No interpretables en los dos formatos explícitos",
        "Pérdida de información temporal", "Consultar fuente; no adivinar fechas")
    ambiguous = dmy & pd.to_numeric(dates.str[:2], errors="coerce").le(12) & dates.str[:2].ne(dates.str[3:5])
    add("fechas_dmy_ambiguas", "Fecha", ambiguous, "Día <=12 y distinto del mes: ambiguas con una lectura MM/DD",
        "Intercambio de día y mes", "Confirmar convención DD/MM con el docente", "Riesgo de interpretación")
    prices = df["Precio_Unitario"].map(_decimal)
    quantities = df["Cantidad"].map(_decimal)
    discounts = df["Descuento_Pct"].map(_decimal)
    totals = df["Monto_Total_USD"].map(_decimal)
    add("precios_simbolo", "Precio_Unitario", df["Precio_Unitario"].astype("string").str.contains(r"[$€£¥]", na=False),
        "Precios con símbolo monetario", "Columna textual; no apta para cálculo directo",
        "Confirmar moneda y normalizar en la etapa de preparación")
    add("precios_no_interpretables", "Precio_Unitario", prices.isna(), "No interpretables con punto decimal y '$' opcional",
        "Cálculos incompletos", "Revisar representación sin conversiones silenciosas")
    add("precios_no_positivos", "Precio_Unitario", prices.map(lambda x: x is not None and x <= 0),
        "Precio cero o negativo", "Distorsión de ingresos", "Validar contra fuente")
    add("cantidades_no_numericas", "Cantidad", quantities.isna(), "Cantidad no interpretable",
        "Unidades no calculables", "Revisar origen")
    add("cantidades_negativas", "Cantidad", quantities.map(lambda x: x is not None and x < 0),
        "Cantidad menor que cero", "Puede representar reversión o error",
        "Cruzar con estado y validar política de signos", "Comprobado; significado pendiente")
    add("cantidades_cero", "Cantidad", quantities.map(lambda x: x == 0), "Cantidad igual a cero",
        "Transacción sin unidades", "Revisar regla de negocio")
    add("cantidades_no_enteras", "Cantidad", quantities.map(lambda x: x is not None and x != x.to_integral_value()),
        "Cantidad fraccionaria", "Unidades incompatibles con catálogo", "Confirmar unidad de venta")
    add("descuentos_no_numericos", "Descuento_Pct", df["Descuento_Pct"].notna() & discounts.isna(),
        "Descuento presente pero no numérico", "Cálculo de descuento imposible", "Revisar formato")
    valid_discount = discounts.map(lambda x: x is not None and 0 <= x <= 1)
    add("descuentos_fuera_rango", "Descuento_Pct", discounts.notna() & ~valid_discount,
        "Fuera del intervalo [0,1], bajo escala fraccional", "Ingresos mal calculados",
        "Confirmar escala antes de corregir", "Control bajo hipótesis de escala")
    add("montos_no_interpretables", "Monto_Total_USD", totals.isna(), "Total no numérico",
        "Ingresos no calculables", "Consultar fuente")
    add("montos_negativos", "Monto_Total_USD", totals.map(lambda x: x is not None and x < 0),
        "Monto registrado negativo", "Impacta ingresos netos",
        "Validar si corresponde a devolución o error", "Comprobado; significado pendiente")

    evaluable = prices.notna() & quantities.notna() & valid_discount & totals.notna()
    expected, differences = [], []
    for p, q, d, t, ok in zip(prices, quantities, discounts, totals, evaluable):
        calculated = p * q * (1 - d) if ok else None
        expected.append(calculated)
        differences.append(t - calculated if ok else None)
    discrepancy = pd.Series([x is not None and abs(x) > Decimal("0.01") for x in differences], index=df.index)
    add("montos_discrepantes", "Precio_Unitario, Cantidad, Descuento_Pct, Monto_Total_USD", discrepancy,
        "|total - precio × cantidad × (1-descuento)| > USD 0.01; sin redondeo intermedio",
        "Posible inconsistencia de facturación", "Confirmar fórmula, impuestos, cargos y redondeo",
        "Resultado bajo hipótesis de fórmula", int(evaluable.sum()))
    add("montos_no_evaluables", "Precio, cantidad, descuento y total", ~evaluable,
        "Faltan operandos válidos para comprobar la fórmula", "Cobertura incompleta de la conciliación",
        "Investigar faltantes; no asumir descuento cero")
    calculation = df[["ID_Transaccion", "Estado_Pedido", "Precio_Unitario", "Cantidad", "Descuento_Pct", "Monto_Total_USD"]].copy()
    calculation["total_teorico_auxiliar"] = expected
    calculation["diferencia_auxiliar"] = differences
    calculation["evaluable"] = evaluable
    calculation["discrepante"] = discrepancy

    strings = df.select_dtypes(include=["object", "string"])
    whitespace = pd.Series(False, index=df.index)
    for col in strings:
        whitespace |= strings[col].notna() & strings[col].ne(strings[col].str.strip())
    add("espacios_extremos", ", ".join(strings.columns), whitespace,
        "Espacios al principio o final de textos", "Fragmentación de grupos", "Normalizar solo tras confirmar")
    variants = pd.Series(False, index=df.index)
    for col in CATEGORICAL:
        values = df[col].dropna().drop_duplicates()
        normal = values.str.strip().str.casefold()
        collision = normal[normal.duplicated(keep=False)]
        variants |= df[col].isin(values.loc[collision.index])
    add("variantes_categoricas", ", ".join(CATEGORICAL), variants,
        "Etiquetas distintas que coinciden al quitar espacios y normalizar mayúsculas",
        "Segmentación artificial", "Acordar catálogo normalizado")
    product_categories = df.groupby("Producto")["Categoria"].nunique(dropna=True)
    add("producto_multicategoria", "Producto, Categoria", df["Producto"].isin(product_categories[product_categories > 1].index),
        "Filas de productos con más de una categoría no nula", "Atribución ambigua de ventas",
        "Validar catálogo; la correspondencia observada no garantiza una regla permanente")

    matrix = pd.DataFrame(checks)
    dictionary = []
    for col in df:
        description, expected_type, unit, constraint = SCHEMA[col]
        relevant = matrix[(matrix["filas_afectadas"] > 0) & matrix["variables"].str.split(", ").map(lambda cols: col in cols)]
        observations = "; ".join(f"{r.control}: {r.filas_afectadas}" for r in relevant.itertuples())
        if col == "Fecha":
            observations += f"; ISO: {int(iso.sum())}; DMY: {int(dmy.sum())}"
        dictionary.append({"Variable": col, "Descripción": description, "Tipo actual": str(df[col].dtype),
                           "Tipo esperado": expected_type, "Unidad": unit, "Nulos": int(nulls.loc[col, "nulos"]),
                           "Restricciones": constraint, "Observaciones de calidad": observations or "Sin incidencias en los controles aplicables; no implica calidad garantizada"})
    return {"matrix": matrix, "masks": masks, "nulls": nulls, "dictionary": pd.DataFrame(dictionary),
            "conflict_ids": conflict_ids, "repeated_rows": int(repeated.sum()),
            "repeated_keys": int(df.loc[repeated, "ID_Transaccion"].nunique()),
            "iso_rows": int(iso.sum()), "dmy_rows": int(dmy.sum()), "dates": parsed,
            "calculation": calculation, "evaluable_rows": int(evaluable.sum()),
            "categories": {col: df[col].value_counts(dropna=False).rename_axis(col).reset_index(name="filas") for col in CATEGORICAL}}


def render_report(df: pd.DataFrame, audit: dict, source: Path) -> str:
    """Informe derivado del mismo cálculo que utiliza el notebook."""
    raw = source.read_bytes()
    raw.decode("utf-8-sig", errors="strict")
    matrix = audit["matrix"]
    counts = matrix.set_index("control")["filas_afectadas"]
    categories = "\n\n".join(f"### {col}\n\n{markdown_table(values)}" for col, values in audit["categories"].items())
    negative = df.loc[audit["masks"]["cantidades_negativas"], "Estado_Pedido"].value_counts().rename_axis("Estado").reset_index(name="Filas con cantidad negativa")
    return f"""# Auditoría inicial — Click&Buy Latam

## Alcance y procedencia

Fuente exclusiva: `data/raw/{source.name}`. Consigna: `reports/E-Commerce y Retail.pdf`.
Esta entrega cubre ingesta y auditoría; no completa todavía el Data Wrangling del Hito 1.
No se eliminaron filas, imputaron nulos ni generaron datos limpios. Las conversiones auxiliares
se realizan exclusivamente en memoria y no sustituyen los valores originales.

- Dimensiones: **{len(df)} filas × {len(df.columns)} columnas**.
- Codificación: UTF-8 válida, {'con' if raw.startswith(bytes([239,187,191])) else 'sin'} BOM; comprobación estricta de todos los bytes.
- CSV separado por comas; comillas dobles; encabezado y ancho de todos los registros validados.
- SHA-256: `{sha256(raw).hexdigest()}`.
- Clave candidata: `ID_Transaccion`; {df['ID_Transaccion'].nunique()} valores distintos y {int(df['ID_Transaccion'].isna().sum())} nulos.
  No cumple unicidad en el archivo original. Confirmar que cada fila representa una transacción y no una línea de pedido.

## Duplicación

Hay **{counts['duplicados_completos_excedentes']} copias completas adicionales** y
**{counts['duplicados_clave_excedentes']} repeticiones adicionales por clave**.
Participan {audit['repeated_rows']} filas de {audit['repeated_keys']} claves repetidas.
Se encontraron {len(audit['conflict_ids'])} claves con atributos contradictorios y
{counts['duplicados_clave_contradictorios']} filas asociadas. Los nulos cuentan como valores
distintos de los no nulos al comparar atributos. Estos conteos se solapan: no deben sumarse.

## Nulos

Solo campos vacíos se consideran nulos en la ingesta; no se infiere ausencia por otras etiquetas.
Los porcentajes usan las {len(df)} filas originales, incluidos duplicados.

{markdown_table(audit['nulls'].reset_index(names='Variable'))}

## Matriz completa de controles

Los conteos representan filas, salvo que se explicite copias adicionales. No sumar controles
solapados. Un cero significa que el control no encontró casos, no una garantía universal.
La matriz CSV contiene además impacto y propuesta por control.

{markdown_table(matrix[['control', 'filas_afectadas', 'base_filas', 'porcentaje', 'naturaleza']])}

## Formatos e inconsistencias

Fechas: {audit['iso_rows']} registros AAAA-MM-DD y {audit['dmy_rows']} DD/MM/AAAA;
{counts['fechas_invalidas']} no interpretables bajo esos formatos. La lectura DD/MM se apoya
en el patrón observado y en días mayores a 12; debe confirmarse. Hay
{counts['fechas_dmy_ambiguas']} fechas que cambiarían con una interpretación MM/DD.
Intervalo auxiliar interpretado: {audit['dates'].min()} a {audit['dates'].max()}.

Precios: {counts['precios_simbolo']} filas contienen símbolos monetarios. El dtype textual
impide usar directamente esa columna para cálculos. El símbolo '$' por sí solo no prueba
que la moneda sea USD; esa unidad se supone por el nombre del total y requiere confirmación.

Cantidades negativas: {counts['cantidades_negativas']}; cantidades cero: {counts['cantidades_cero']}.
Montos negativos: {counts['montos_negativos']}. No se clasifican automáticamente como errores:

{markdown_table(negative)}

### Conciliación monetaria preliminar

Hipótesis: total = precio × cantidad × (1 − descuento), descuento como fracción [0,1],
sin cargos adicionales. Se usa Decimal, sin redondeo intermedio, y tolerancia absoluta de
USD 0.01 (diferencia estrictamente mayor). Se admite '$' inicial solo en vistas auxiliares.
De {audit['evaluable_rows']} filas evaluables, {counts['montos_discrepantes']} exceden la tolerancia.
Quedan {counts['montos_no_evaluables']} filas sin evaluar; no se reemplazan descuentos nulos por cero.
La concordancia aritmética no prueba que el importe sea ingreso neto reconocido ni valida los signos.

## Dominios categóricos observados

Son valores presentes en el archivo, no catálogos oficiales; no se inventan dominios permitidos.

{categories}

## Impacto comercial y próximos pasos propuestos

1. Validar granularidad y deduplicar con una política trazable: las copias pueden inflar ventas y tickets.
2. Investigar categorías faltantes. La correspondencia producto–categoría observada puede orientar
   una regla, pero necesita validación antes de imputar y no demuestra el mecanismo de ausencia.
3. Investigar descuentos faltantes; no equivalen automáticamente a cero. No afirmar MCAR/MAR/MNAR sin evidencia.
4. Confirmar moneda, escala del descuento, formato de fecha y reglas de redondeo; normalizar en un dataset derivado.
5. Revisar cantidades y montos negativos por estado. Separar cancelaciones, devoluciones y pedidos
   en tránsito antes de definir ingresos netos; el CSV no documenta la política de reconocimiento.
6. Resolver o documentar las discrepancias aritméticas contra la fuente; no sobrescribir montos por una fórmula supuesta.
7. En Data Wrangling, evaluar outliers (IQR/Z-score) por contexto comercial sin eliminarlos automáticamente,
   registrar filas iniciales/finales y cambios, y ejecutar pruebas de integridad.

Estas propuestas no se aplicaron. No se obtuvieron conclusiones causales ni se calcularon KPI comerciales definitivos.
"""


def write_reports(df: pd.DataFrame, audit: dict, source: Path | None = None) -> None:
    """Guardar únicamente informes; comprobar que corresponden al CSV oficial."""
    source = source or PROJECT_ROOT / DEFAULT_DATASET
    pd.testing.assert_frame_equal(df, load_dataset(source))
    report_dir = PROJECT_ROOT / "reports"
    audit["matrix"].to_csv(report_dir / "auditoria_inicial.csv", index=False, encoding="utf-8")
    (report_dir / "auditoria_inicial.md").write_text(render_report(df, audit, source), encoding="utf-8")
    dictionary = "# Diccionario inicial de datos\n\nTipos actuales inferidos por Pandas sobre el CSV original. Tipos esperados y restricciones son propuestas de esquema, no transformaciones aplicadas. Nulos: campos vacíos. Las observaciones cuentan filas originales, incluyendo duplicados.\n\n"
    (report_dir / "diccionario_datos.md").write_text(dictionary + markdown_table(audit["dictionary"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    data = load_dataset()
    write_reports(data, audit_dataset(data))
