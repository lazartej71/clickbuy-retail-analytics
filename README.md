# Click&Buy Latam — Retail Analytics

Trabajo Práctico Integrador de **Introducción al Análisis de Datos**.

**Integrantes:** Jorge Exequiel Lazarte y Juan Díaz.

## Objetivo

Analizar el rendimiento comercial de un comercio electrónico, identificar patrones
de ventas, evaluar canales de venta y métodos de pago, estudiar cancelaciones y
devoluciones y proponer estrategias para maximizar los ingresos netos.

## Estado del proyecto

Etapa 1: inicialización de la arquitectura y del entorno de desarrollo.
Todavía no se implementaron limpieza de datos, análisis ni dashboard. No se
incluyen datos ficticios ni se modifica el dataset original. `app.py` contiene
solo la documentación del futuro punto de entrada.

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
├── notebooks/            # Exploración y análisis documentado
│   └── .gitkeep
├── src/                  # Módulos reutilizables de Python
│   └── .gitkeep
├── assets/
│   └── graficos/          # Visualizaciones exportadas
│       └── .gitkeep
├── reports/              # Informes y conclusiones
│   └── .gitkeep
├── tests/                # Pruebas de los futuros módulos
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
- No versionar entornos virtuales, secretos ni archivos de datos por defecto.
  Las carpetas de datos conservan sus `.gitkeep`; cualquier publicación de datos
  requiere revisar previamente su contenido y autorización.
- Actualizar las versiones y el archivo completo de dependencias de manera
  deliberada, comprobando compatibilidad con `python -m pip check`.
- Agregar pruebas en `tests/` cuando exista lógica que validar. En esta etapa
  no hay pruebas funcionales porque aún no hay funcionalidades implementadas.
- Realizar commits y push únicamente con autorización de los integrantes.
