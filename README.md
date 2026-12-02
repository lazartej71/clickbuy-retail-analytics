# Click&Buy Latam — Retail Analytics

Trabajo Práctico Integrador de **Introducción al Análisis de Datos**.

**Integrantes:** Jorge Exequiel Lazarte y Juan Díaz.

**Entrega compartida:** consultar [LEER_PRIMERO.md](LEER_PRIMERO.md) para localizar
los documentos finales e instalar el proyecto. La rama de colaboración es `dev`;
incluye el dataset oficial y el preparado, además del código y los informes.

## Objetivo

Analizar el rendimiento comercial de un comercio electrónico, identificar patrones
de ventas, evaluar canales de venta y métodos de pago, estudiar cancelaciones y
devoluciones y proponer estrategias para maximizar los ingresos netos.

## Estado del proyecto

- **Hito 1 — completo.** Ingesta y auditoría (`01_ingesta_auditoria.ipynb`) y preparación
  de datos (`02_preparacion_datos.ipynb`): deduplicación por clave primaria, imputación
  justificada de nulos, normalización de strings, parseo de fechas, conversión de precios
  y detección de outliers con IQR y Z-score. Dataset limpio en
  `data/processed/ecommerce_retail_limpio.csv` y ficha técnica en `reports/ficha_tecnica_calidad.md`.
- **Hito 2 — completo.** EDA en `03_eda.ipynb`: estadística univariada, histogramas con KDE,
  boxplots segmentados, scatter plots, correlación de Pearson con diagnóstico de causalidad y
  hallazgos de negocio en `reports/hallazgos_eda.md`. Gráficos en `assets/graficos/`.
- **Hito 3 — implementado para revisión.** Dashboard local en Streamlit (`app.py`),
  propuesta estratégica, informe técnico y presentación PDF. Se distinguen montos
  entregados positivos de operaciones negativas en revisión. Los criterios comerciales
  y la interpretación contable quedan sujetos a validación; no se afirma ingreso neto definitivo.

## Ejecutar el dashboard y generar la entrega del Hito 3

Con el entorno existente, desde la raíz del repositorio:

```powershell
# Solo si falta el CSV preparado o cambió la fuente:
.\.venv\Scripts\python.exe -m src.cleaning
# Informe técnico, propuesta y presentación con datos del dataset completo:
.\.venv\Scripts\python.exe -m src.hito3
# Tablero local:
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abrir `http://localhost:8501`. Detener el servidor con Ctrl+C. En Linux/macOS,
usar `python` con el entorno activo. No se requiere un servicio externo ni publicar datos.

El tablero ofrece filtros de fecha, categoría, canal, pago y estado; indicadores con
definiciones, gráficos interactivos, tabla de revisión y descarga del subconjunto visible.
Las tasas y tickets usan denominadores explícitos. Una selección vacía muestra un aviso.
Los PDF siempre describen el dataset completo, no el filtro actual.

- `src/dashboard.py`: filtros e indicadores comprobables, sin alterar datos.
- `src/hito3.py`: generador reproducible de documentos con validación del dataset preparado.
- `reports/informe_tecnico_final.pdf` y `.md`: informe formal y fuente editable.
- `reports/propuesta_estrategica.md`: acciones propuestas y seguimiento.
- `reports/presentacion_hito3.pdf`: siete diapositivas; GAT junto al número de la
  tercera, al 50 % de su tamaño, según la consigna.
- `reports/guion_presentacion.md`: secuencia de exposición y demo.
- `reports/hito3_indicadores_estado.csv`: tabla de respaldo de los indicadores.
- `tests/test_dashboard.py`: denominadores, filtros, ausencia de datos, conservación
  de negativos, navegación con Streamlit AppTest y documentos PDF.

**Criterio comercial:** el KPI principal es monto de pedidos entregados con cantidad
positiva y monto no negativo. El escenario que suma negativos se muestra separado,
sin asumir que sean reintegros confirmados. No se estima utilidad ni causalidad.
Esta precisión reemplaza, para el Hito 3, la interpretación provisional de ingresos
netos/reversiones del Hito 2. Los materiales de Juan se conservan para trazabilidad.

## Ejecutar la auditoría con el entorno existente

Desde la raíz del repositorio, donde está este README:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m src.audit
.\.venv\Scripts\python.exe -m src.cleaning
.\.venv\Scripts\python.exe -m src.eda
.\.venv\Scripts\python.exe -m notebook
```

Abrir `notebooks/01_ingesta_auditoria.ipynb`, seleccionar el intérprete de `.venv`
y ejecutar todas las celdas. El notebook funciona desde la raíz o `notebooks/`.
En Linux/macOS, utilizar `python` con el entorno ya activado.

- Fuente exclusiva: `data/raw/unidad6-grupo1-ecommerce-retail.csv`.
- Consigna: `reports/E-Commerce y Retail.pdf`; se utiliza `pypdf` para su lectura.
- `src/ingestion.py`: existencia, UTF-8 estricto, encabezado exacto y ancho de filas.
  Conserva anomalías de negocio y solo interpreta campos vacíos como nulos.
- `src/audit.py`: controles reutilizables y generación de informes; las conversiones
  son auxiliares y no reemplazan los datos originales.
- `reports/diccionario_datos.md`: tipos actuales, esquema propuesto y calidad por variable.
- `reports/auditoria_inicial.md` y `.csv`: resultados, matriz de controles e hipótesis.
- `tests/test_ingestion.py`: carga, errores de archivo/estructura/codificación,
  independencia del directorio de ejecución e integridad del dataset.
- `src/cleaning.py`: pipeline de preparación del Hito 1. Genera
  `data/processed/ecommerce_retail_limpio.csv`, `reports/ficha_tecnica_calidad.md`,
  `reports/registro_transformaciones.csv` y `reports/outliers_resumen.csv`.
- `tests/test_cleaning.py`: unicidad de la clave, ausencia de nulos, tipos, coherencia
  producto–categoría, conciliación de montos, marcado de negativos y outliers.
- `src/eda.py`: estadística descriptiva, η² y V de Cramér con pruebas de permutación,
  ingreso neto por estado y generación de `reports/hallazgos_eda.md` y tablas `reports/eda_*.csv`.
  Requiere el dataset limpio (`python -m src.cleaning`).
- `tests/test_eda.py`: cálculos estadísticos, separación de ingresos y hallazgos.

La auditoría regenera sus informes; cleaning genera también el CSV preparado.
El notebook de auditoría comprueba el SHA-256
del archivo antes y después y la igualdad del DataFrame original. Los conteos se
calculan sobre todas las filas, incluyendo duplicados; los controles pueden solaparse.
Las pruebas negativas usan copias temporales del archivo oficial, no nuevas fuentes de análisis.

## Tecnologías

- Python: lenguaje de programación.
- Pandas y NumPy: procesamiento y análisis de datos.
- Jupyter e ipykernel: notebooks y ejecución interactiva.
- Matplotlib, Seaborn y Plotly: visualizaciones.
- Streamlit: futuro dashboard interactivo.
- pytest: pruebas automatizadas en próximas etapas.
- Git y GitHub: control de versiones y colaboración.

## Estructura

```text
clickbuy-retail-analytics/
├── data/
│   ├── raw/              # Dataset original, sin modificaciones
│   │   └── .gitkeep
│   └── processed/        # Datos derivados de futuros procesos
│       └── .gitkeep
├── notebooks/            # 01_ingesta_auditoria, 02_preparacion_datos y 03_eda
│   └── .gitkeep
├── src/                  # ingestion.py, audit.py, cleaning.py y eda.py
│   └── .gitkeep
├── assets/
│   └── graficos/          # Visualizaciones exportadas
│       └── .gitkeep
├── reports/              # Consigna, diccionario, auditoría y ficha técnica (.md/.csv)
│   └── .gitkeep
├── tests/                # test_ingestion.py, test_cleaning.py y test_eda.py
│   └── .gitkeep
├── .venv/                # Entorno local; excluido de Git
├── app.py
├── requirements.txt      # Dependencias directas con versiones exactas
├── requirements-lock.txt # Versiones del entorno completo
├── README.md
└── .gitignore
```

## Instalación

Usar **Python 3.14.5** para reproducir el entorno inicial y tener Git instalado.
Ejecutar los comandos desde la raíz del repositorio, donde está este README.
El entorno virtual no se comparte: cada integrante debe crear el suyo.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
```

Si `python` apunta a un acceso de Microsoft Store que no funciona, utilizar la
ruta del ejecutable instalado. En el equipo de inicialización:

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\python.exe" -m venv .venv
```

La activación es opcional: `.\.venv\Scripts\Activate.ps1`. Usar directamente el
ejecutable del entorno evita depender de la política de ejecución de PowerShell.

### Linux o macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

`requirements-lock.txt` captura también las dependencias transitivas del entorno
inicial de Windows. Para otro sistema operativo, instalar `requirements.txt`:
algunas dependencias del archivo completo pueden ser específicas de Windows.
La instalación necesita acceso a PyPI.

### Abrir Jupyter

```powershell
.\.venv\Scripts\python.exe -m notebook
```

En Linux o macOS, con el entorno activo: `python -m notebook`. Al trabajar en un
editor, seleccionar el intérprete de `.venv`. El dashboard aún no está disponible.

## Convenciones de trabajo

- Conservar los archivos originales en `data/raw/` sin sobrescribirlos.
- Guardar las futuras transformaciones en `data/processed/`.
- Extraer lógica reutilizable a `src/` y mantener los notebooks explicativos.
- Documentar supuestos, procedimientos y resultados en español.
- No versionar entornos virtuales ni secretos. Se incluyen los dos CSV del trabajo
  práctico para reproducir la entrega compartida; otros archivos de datos se
  excluyen por defecto y requieren revisión antes de publicarlos.
- Actualizar las versiones y el archivo completo de dependencias de manera
  deliberada, comprobando compatibilidad con `python -m pip check`.
- Mantener las pruebas de ingesta y auditoría en `tests/` y ampliarlas cuando
  se implemente la preparación de datos.
- Realizar commits y push únicamente con autorización de los integrantes.
