# Avance Final — Predicción del Valor FOB (Minería No Metálica de Chile)

**Integrantes:** Andrea Santander, Marcos Vicuña, Abraham Pradenas.

## Resumen del Proyecto

Análisis histórico (2005–2024) y modelado predictivo del Valor FOB (en miles de USD) de las exportaciones chilenas de minería no metálica a partir del volumen físico, familia de producto, región de destino e indicadores macroeconómicos.

Debido al quiebre estructural por el superciclo de precios de 2020–2024, el modelo predictivo (`RandomForestRegressor`) se acotó al régimen estable **2005–2019** con partición temporal estricta:

- **Dataset original (2005–2024):** 18.540 registros
- **Exportaciones activas (FOB > 0):** 7.594 registros
- **Régimen estable (2005–2019):** 5.920 registros
- **Entrenamiento (2005–2016):** 4.798 registros (81,0%)
- **Prueba (2017–2019):** 1.122 registros (19,0%)

## Resultados en Conjunto de Prueba (2017–2019)

| Modelo | MAE (Miles USD) | RMSE (Miles USD) | MAPE (%) | R² |
| :--- | ---: | ---: | ---: | ---: |
| Referencia 1: Media de Y (Entrenamiento) | 7.874,17 | 21.853,12 | 742.413,46% | -0,0029 |
| Referencia 2: Regresión Lineal (1 variable: Volumen) | 7.265,33 | 20.904,47 | 678.755,32% | 0,0822 |
| **Modelo Final: Random Forest** | **2.704,82** | **13.085,81** | **34.131,25%** | **0,6404** |

## Archivos del Avance Final

- `notebooks/04_Modelado_Final_Streamlit.ipynb`: Entrenamiento, evaluación comparativa y exportación de artefactos.
- `powerbi/Exportaciones No Metálicas Final.pbix`: Tablero interactivo de motivación, datos, EDA y conclusiones.
- `src/app_final/`: Aplicación final en Streamlit (`app.py`, `modelo_rf_2019.zip`, `metricas_comparacion.csv`, `metadatos_streamlit.json`, `requirements.txt` y `instrucciones_para_abrir_streamlit.txt`).

## Cómo ejecutar el Streamlit final

1. Descargar la carpeta `src/app_final/` y descomprimir `modelo_rf_2019.zip` para obtener `modelo_rf_2019.joblib` en la misma carpeta.
2. Abrir una terminal dentro de `src/app_final/` e instalar dependencias (solo la primera vez): `pip install -r requirements.txt`
3. Iniciar la aplicación ejecutando: `streamlit run app.py` (si el comando no es reconocido, usar `python -m streamlit run app.py`).
