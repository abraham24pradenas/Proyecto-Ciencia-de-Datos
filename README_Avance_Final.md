# Avance Final — Predicción del Valor FOB en Exportaciones de Minería No Metálica de Chile

**Integrantes:** Andrea Santander, Marcos Vicuña, Abraham Pradenas

---

## 1. Objetivo del Avance Final

Construir y desplegar una solución integral de análisis exploratorio y modelado predictivo capaz de estimar el **Valor FOB (en miles de USD)** de las exportaciones chilenas de minería no metálica a partir de características físicas del envío, el tipo de mineral, el mercado de destino y variables macroeconómicas.

El trabajo se integró en dos herramientas complementarias:
- **Power BI (`powerbi/Exportaciones No Metálicas Final.pbix`):** Tablero ejecutivo interactivo orientado a la motivación del problema, exploración de datos (EDA), comparación por familia de producto y destino, identificación del quiebre estructural post-2019 y conclusiones de negocio.
- **Streamlit (`src/app_final/app.py`):** Aplicación web interactiva para auditar el rendimiento del modelo frente a líneas base y ejecutar simulaciones de Valor FOB en vivo con alertas de extrapolación.

---

## 2. Cómo se construyó el proyecto (Metodología y Pipeline)

El desarrollo del avance final, documentado en `notebooks/04_Modelado_Final_Streamlit.ipynb`, siguió cinco etapas secuenciales sobre la base consolidada `data/processed/Mineria_Final.csv`:

1. **Filtrado de registros activos:** Del total original de **18.540 registros (2005–2024)** se conservaron únicamente las exportaciones con operación efectiva (`Valor_FOB_Miles_USD > 0`), obteniendo **7.594 registros activos (41,0%)**.
2. **Recorte al régimen estable (2005–2019) y partición temporal estricta:** Se restringió el dominio de modelado a **5.920 registros (2005–2019)** y se dividió cronológicamente sin mezcla aleatoria para evitar fuga de datos (*data leakage*):
   - **Entrenamiento (2005–2016):** 4.798 registros (81,0%).
   - **Prueba (2017–2019):** 1.122 registros (19,0%).
3. **Preprocesamiento reproducible (`Pipeline` + `ColumnTransformer`):**
   - **Variables numéricas** (`Volumen_Fisico_Ton`, `PIB_Pais_Destino`, `Crecimiento_PIB_Destino_%`, `Inflacion_Destino_%`, `Tipo_Cambio_Promedio_USD_CLP`): imputación por mediana (`SimpleImputer`) y estandarización (`StandardScaler`).
   - **Variables categóricas** (`Familia_Producto`, `Region_Destino`): codificación binaria con manejo seguro de categorías nuevas (`OneHotEncoder(handle_unknown="ignore")`).
4. **Entrenamiento y comparación justa:** Sobre exactamente los mismos **1.122 registros de prueba (2017–2019)** se evaluaron dos soluciones base obligatorias (`DummyRegressor` con la media histórica y `LinearRegression` usando solo volumen físico) frente al modelo final **`RandomForestRegressor`** (`n_estimators=100`, `random_state=42`).
5. **Empaquetado y despliegue en Streamlit:** Se exportaron el pipeline entrenado (`modelo_rf_2019.joblib`, comprimido en `modelo_rf_2019.zip` para respetar el límite web de GitHub), la tabla de métricas (`metricas_comparacion.csv`) y los rangos históricos de entrenamiento (`metadatos_streamlit.json`) para alimentar el simulador en vivo.

---

## 3. Decisión clave: ¿Por qué se separó el modelado hasta 2019?

El análisis exploratorio en Power BI evidenció un **quiebre estructural severo a partir de 2020** impulsado por la pandemia y el superciclo internacional de precios (especialmente en el **litio** y el **yodo** durante 2020–2024).

- En ese periodo, el Valor FOB se disparó de forma abrupta debido a shocks exógenos de precios internacionales que **no responden proporcionalmente** al volumen físico exportado ni a las variables macroeconómicas disponibles en el dataset.
- Mezclar el régimen normal (2005–2019) con el superciclo (2020–2024) distorsiona los patrones aprendidos por los árboles de decisión y degrada la capacidad de generalización en ambos escenarios.
- Por rigor metodológico, se decidió **entrenar y validar exclusivamente sobre el régimen estable 2005–2019**, dejando el periodo 2020–2024 documentado en Power BI como evidencia del cambio de régimen y declarando explícitamente esta frontera de uso dentro de la aplicación Streamlit.

---

## 4. Resultados y Análisis Técnico

### 4.1 Comparación en conjunto de prueba (2017–2019)

| Modelo | MAE (Miles USD) | RMSE (Miles USD) | MAPE (%) | R² |
| :--- | ---: | ---: | ---: | ---: |
| Referencia 1: Media de Y (Entrenamiento) | 7.874,17 | 21.853,12 | 742.413,46% | -0,0029 |
| Referencia 2: Regresión Lineal (1 variable: Volumen) | 7.265,33 | 20.904,47 | 678.755,32% | 0,0822 |
| **Modelo Final: Random Forest** | **2.704,82** | **13.085,81** | **34.131,25%** | **0,6404** |

### 4.2 Control de sobreajuste: Random Forest (Entrenamiento vs. Prueba)

| Partición | MAE (Miles USD) | RMSE (Miles USD) | MAPE (%) | R² |
| :--- | ---: | ---: | ---: | ---: |
| Entrenamiento (2005–2016) | 519,56 | 1.913,60 | 3.744,22% | 0,9860 |
| Prueba (2017–2019) | 2.704,82 | 13.085,81 | 34.131,25% | 0,6404 |

### 4.3 Interpretación de los resultados

- **Salto de desempeño frente a soluciones simples:** Predecir con la media histórica no explica la varianza (R² = -0,0029), y usar únicamente el volumen físico con regresión lineal apenas mejora el ajuste (R² = 0,0822). El **Random Forest** reduce el error absoluto medio (MAE) en **65,6%** frente a la media y en **62,8%** frente a la regresión simple (bajando a **2.704,82 miles de USD**), mientras eleva el **R² a 0,6404**. Esto confirma que el volumen físico por sí solo no explica el Valor FOB: es indispensable capturar la interacción no lineal entre toneladas, familia de producto (dado que el precio unitario por tonelada de litio o yodo es muy superior al de otros no metálicos), región de destino y contexto macroeconómico.
- **Comportamiento del MAPE:** El MAPE resulta extremadamente elevado en los tres modelos debido a la existencia de **microexportaciones** con Valor FOB muy cercano a cero; en esos casos, una diferencia pequeña en miles de dólares produce errores porcentuales desproporcionados. Por esta razón, la evaluación principal se sustenta en **MAE, RMSE y R²**.
- **Brecha entre entrenamiento y prueba:** El modelo presenta un ajuste alto en entrenamiento (R² = 0,9860, MAE = 519,56) frente a prueba (R² = 0,6404, MAE = 2.704,82). Esta brecha indica cierto sobreajuste propio de un Random Forest sin restricción de profundidad evaluado en un horizonte futuro (2017–2019) con alta dispersión en envíos de gran monto, aunque conserva una capacidad predictiva sólida y consistentemente superior a las líneas base.
- **Limitación de extrapolación y mitigación en la app:** Los algoritmos basados en árboles no extrapolan fuera del rango observado en entrenamiento (2005–2019). Para evitar interpretaciones erróneas en uso real, el simulador en Streamlit contrasta automáticamente cada dato ingresado contra los rangos históricos de `metadatos_streamlit.json` y despliega una **advertencia visible de extrapolación** cuando se exceden dichos límites.

---

## 5. Conclusiones del Proyecto

El proyecto demuestra que es viable estimar el Valor FOB de las exportaciones chilenas de minería no metálica con una mejora sustancial sobre métodos tradicionales siempre que se respete la estructura económica del mercado:

- **El valor está determinado por interacciones no lineales, no solo por volumen:** Modelar el sector requiere combinar el volumen físico con la familia de mineral, la región de destino y el contexto macroeconómico. Por eso un enfoque no lineal como `RandomForestRegressor` supera ampliamente a una regresión simple basada en toneladas (R² = 0,6404 frente a 0,0822).
- **El análisis exploratorio es indispensable antes de modelar:** Detectar en Power BI el quiebre estructural de 2020–2024 evitó contaminar el entrenamiento con precios extraordinarios del superciclo, permitiendo entregar una herramienta confiable como referencia comercial para condiciones normales de mercado (2005–2019).
- **Transparencia y valor operativo:** Integrar el análisis histórico en Power BI con un simulador en Streamlit que alerta sobre extrapolaciones convierte el modelo en un insumo práctico y auditable para la toma de decisiones, dejando claras sus fronteras de aplicación.

---

## 6. Instrucciones de Ejecución

Para poner en marcha la aplicación interactiva final de Streamlit en un entorno local y probar el simulador predictivo:

1. Clonar o descargar el repositorio y descomprimir `modelo_rf_2019.zip` dentro de `src/app_final/` para obtener el archivo `modelo_rf_2019.joblib`.
2. Abrir una terminal en la carpeta raíz del proyecto e instalar las dependencias requeridas ejecutando: `pip install -r src/app_final/requirements.txt`
3. Ejecutar la aplicación final con el comando de Streamlit: `streamlit run src/app_final/app.py` *(como alternativa, se incluye la guía rápida en `src/app_final/instrucciones_para_abrir_streamlit.txt`)*.

---

## 7. Estructura del Repositorio de GitHub

El repositorio mantiene una organización modular que conserva el historial completo de todos los avances del proyecto:

```text
Proyecto-Ciencia-de-Datos/
├── data/
│   ├── raw/
│   │   ├── Exportaciones-Chilenas-Valorizadas...
│   │   ├── Exportaciones-Fisicas-por-Pais...
│   │   └── Produccion_1996-2024a.xls
│   └── processed/
│       ├── DATASET COMPLETO.csv.xlsx
│       ├── Mineria_Enriquecida_Corregida.csv
│       ├── Mineria_Final.csv
│       └── Mineria_Integrada_Consistente...
├── docs/
│   ├── Propuestas de Nuevas Variables...
│   └── Reporte nuevo dataset.pdf
├── figures/
│   └── .gitkeep
├── notebooks/
│   ├── 01_exploracion.ipynb
│   ├── 04_Modelado_Final_Streamlit.ipynb
│   ├── Avance_3_Taller_CD.ipynb
│   └── Integración_de_APIs (1).ipynb
├── powerbi/
│   └── Exportaciones No Metálicas Final.pbix
├── src/
│   ├── app/
│   │   ├── Inicio.py
│   │   └── pages/
│   │       ├── 1_EDA.py
│   │       └── 2_Hallazgos.py
│   └── app_final/
│       ├── app.py
│       ├── instrucciones_para_abrir_streamlit.txt
│       ├── metadatos_streamlit.json
│       ├── metricas_comparacion.csv
│       ├── modelo_rf_2019.zip
│       └── requirements.txt
├── Avance 1.pptx
├── requirements.txt
├── README.md                 (Documentación del Avance 1)
├── README_Avance2.md         (Documentación detallada del Avance 2)
├── README_Avance3.md         (Documentación del Avance 3)
└── README_Avance_Final.md    (Documentación del Avance Final - Este archivo)
```
