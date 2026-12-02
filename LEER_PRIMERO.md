# Entrega — Click&Buy Latam · Retail Analytics

**Materia:** Introducción al Análisis de Datos.
**Integrantes:** Jorge Exequiel Lazarte y Juan Díaz.

## Documentos principales

1. **Informe técnico final:** [reports/informe_tecnico_final.pdf](reports/informe_tecnico_final.pdf).
2. **Presentación para la defensa:** [reports/presentacion_hito3.pdf](reports/presentacion_hito3.pdf).
3. **Propuesta estratégica:** [reports/propuesta_estrategica.md](reports/propuesta_estrategica.md).
4. **Guion de exposición y demo:** [reports/guion_presentacion.md](reports/guion_presentacion.md).

La presentación tiene siete diapositivas. La tercera incluye GAT junto al número,
con el tamaño solicitado en la consigna. Los PDF se pueden abrir sin instalar Python.

## Evidencias por hito

| Hito | Entregables |
| --- | --- |
| 1 · Ingesta y preparación | `notebooks/01_ingesta_auditoria.ipynb`, `notebooks/02_preparacion_datos.ipynb`, `src/ingestion.py`, `src/audit.py`, `src/cleaning.py`, informes de auditoría y ficha técnica de calidad |
| 2 · Análisis exploratorio | `notebooks/03_eda.ipynb`, `src/eda.py`, `reports/hallazgos_eda.md`, tablas `reports/eda_*.csv` y gráficos `assets/graficos/` |
| 3 · Tablero y propuesta | `app.py`, `src/dashboard.py`, `src/hito3.py`, informe final, presentación, propuesta y guion |

La consigna original se incluye en `reports/E-Commerce y Retail.pdf`.
El CSV oficial está en `data/raw/unidad6-grupo1-ecommerce-retail.csv` y el preparado
en `data/processed/ecommerce_retail_limpio.csv`. Ambos se incluyen en esta entrega
y en el repositorio compartido. La preparación contiene 2.000 transacciones y
24 columnas. Los negativos y los outliers están conservados e identificados.

## Abrir el dashboard en otro equipo

Para obtener la versión compartida desde GitHub:

```powershell
git clone --branch dev https://github.com/lazartej71/clickbuy-retail-analytics.git
cd clickbuy-retail-analytics
```

Si ya tenés el repositorio, guardá tus cambios locales antes de cambiar a `dev`
y ejecutar `git pull --ff-only origin dev`.

Descomprimir **toda la carpeta** antes de ejecutar. Abrir una terminal en esta carpeta,
donde están `app.py` y `requirements.txt`. Se recomienda Python 3.14.5, versión usada
en el desarrollo. En Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abrir `http://localhost:8501`. Detener con Ctrl+C. La instalación inicial requiere
conexión a PyPI; el tablero consulta los archivos locales. Si `python` no funciona,
consultar la alternativa con la ruta del ejecutable en `README.md`.

En Linux/macOS, crear y activar un entorno virtual e instalar `requirements.txt`;
el archivo completo de versiones corresponde a Windows. No hace falta regenerar
los datos para abrir el dashboard: el CSV preparado ya está incluido.

## Reproducción y comprobaciones

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m src.hito3
```

El primer comando ejecuta pruebas de ingesta, preparación, EDA y dashboard.
El segundo regenera los documentos del Hito 3 a partir del dataset completo.
Los comandos para reproducir las etapas anteriores están en `README.md`.
La copia incluye los notebooks con sus resultados guardados.

## Criterios para leer los resultados

Los informes de auditoría y EDA documentan etapas anteriores. Para las definiciones
finales del tablero y de la defensa, usar **el informe técnico final del Hito 3**:
las operaciones negativas son casos en revisión, no reversiones confirmadas.
El monto entregado positivo no es utilidad; el escenario con ajustes no representa
un ingreso neto definitivo. No se han demostrado efectos causales de descuentos,
canales o medios de pago. Esta precisión está explicada en el informe final.

## Organización de la carpeta

- `src/` y `app.py`: implementación modular.
- `tests/`: validaciones automatizadas.
- `notebooks/`: desarrollo documentado por etapas.
- `data/`: fuente oficial y dataset preparado.
- `reports/`: consigna, evidencias, informe y presentación.
- `assets/graficos/`: gráficos exportados.
- `.streamlit/config.toml`: configuración visual del tablero.
- `MANIFIESTO_SHA256.csv`: verificación de integridad de los archivos de esta copia.

No se incluyen `.venv`, `.git`, cachés ni respaldos locales. El manifiesto registra
los archivos de entrega excepto el propio manifiesto. No se necesita Git para
consultar los documentos o ejecutar el proyecto.
