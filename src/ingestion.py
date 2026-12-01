"""Carga controlada del CSV oficial, sin limpieza ni conversiones de negocio."""

import csv
import io
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = Path("data/raw/unidad6-grupo1-ecommerce-retail.csv")
EXPECTED_COLUMNS = (
    "ID_Transaccion", "Fecha", "ID_Cliente", "Categoria", "Producto",
    "Precio_Unitario", "Cantidad", "Descuento_Pct", "Monto_Total_USD",
    "Metodo_Pago", "Canal_Venta", "Estado_Pedido",
)


class IngestionError(ValueError):
    """El archivo no satisface el contrato de ingesta."""


def resolve_dataset_path(path: str | Path = DEFAULT_DATASET) -> Path:
    """Resolver rutas relativas desde el proyecto, independientemente del cwd."""
    candidate = Path(path)
    return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate


def load_dataset(path: str | Path = DEFAULT_DATASET) -> pd.DataFrame:
    """Validar UTF-8, encabezado y ancho de filas, y cargar mediante Pandas.

    Acepta UTF-8 con o sin BOM. Exige las columnas oficiales en su orden y al
    menos una fila. Solo los campos vacíos se interpretan como nulos; cadenas
    como 'NA' se conservan. Pandas infiere dtypes sin parsear fechas ni limpiar
    precios. Duplicados y anomalías de negocio se conservan para auditar.

    Raises:
        FileNotFoundError: no existe el archivo.
        IngestionError: codificación, estructura o lectura inválidas.
    """
    source = resolve_dataset_path(path)
    if not source.exists():
        raise FileNotFoundError(f"No existe el dataset: {source}")
    if not source.is_file():
        raise IngestionError(f"La ruta no corresponde a un archivo: {source}")
    try:
        content = source.read_bytes().decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise IngestionError("El archivo no tiene codificación UTF-8 válida.") from exc
    except OSError as exc:
        raise IngestionError(f"No se pudo leer el archivo: {source}") from exc
    try:
        reader = csv.reader(io.StringIO(content, newline=""), strict=True)
        header = next(reader, None)
        if header != list(EXPECTED_COLUMNS):
            raise IngestionError(
                f"Encabezado inválido. Se esperaba {list(EXPECTED_COLUMNS)}; recibido: {header}"
            )
        rows = 0
        for row in reader:
            if len(row) != len(EXPECTED_COLUMNS):
                raise IngestionError(
                    f"Registro terminado en línea {reader.line_num}: "
                    f"{len(row)} campos; se esperaban {len(EXPECTED_COLUMNS)}."
                )
            rows += 1
        if rows == 0:
            raise IngestionError("El CSV contiene encabezado pero no registros.")
        frame = pd.read_csv(
            io.StringIO(content), encoding="utf-8", keep_default_na=False,
            na_values=[""], skip_blank_lines=False, on_bad_lines="error",
        )
        if frame.shape != (rows, len(EXPECTED_COLUMNS)):
            raise IngestionError("Las dimensiones leídas no coinciden con la estructura CSV.")
        return frame
    except (csv.Error, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise IngestionError(f"Estructura CSV inválida: {exc}") from exc
