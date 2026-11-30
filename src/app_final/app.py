import json
from pathlib import Path
import altair as alt
import joblib
import pandas as pd
import streamlit as st

# ==============================================================================
# CONFIGURACIÓN GENERAL
# ==============================================================================
st.set_page_config(
    page_title="Predicción Valor FOB - Minería No Metálica Chile",
    layout="wide",
)

GITHUB_URL = "https://github.com/abraham24pradenas/Proyecto-Ciencia-de-Datos"

BASE_DIR = Path(__file__).resolve().parent
MODELO_PATH = BASE_DIR / "modelo_rf_2019.joblib"
METRICAS_PATH = BASE_DIR / "metricas_comparacion.csv"
METADATOS_PATH = BASE_DIR / "metadatos_streamlit.json"

FAMILIAS_DEFAULT = [
    "Litio",
    "Yodo",
    "Potasio y Fertilizantes",
    "Otros No Metálicos",
]
REGIONES_DEFAULT = [
    "Asia-Pacífico",
    "Europa No-UE",
    "Medio Oriente y Norte de África (MENA)",
    "Mercosur",
    "Norteamérica",
    "Resto de LATAM y Caribe",
    "Unión Europea",
    "África Subsahariana",
]


def parchar_modelo_sklearn(obj, visitados=None):
    """Corrige atributos internos faltantes por diferencia de versión de scikit-learn."""
    from sklearn.impute import SimpleImputer

    if visitados is None:
        visitados = set()
    if id(obj) in visitados or obj is None:
        return
    visitados.add(id(obj))

    if isinstance(obj, SimpleImputer) and not hasattr(obj, "_fill_dtype"):
        if hasattr(obj, "_fit_dtype"):
            obj._fill_dtype = obj._fit_dtype
        elif hasattr(obj, "statistics_"):
            obj._fill_dtype = obj.statistics_.dtype

    if hasattr(obj, "steps") and isinstance(obj.steps, list):
        for _, paso in obj.steps:
            parchar_modelo_sklearn(paso, visitados)

    if hasattr(obj, "transformers_") and isinstance(obj.transformers_, list):
        for _, trans, _ in obj.transformers_:
            parchar_modelo_sklearn(trans, visitados)

    if hasattr(obj, "transformers") and isinstance(obj.transformers, list):
        for item in obj.transformers:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                parchar_modelo_sklearn(item[1], visitados)


@st.cache_resource
def cargar_modelo():
    # Parche de compatibilidad entre versiones de scikit-learn (Colab vs. local)
    import sklearn.compose._column_transformer as ct
    if not hasattr(ct, "_RemainderColsList"):
        class _RemainderColsList(list):
            pass
        ct._RemainderColsList = _RemainderColsList

    modelo_cargado = joblib.load(MODELO_PATH)
    parchar_modelo_sklearn(modelo_cargado)
    return modelo_cargado


@st.cache_data
def cargar_metricas():
    return pd.read_csv(METRICAS_PATH)


@st.cache_data
def cargar_metadatos():
    if METADATOS_PATH.exists():
        with open(METADATOS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def obtener_lista(meta, claves_posibles, default):
    for clave in claves_posibles:
        if clave in meta and isinstance(meta[clave], list) and len(meta[clave]) > 0:
            return meta[clave]
    return default


def obtener_valor_base(meta, var_name, default_val):
    for contenedor in [
        "rangos_numericos",
        "medianas",
        "valores_default",
        "defaults",
        "estadisticas",
        "rangos",
    ]:
        if contenedor in meta and isinstance(meta[contenedor], dict):
            sub = meta[contenedor].get(var_name)
            if isinstance(sub, (int, float)):
                return float(sub)
            if isinstance(sub, dict):
                for k in ["mediana", "median", "default", "mean", "media"]:
                    if k in sub and isinstance(sub[k], (int, float)):
                        return float(sub[k])
    return float(default_val)


def obtener_rango(meta, var_name, default_min, default_max):
    """Extrae (min, max) históricos desde metadatos_streamlit.json o usa respaldo."""
    contenedores = [
        "rangos_numericos",
        "rangos",
        "estadisticas",
        "limites",
        "variables_numericas",
        "numericas",
    ]
    for contenedor in contenedores:
        if contenedor in meta and isinstance(meta[contenedor], dict):
            sub = meta[contenedor].get(var_name)
            if isinstance(sub, dict):
                v_min = None
                v_max = None
                for k_min in ["min", "minimo", "min_val", "p01"]:
                    if k_min in sub and isinstance(sub[k_min], (int, float)):
                        v_min = float(sub[k_min])
                        break
                for k_max in ["max", "maximo", "max_val", "p99"]:
                    if k_max in sub and isinstance(sub[k_max], (int, float)):
                        v_max = float(sub[k_max])
                        break
                if v_min is not None and v_max is not None:
                    return v_min, v_max
            elif isinstance(sub, (list, tuple)) and len(sub) == 2:
                if all(isinstance(x, (int, float)) for x in sub):
                    return float(sub[0]), float(sub[1])
    return float(default_min), float(default_max)


# Verificación de archivos obligatorios
archivos_faltantes = [p.name for p in [MODELO_PATH, METRICAS_PATH] if not p.exists()]
if archivos_faltantes:
    st.error(
        f"Faltan archivos en la carpeta: {', '.join(archivos_faltantes)}. "
        "Cópialos desde Colab junto a app.py."
    )
    st.stop()

modelo = cargar_modelo()
df_metricas = cargar_metricas()
metadatos = cargar_metadatos()

# ==============================================================================
# ENCABEZADO FIJO
# ==============================================================================
col_titulo, col_github = st.columns([4, 1], vertical_alignment="center")
with col_titulo:
    st.title("Predicción del Valor FOB — Minería No Metálica de Chile")
with col_github:
    st.link_button("Repositorio GitHub", GITHUB_URL, use_container_width=True)

st.caption(
    "Modelo final: RandomForestRegressor | Régimen estable 2005–2019 (5.920 registros activos) | "
    "Entrenamiento: 2005–2016 (4.798) | Evaluación: 2017–2019 (1.122)"
)
st.divider()

# ==============================================================================
# PESTAÑAS PRINCIPALES
# ==============================================================================
tab_metricas, tab_prediccion = st.tabs(
    ["1. Rendimiento y Comparación", "2. Predicción en Vivo"]
)

# ------------------------------------------------------------------------------
# PESTAÑA 1: MÉTRICAS FINALES Y COMPARACIÓN CON SOLUCIONES BASE
# ------------------------------------------------------------------------------
with tab_metricas:
    st.subheader("Evaluación sobre el conjunto de prueba (2017–2019)")
    st.write(
        "Todos los modelos se evaluaron sobre exactamente los mismos **1.122 registros de prueba** "
        "(exportaciones activas entre 2017 y 2019) para comprobar cuánto mejora el **Random Forest** "
        "frente a soluciones simples."
    )

    col_tabla, col_grafico = st.columns([1.25, 1])

    with col_tabla:
        st.markdown("**Tabla comparativa de métricas**")
        st.dataframe(
            df_metricas,
            use_container_width=True,
            hide_index=True,
        )

    # --- BLOQUE OPCIONAL: GRÁFICO DE BARRAS MAE (borrar si el grupo prefiere solo tabla) ---
    with col_grafico:
        st.markdown("**Comparación de MAE (Miles USD — menor es mejor)**")
        col_modelo = df_metricas.columns[0]
        cols_mae = [c for c in df_metricas.columns if "mae" in c.lower()]
        if cols_mae:
            col_mae = cols_mae[0]
            df_mae = df_metricas[[col_modelo, col_mae]].copy()
            df_mae.columns = ["Modelo", "MAE"]
            orden_modelos = list(df_mae["Modelo"])

            grafico_mae = (
                alt.Chart(df_mae)
                .mark_bar(cornerRadiusEnd=4, color="#0068C9")
                .encode(
                    x=alt.X("MAE:Q", title="MAE (Miles USD)"),
                    y=alt.Y(
                        "Modelo:N",
                        sort=orden_modelos,
                        title=None,
                        axis=alt.Axis(labelLimit=260),
                    ),
                    tooltip=[
                        alt.Tooltip("Modelo:N", title="Modelo"),
                        alt.Tooltip("MAE:Q", title="MAE (Miles USD)", format=",.2f"),
                    ],
                )
                .properties(height=180)
            )
            st.altair_chart(grafico_mae, use_container_width=True)
        else:
            st.info("No se encontró una columna de MAE en metricas_comparacion.csv.")
    # --- FIN BLOQUE OPCIONAL ---

    st.markdown("### Interpretación de resultados")
    st.markdown(
        """
        * **Menor error que las referencias simples:** Usar solo la media histórica o únicamente el volumen físico genera errores altos porque cada mineral tiene un valor unitario distinto (como se mostró en Power BI). El **Random Forest** captura la interacción entre volumen, familia de producto, destino y contexto macroeconómico, logrando el menor MAE y el mayor $R^2$.
        * **Sobre el MAPE:** El error porcentual medio resulta elevado por la presencia de **microexportaciones** con Valor FOB muy cercano a cero. Por eso **MAE, RMSE y $R^2$** reflejan mejor el rendimiento real del modelo.
        """
    )

# ------------------------------------------------------------------------------
# PESTAÑA 2: DEMOSTRACIÓN DE PREDICCIÓN EN VIVO
# ------------------------------------------------------------------------------
with tab_prediccion:
    st.subheader("Simulador de Predicción del Valor FOB")
    st.write(
        "Modifica las características del envío y las variables macroeconómicas para calcular "
        "en vivo el **Valor FOB estimado (en miles de USD)**."
    )

    familias = obtener_lista(
        metadatos,
        ["familias_producto", "familias", "Familia_Producto", "familia_producto"],
        FAMILIAS_DEFAULT,
    )
    regiones = obtener_lista(
        metadatos,
        ["regiones_destino", "regiones", "Region_Destino", "region_destino"],
        REGIONES_DEFAULT,
    )

    # Rangos históricos de entrenamiento (2005–2019) para alertar sin bloquear
    rango_vol = obtener_rango(metadatos, "Volumen_Fisico_Ton", 0.0, 6635053.874)
    rango_pib = obtener_rango(
        metadatos, "PIB_Pais_Destino", 391455555.555556, 21539982000000.0
    )
    rango_crec = obtener_rango(
        metadatos, "Crecimiento_PIB_Destino_%", -27.6190476190476, 14.5197497108994
    )
    rango_inf = obtener_rango(
        metadatos, "Inflacion_Destino_%", -4.44754686876746, 254.948534781816
    )
    rango_tc = obtener_rango(
        metadatos,
        "Tipo_Cambio_Promedio_USD_CLP",
        479.5408106034327,
        703.2037229097806,
    )

    with st.form("form_prediccion"):
        col_izq, col_der = st.columns(2)

        with col_izq:
            st.markdown("**Características de la exportación**")
            familia = st.selectbox("Familia de Producto", options=familias)
            region = st.selectbox("Región de Destino", options=regiones)
            volumen = st.number_input(
                "Volumen Físico (Toneladas)",
                min_value=0.01,
                value=obtener_valor_base(metadatos, "Volumen_Fisico_Ton", 150.55),
                step=100.0,
                format="%.2f",
                help=f"Rango histórico 2005–2019: {rango_vol[0]:,.2f} a {rango_vol[1]:,.2f} ton",
            )

        with col_der:
            st.markdown("**Contexto macroeconómico del destino y Chile**")
            pib = st.number_input(
                "PIB País de Destino (USD)",
                min_value=0.0,
                value=obtener_valor_base(
                    metadatos, "PIB_Pais_Destino", 334966134804.89
                ),
                step=1000000000.0,
                format="%.2f",
                help=f"Rango histórico 2005–2019: {rango_pib[0]:,.2f} a {rango_pib[1]:,.2f}",
            )
            crecimiento_pib = st.number_input(
                "Crecimiento PIB Destino (%)",
                value=obtener_valor_base(
                    metadatos, "Crecimiento_PIB_Destino_%", 3.25
                ),
                step=0.1,
                format="%.2f",
                help=f"Rango histórico 2005–2019: {rango_crec[0]:,.2f}% a {rango_crec[1]:,.2f}%",
            )
            inflacion = st.number_input(
                "Inflación Destino (%)",
                value=obtener_valor_base(metadatos, "Inflacion_Destino_%", 3.40),
                step=0.1,
                format="%.2f",
                help=f"Rango histórico 2005–2019: {rango_inf[0]:,.2f}% a {rango_inf[1]:,.2f}%",
            )
            tipo_cambio = st.number_input(
                "Tipo de Cambio Promedio (USD/CLP)",
                min_value=100.0,
                value=obtener_valor_base(
                    metadatos, "Tipo_Cambio_Promedio_USD_CLP", 548.95
                ),
                step=10.0,
                format="%.2f",
                help=f"Rango histórico 2005–2019: {rango_tc[0]:,.2f} a {rango_tc[1]:,.2f} USD/CLP",
            )

        ejecutar = st.form_submit_button(
            "Calcular Valor FOB Estimado",
            type="primary",
            use_container_width=True,
        )

    if ejecutar:
        entrada = pd.DataFrame(
            [
                {
                    "Familia_Producto": familia,
                    "Region_Destino": region,
                    "Volumen_Fisico_Ton": volumen,
                    "PIB_Pais_Destino": pib,
                    "Crecimiento_PIB_Destino_%": crecimiento_pib,
                    "Inflacion_Destino_%": inflacion,
                    "Tipo_Cambio_Promedio_USD_CLP": tipo_cambio,
                }
            ]
        )

        # Ajustar el orden de columnas exactamente al que espera el modelo entrenado
        if hasattr(modelo, "feature_names_in_"):
            cols_esperadas = list(modelo.feature_names_in_)
            faltantes = [c for c in cols_esperadas if c not in entrada.columns]
            if faltantes:
                st.error(
                    f"El modelo espera columnas que no están en el formulario: {faltantes}"
                )
                st.stop()
            entrada = entrada[cols_esperadas]

        # Verificar si algún valor ingresado supera el dominio de entrenamiento (2005–2019)
        validaciones = [
            ("Volumen Físico (Ton)", volumen, rango_vol),
            ("PIB País de Destino (USD)", pib, rango_pib),
            ("Crecimiento PIB Destino (%)", crecimiento_pib, rango_crec),
            ("Inflación Destino (%)", inflacion, rango_inf),
            ("Tipo de Cambio Promedio (USD/CLP)", tipo_cambio, rango_tc),
        ]
        fuera_de_rango = [
            f"- **{nombre}:** ingresado `{val:,.2f}` (rango de entrenamiento: `{r_min:,.2f}` a `{r_max:,.2f}`)"
            for nombre, val, (r_min, r_max) in validaciones
            if val < r_min or val > r_max
        ]

        pred_miles_usd = float(modelo.predict(entrada)[0])
        pred_millones_usd = pred_miles_usd / 1000.0

        st.success("Predicción ejecutada en vivo")

        if fuera_de_rango:
            st.warning(
                "**Advertencia de extrapolación (valores fuera del rango 2005–2019):** "
                "El cálculo se ejecutó igual, pero los siguientes valores superan el dominio con el que fue "
                "entrenado el modelo. Dado que `RandomForestRegressor` no extrapola más allá de los datos vistos, "
                "la estimación puede perder precisión:\n\n" + "\n".join(fuera_de_rango)
            )

        r1, r2 = st.columns(2)
        r1.metric("Valor FOB Estimado", f"{pred_miles_usd:,.2f} Miles USD")
        r2.metric("Equivalente en Millones", f"USD {pred_millones_usd:,.2f} Millones")

        st.info(
            f"**Interpretación en contexto:** Para un envío de **{volumen:,.2f} toneladas** de "
            f"**{familia}** con destino a **{region}** bajo las condiciones ingresadas, "
            f"el modelo estima un Valor FOB cercano a **{pred_miles_usd:,.2f} miles de USD** "
            f"(aprox. **USD {pred_millones_usd:,.2f} millones**)."
        )

    st.warning(
        "**Limitación de uso relevante:** Este modelo fue entrenado exclusivamente con el régimen "
        "estable **2005–2019**. Sirve como referencia comercial bajo condiciones normales de mercado, "
        "pero **no captura shocks abruptos de precios internacionales** como el superciclo de 2020–2024."
    )