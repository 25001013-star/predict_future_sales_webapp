# Predict Future Sales · Web App

Web app en **Streamlit** para el caso *Predict Future Sales* (1C Company,
tiendas de Rusia, 2013–2015). Tiene dos vistas:

| Vista | Qué hace | ¿Necesita el API? |
|---|---|---|
| **Dashboard** | Analítica de las ventas históricas con filtros, KPIs y 5 gráficas | No |
| **Predicción** | Estima las ventas del mes (`item_cnt_month`) para uno o varios pares tienda-producto | Sí |

Es el Proyecto 3 del curso Product Development. Consume el API
[`predict_future_sales_api`](https://github.com/25001013-star/predict_future_sales_api), que sirve el
modelo XGBoost del Proyecto 2.

## Arquitectura

```
Usuario ──► Web app (Streamlit :8501) ──HTTP/JSON──► API (FastAPI :8000) ──► pipeline .pkl
               │
               └── data/*.parquet (historial agregado: dashboard y cálculo de lags)
```

Capas (cada una con una sola responsabilidad):

```
app.py                  Punto de entrada: configura la página y enruta
.streamlit/config.toml  Tema claro y oscuro (paleta vintage sobria)
core/config.py          URL del API, menú, nombres en español, paleta
services/data.py        Carga con caché, filtros, agregaciones y cálculo de lags
services/api.py         Cliente HTTP del API y manejo de errores
services/validacion.py  Reglas de coherencia entre variables
components/             Menú lateral, filtros, KPIs, gráficas y formularios
views/dashboard.py      Pantalla del dashboard
views/prediccion.py     Pantalla de predicción (uno y varios pares)
data/                   Datos agregados en parquet (10 MB)
tests/                  Pruebas con streamlit.testing y pytest
```

## Instalación

Con conda (recomendado):

```bash
conda create -n pfs_webapp python=3.11 -y
conda activate pfs_webapp
pip install -r requirements.txt
```

Con venv y pip:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

## Ejecución

1. Clona el [API](https://github.com/25001013-star/predict_future_sales_api) junto a este repo y
   levántalo en otra terminal (ver su README):

   ```bash
   cd ../predict_future_sales_api
   uvicorn app.main:app --port 8000
   ```

2. Levanta la web app:

   ```bash
   streamlit run app.py
   ```

3. Abre <http://localhost:8501>.

La URL del API se lee de la variable de entorno `SALES_API_URL`
(por defecto `http://127.0.0.1:8000`):

```powershell
$env:SALES_API_URL = "http://otro-servidor:8000"   # PowerShell
streamlit run app.py
```

```bash
SALES_API_URL=http://otro-servidor:8000 streamlit run app.py   # bash
```

## Dashboard

- **Filtros en una fila:** tienda (varias), categoría (varias) y rango de
  meses. Todo se recalcula al cambiarlos.
- **KPIs:** unidades vendidas, ingresos, unidades por mes y tienda con más
  ventas. Con filtros activos muestran la variación % contra el total.
- **Gráficas** (a todo el ancho):
  1. Evolución mensual de las unidades, con diciembre resaltado.
  2. Ventas por tienda, ordenadas.
  3. Ventas por categoría (top 20) y productos más vendidos (top 15).
  4. Heatmap de unidades por tienda (o grupo de categoría) y mes.
  5. Estacionalidad: promedio por mes del año, en dos paneles (unidades e
     ingresos, sin doble eje).
- **Tabla expandible** con los datos filtrados por mes, tienda y categoría.
- Nombres en español; las tiendas y productos llevan su ID junto al nombre
  original en ruso.

## Predicción

Al elegir tienda, producto y mes, la app **calcula las 24 variables del
modelo desde el historial**, con la misma lógica del operador
`LagFeatureBuilder` del Proyecto 2 (verificado con 200 filas del
pipeline en `tests/test_app.py`). Luego el usuario puede ajustarlas.

**Valores iniciales:** la combinación típica, es decir, la tienda y el
producto más frecuentes del historial (tienda 31 y producto 5822), con sus
variables calculadas para noviembre de 2015. El botón **+** de la matriz
también agrega un par típico.

| Tipo de variable | Control |
|---|---|
| Continua (lags de ventas, precio) | Slider (un par) o campo numérico (varios pares) |
| Conteo (antigüedad en meses) | Campo numérico con flechas |
| ID (tienda, producto) | Lista con búsqueda que muestra `ID · nombre` |
| Derivada (categoría, mes del año, días del mes) | Solo lectura: sale del producto y del mes |
| Opcional (precio, antigüedades) | Casilla **No disponible**: se envía `null` y el pipeline la imputa |

**Una combinación:** formulario con secciones plegables y botón
**Predecir**. El resultado se abre en un modal con la predicción, la
fecha (`dd/mm/aaaa - HH:mm:ss`), el UUID y, si el mes ya pasó, la venta
real.

**Varias combinaciones:** matriz donde cada fila es una variable y cada
columna un par. Los botones **+** y **−** agregan o quitan pares (de 1 a
8). El botón **Predecir n pares** abre un modal con la tabla de
resultados.

### Validaciones de coherencia

El API valida tipos; la web app además evita combinaciones imposibles:

- Ventas del par ≤ ventas del producto en el mismo rezago.
- Ventas de la categoría en la tienda ≤ ventas de la tienda y de la
  categoría.
- Antigüedad del par ≤ antigüedad del producto ≤ mes a predecir.
- La categoría, el mes del año y los días del mes se derivan del producto
  y del mes (no se editan).

### Mensajes de error

| Situación | Mensaje |
|---|---|
| El API no está corriendo | "No se pudo conectar con el API en …" |
| El API tarda más de 15 s | "El API tardó más de 15 segundos…" |
| El API rechaza los datos (422) | "El API rechazó los datos: columna: motivo" |
| Error interno (500) | "El API respondió con error 500…" |

El dashboard sigue funcionando aunque el API esté apagado.

## Tema visual

`.streamlit/config.toml` define un tema **claro** (papel crema, sepia) y
uno **oscuro** (café tostado), con la misma paleta categórica de tonos
vintage: óxido, verde petróleo, mostaza y café. Las gráficas de Plotly
usan `theme="streamlit"` y toman esos colores; la escala del heatmap se
elige según el tema activo (`st.context.theme.type`).

## Datos

`data/` contiene el historial **agregado por mes, tienda y producto**
(no las transacciones crudas), generado desde el [repositorio de
investigación](https://github.com/25001013-star/fs-pd-predict-future-sales) con:

```bash
python -m predict_future_sales.export_product \
    --api-dir ../predict_future_sales_api \
    --webapp-dir ../predict_future_sales_webapp
```

| Archivo | Contenido |
|---|---|
| `historial_mensual.parquet` | Unidades netas, unidades recortadas [0, 20], ingresos y precio por mes, tienda y producto |
| `tiendas.parquet` | ID, nombre en ruso, ciudad y tienda duplicada |
| `categorias.parquet` | ID, nombre en español, grupo y nombre en ruso |
| `productos.parquet` | ID, nombre y categoría |
| `pares_test.parquet` | Los 214,200 pares de `test.csv` |
| `validacion_features.parquet` | 200 filas calculadas por el pipeline, para las pruebas |

## Pruebas y estilo

```bash
pip install -r requirements-dev.txt
pytest            # 8 pruebas; las de predicción se omiten si el API no responde
ruff check .      # PEP 8 a 79 columnas, docstrings Google y type hints
```
