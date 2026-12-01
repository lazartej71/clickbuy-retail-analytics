"""Estadística descriptiva, pruebas bivariadas y hallazgos del Hito 2.

Trabaja sobre el dataset limpio de ``data/processed/`` (generado por
``src.cleaning``) y no modifica datos. Las pruebas de asociación usan
permutaciones con NumPy (sin SciPy) y una semilla fija para que los resultados
sean reproducibles.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.audit import markdown_table
from src.ingestion import PROJECT_ROOT

NUMERIC = ["Precio_Unitario", "Cantidad", "Descuento_Pct", "Monto_Bruto_USD", "Descuento_USD", "Monto_Total_USD"]
GROUPS = ["Categoria", "Canal_Venta", "Metodo_Pago", "Descuento_Pct"]
LOST_STATES = ["Cancelado", "Devuelto"]
SEED = 42
PERMUTATIONS = 2000


def descriptive_table(df: pd.DataFrame, columns=NUMERIC) -> pd.DataFrame:
    """Media, mediana, cuartiles, IQR, desvío estándar, asimetría y curtosis."""
    data = df[columns]
    q1, q3 = data.quantile(0.25), data.quantile(0.75)
    table = pd.DataFrame({
        "n": data.count(), "media": data.mean(), "mediana": data.median(), "q1": q1, "q3": q3,
        "iqr": q3 - q1, "desvio_std": data.std(), "cv": data.std() / data.mean(),
        "asimetria": data.skew(), "curtosis": data.kurt(), "minimo": data.min(), "maximo": data.max(),
    })
    table["lectura_asimetria"] = table["asimetria"].map(skew_label)
    return table.round(4)


def skew_label(value: float) -> str:
    """Interpretación convencional del coeficiente de asimetría."""
    if abs(value) < 0.5:
        return "aprox. simétrica"
    side = "positiva (cola a la derecha)" if value > 0 else "negativa (cola a la izquierda)"
    return ("moderada " if abs(value) < 1 else "fuerte ") + side


def sales(df: pd.DataFrame) -> pd.DataFrame:
    """Transacciones de venta: excluye las reversiones con cantidad negativa."""
    return df.loc[~df["Flag_Cantidad_Negativa"]]


def eta_squared(values, groups) -> float:
    """Proporción de la varianza de ``values`` explicada por ``groups`` (ANOVA de un factor)."""
    y = pd.Series(np.asarray(values, dtype=float))
    g = pd.Series(np.asarray(groups))
    total = ((y - y.mean()) ** 2).sum()
    means = y.groupby(g).transform("mean")
    return float(((means - y.mean()) ** 2).sum() / total) if total else 0.0


def permutation_pvalue(statistic, values, groups, n=PERMUTATIONS, seed=SEED) -> float:
    """p-valor de una prueba de permutación unilateral (estadístico mayor = más asociación)."""
    rng = np.random.default_rng(seed)
    groups = np.asarray(groups)
    observed = statistic(values, groups)
    exceed = sum(statistic(values, rng.permutation(groups)) >= observed for _ in range(n))
    return (exceed + 1) / (n + 1)


def cramers_v(a, b) -> float:
    """Asociación entre dos variables categóricas (0 = independencia, 1 = asociación perfecta)."""
    table = pd.crosstab(np.asarray(a), np.asarray(b)).to_numpy(dtype=float)
    expected = table.sum(1, keepdims=True) * table.sum(0, keepdims=True) / table.sum()
    chi2 = ((table - expected) ** 2 / expected).sum()
    k = min(table.shape) - 1
    return float(np.sqrt(chi2 / (table.sum() * k))) if k else 0.0


def ticket_effects(df: pd.DataFrame, target="Monto_Total_USD") -> pd.DataFrame:
    """η² y p-valor por permutación de cada variable de grupo sobre el ticket."""
    data = sales(df)
    rows = []
    for col in GROUPS:
        rows.append({"variable": col, "grupos": data[col].nunique(),
                     "eta2": round(eta_squared(data[target], data[col]), 4),
                     "p_valor_perm": round(permutation_pvalue(eta_squared, data[target], data[col]), 4)})
    table = pd.DataFrame(rows)
    table["lectura"] = np.where(table["p_valor_perm"] < 0.05,
                                np.where(table["eta2"] >= 0.14, "efecto grande", "efecto pequeño"),
                                "sin evidencia de efecto")
    return table


def group_summary(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Transacciones, ingreso, ticket medio/mediano y participación por grupo (solo ventas)."""
    data = sales(df)
    table = data.groupby(col)["Monto_Total_USD"].agg(transacciones="count", ingreso_usd="sum",
                                                    ticket_medio="mean", ticket_mediano="median")
    table["pct_transacciones"] = 100 * table["transacciones"] / table["transacciones"].sum()
    table["pct_ingreso"] = 100 * table["ingreso_usd"] / table["ingreso_usd"].sum()
    return table.sort_values("ingreso_usd", ascending=False).round(2)


def status_rates(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Porcentaje de pedidos por estado dentro de cada grupo, con Cramér's V y su p-valor."""
    data = sales(df)
    table = pd.crosstab(data[col], data["Estado_Pedido"], normalize="index") * 100
    table["Perdido"] = table[LOST_STATES].sum(axis=1)
    table = table.sort_values("Perdido", ascending=False).round(2)
    table.attrs["cramers_v"] = round(cramers_v(data[col], data["Estado_Pedido"]), 4)
    table.attrs["p_valor_perm"] = round(permutation_pvalue(cramers_v, data["Estado_Pedido"], data[col]), 4)
    return table


def revenue_by_status(df: pd.DataFrame) -> pd.DataFrame:
    """Separación del monto registrado: realizado, pendiente, perdido y reversiones."""
    sale = ~df["Flag_Cantidad_Negativa"]
    concept = np.select(
        [~sale, df["Estado_Pedido"].eq("Entregado"), df["Estado_Pedido"].eq("En Tránsito")],
        ["Reversiones (cantidad −1)", "Ingreso realizado (Entregado)", "Ingreso pendiente (En Tránsito)"],
        default="Ingreso perdido (Cancelado/Devuelto)")
    table = df.groupby(concept)["Monto_Total_USD"].agg(pedidos="count", monto_usd="sum")
    gross = df.loc[sale, "Monto_Total_USD"].sum()
    table["pct_sobre_ventas"] = 100 * table["monto_usd"] / gross
    order = ["Ingreso realizado (Entregado)", "Ingreso pendiente (En Tránsito)",
             "Ingreso perdido (Cancelado/Devuelto)", "Reversiones (cantidad −1)"]
    return table.reindex(order).round(2)


def net_revenue(df: pd.DataFrame) -> float:
    """Ingreso neto realizado = ventas entregadas + reversiones (montos negativos)."""
    table = revenue_by_status(df)
    return float(table.loc[["Ingreso realizado (Entregado)", "Reversiones (cantidad −1)"], "monto_usd"].sum())


def correlation_matrix(df: pd.DataFrame, method="pearson") -> pd.DataFrame:
    """Matriz de correlación de las variables numéricas."""
    return df[NUMERIC].corr(method=method).round(3)


def discount_effect(df: pd.DataFrame) -> pd.DataFrame:
    """Unidades, precio y ticket medios por nivel de descuento (solo ventas)."""
    data = sales(df)
    table = data.groupby("Descuento_Pct").agg(transacciones=("Cantidad", "size"), cantidad_media=("Cantidad", "mean"),
                                              precio_medio=("Precio_Unitario", "mean"),
                                              ticket_medio=("Monto_Total_USD", "mean"),
                                              descuento_usd=("Descuento_USD", "sum"))
    return table.round(2)


def key_figures(df: pd.DataFrame) -> dict:
    """Cifras que alimentan los hallazgos; todas se calculan desde el dataset limpio."""
    data = sales(df)
    cat = group_summary(df, "Categoria")
    effects = ticket_effects(df).set_index("variable")
    status = revenue_by_status(df)
    corr = correlation_matrix(df)
    disc = discount_effect(df)
    lost = status.loc["Ingreso perdido (Cancelado/Devuelto)"]
    rev = status.loc["Reversiones (cantidad −1)"]
    cat_status = status_rates(df, "Categoria")
    top = cat.index[0]
    return {
        "transacciones": len(df), "ventas": len(data),
        "ingreso_ventas": round(float(data["Monto_Total_USD"].sum()), 2),
        "ingreso_neto": round(net_revenue(df), 2),
        "top_categoria": top, "top_pct_ingreso": float(cat.loc[top, "pct_ingreso"]),
        "top_pct_transacciones": float(cat.loc[top, "pct_transacciones"]),
        "top_ticket": float(cat.loc[top, "ticket_medio"]),
        "min_categoria": cat["ticket_medio"].idxmin(), "min_ticket": float(cat["ticket_medio"].min()),
        "eta2_categoria": float(effects.loc["Categoria", "eta2"]), "p_categoria": float(effects.loc["Categoria", "p_valor_perm"]),
        "eta2_canal": float(effects.loc["Canal_Venta", "eta2"]), "p_canal": float(effects.loc["Canal_Venta", "p_valor_perm"]),
        "eta2_pago": float(effects.loc["Metodo_Pago", "eta2"]), "p_pago": float(effects.loc["Metodo_Pago", "p_valor_perm"]),
        "canal_min": float(group_summary(df, "Canal_Venta")["ticket_medio"].min()),
        "canal_max": float(group_summary(df, "Canal_Venta")["ticket_medio"].max()),
        "pago_min": float(group_summary(df, "Metodo_Pago")["ticket_medio"].min()),
        "pago_max": float(group_summary(df, "Metodo_Pago")["ticket_medio"].max()),
        "perdidos": int(lost["pedidos"]), "perdido_usd": float(lost["monto_usd"]),
        "perdido_pct": float(lost["pct_sobre_ventas"]),
        "pct_pedidos_perdidos": round(100 * float(lost["pedidos"]) / len(data), 2),
        "cat_mas_perdida": cat_status.index[0], "cat_mas_perdida_pct": float(cat_status["Perdido"].iloc[0]),
        "cat_menos_perdida": cat_status.index[-1], "cat_menos_perdida_pct": float(cat_status["Perdido"].iloc[-1]),
        "v_categoria_estado": cat_status.attrs["cramers_v"], "p_categoria_estado": cat_status.attrs["p_valor_perm"],
        "r_desc_cantidad": round(float(data["Descuento_Pct"].corr(data["Cantidad"])), 3),
        "r_desc_monto": round(float(data["Descuento_Pct"].corr(data["Monto_Total_USD"])), 3),
        "r_precio_monto": float(corr.loc["Precio_Unitario", "Monto_Total_USD"]),
        "r_cantidad_monto": float(corr.loc["Cantidad", "Monto_Total_USD"]),
        "descuento_usd": round(float(data["Descuento_USD"].sum()), 2),
        "descuento_pct_bruto": round(100 * float(data["Descuento_USD"].sum() / data["Monto_Bruto_USD"].sum()), 2),
        "cant_sin_desc": float(disc.loc[0.0, "cantidad_media"]), "cant_desc_max": float(disc.loc[0.2, "cantidad_media"]),
        "reversiones": int(rev["pedidos"]), "reversiones_usd": float(rev["monto_usd"]),
        "reversiones_entregado": int((df["Flag_Cantidad_Negativa"] & df["Estado_Pedido"].eq("Entregado")).sum()),
    }


def num(value: float, decimals: int = 1) -> str:
    """Formato argentino: punto de miles y coma decimal."""
    return f"{value:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def render_findings(df: pd.DataFrame) -> str:
    """Resumen preliminar de hallazgos (Hito 2, entregable 4)."""
    k = key_figures(df)
    usd = lambda x: "USD " + num(x, 0)
    return f"""# Hallazgos preliminares del EDA — Click&Buy Latam

Hito 2: Análisis Exploratorio, Estadística Descriptiva y Diagnóstico. Fuente:
`data/processed/ecommerce_retail_limpio.csv` ({k['transacciones']} transacciones; {k['ventas']} ventas
y {k['reversiones']} reversiones con cantidad −1). Detalle y gráficos en `notebooks/03_eda.ipynb`.

Ingreso neto realizado (entregado + reversiones): **{usd(k['ingreso_neto'])}**. Ventas registradas
en todos los estados: {usd(k['ingreso_ventas'])}.

## 1. La categoría define el ticket; {k['top_categoria']} sostiene el negocio

{k['top_categoria']} genera el **{num(k['top_pct_ingreso'], 1)} % del ingreso** con solo el
{num(k['top_pct_transacciones'], 1)} % de las transacciones (ticket medio {usd(k['top_ticket'])}, contra
{usd(k['min_ticket'])} en {k['min_categoria']}). La categoría explica el **{num(100 * k['eta2_categoria'], 0)} % de la
varianza del ticket** (η² = {num(k['eta2_categoria'], 2)}; p = {num(k['p_categoria'], 4)}, prueba de permutación).
**Impacto:** el ingreso depende de pocas líneas de alto valor. Una caída de stock o de precio en
{k['top_categoria']} afecta casi la mitad de la facturación.

## 2. Canal de venta y método de pago no mueven el ticket promedio

El ticket medio por canal va de {usd(k['canal_min'])} a {usd(k['canal_max'])} (η² = {num(k['eta2_canal'], 4)};
p = {num(k['p_canal'], 2)}), y por método de pago de {usd(k['pago_min'])} a {usd(k['pago_max'])}
(η² = {num(k['eta2_pago'], 4)}; p = {num(k['p_pago'], 2)}). No hay evidencia estadística de diferencias.
**Impacto:** empujar a los clientes hacia un canal o medio de pago no subiría el ticket. Esas
decisiones deberían basarse en costos (comisiones del marketplace, aranceles de tarjeta) y no en el monto por pedido.

## 3. Los descuentos ceden margen sin aumentar las unidades

Se otorgaron {usd(k['descuento_usd'])} en descuentos ({num(k['descuento_pct_bruto'], 1)} % de la venta bruta).
La correlación entre descuento y cantidad es prácticamente nula (r = {num(k['r_desc_cantidad'], 3)}): las
unidades medias pasan de {num(k['cant_sin_desc'], 2)} sin descuento a {num(k['cant_desc_max'], 2)} con 20 %.
El ticket cae a medida que sube el descuento (r = {num(k['r_desc_monto'], 3)}).
**Impacto:** en estos datos, el descuento no se traduce en más volumen. Conviene revisar la
política de descuentos generalizados.

## 4. Cancelaciones y devoluciones: {num(k['pct_pedidos_perdidos'], 1)} % de los pedidos y {usd(k['perdido_usd'])}

{k['perdidos']} pedidos cancelados o devueltos equivalen al **{num(k['perdido_pct'], 1)} % del valor vendido**.
{k['cat_mas_perdida']} tiene la tasa más alta ({num(k['cat_mas_perdida_pct'], 1)} %) y {k['cat_menos_perdida']}
la más baja ({num(k['cat_menos_perdida_pct'], 1)} %). La diferencia entre categorías es estadísticamente
significativa pero de magnitud débil (V de Cramér = {num(k['v_categoria_estado'], 3)}; p = {num(k['p_categoria_estado'], 2)}).
**Impacto:** conviene priorizar {k['cat_mas_perdida']}, la categoría con más pérdida. Aun así, todas las
categorías pierden entre {num(k['cat_menos_perdida_pct'], 0)} y {num(k['cat_mas_perdida_pct'], 0)} %, así que la mayor parte del problema está en procesos comunes:
logística, descripción de productos y confirmación del pedido.

## 5. Reversiones registradas como "Entregado"

Hay {k['reversiones']} transacciones con cantidad −1 por {usd(k['reversiones_usd'])}, y
{k['reversiones_entregado']} de ellas figuran como "Entregado". Una reversión no debería tener ese estado.
**Impacto:** si no se separan, el ingreso por estado queda mal medido. Se recomienda un estado propio
("Reintegro") en el sistema de origen.

## Correlación no implica causalidad

Los datos son observacionales: los descuentos, canales y medios de pago no se asignaron al azar.
Las asociaciones describen patrones, pero no prueban que una variable cause la otra.

- La relación precio–monto (r = {num(k['r_precio_monto'], 2)}) y cantidad–monto (r = {num(k['r_cantidad_monto'], 2)})
  es **mecánica**: el monto se calcula a partir de ellos.
- La ausencia de relación entre descuento y cantidad no demuestra que los descuentos sean inútiles.
  Podrían atraer clientes que de otro modo no comprarían, algo que este dataset no registra.
- Para medir efectos causales haría falta un experimento (por ejemplo, un test A/B de descuentos).
"""


def write_findings(df: pd.DataFrame) -> Path:
    """Guardar ``reports/hallazgos_eda.md``."""
    target = PROJECT_ROOT / "reports" / "hallazgos_eda.md"
    target.write_text(render_findings(df), encoding="utf-8")
    return target


def write_tables(df: pd.DataFrame) -> None:
    """Guardar tablas de apoyo del EDA en ``reports/``."""
    reports = PROJECT_ROOT / "reports"
    descriptive_table(df).to_csv(reports / "eda_estadistica_descriptiva.csv", encoding="utf-8")
    correlation_matrix(df).to_csv(reports / "eda_correlacion_pearson.csv", encoding="utf-8")
    ticket_effects(df).to_csv(reports / "eda_efectos_ticket.csv", index=False, encoding="utf-8")


if __name__ == "__main__":
    from src.cleaning import load_clean_dataset
    data = load_clean_dataset()
    write_tables(data)
    print("Hallazgos:", write_findings(data))
    print(markdown_table(revenue_by_status(data).reset_index(names="concepto")))
