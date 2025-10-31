import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

# ==============================
# 1. Cargar datos desde SQLite
# ==============================
@st.cache_data
def load_data_from_db():
    conn = sqlite3.connect("epilog.db")
    df = pd.read_sql_query("SELECT * FROM asistencia", conn)
    conn.close()

    dias = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado', 'domingo']
    for d in dias:
        df[d] = df[d].astype(str).str.strip().replace({'nan': 'N/A', '': 'N/A', 'None': 'N/A'})

    df_long = df.melt(
        id_vars=['id_registro', 'nombre_completo', 'periodo', 'ruta'],
        value_vars=dias,
        var_name='dia_semana',
        value_name='asistencia'
    )
    return df, df_long

df_original, df_long = load_data_from_db()

# ==============================
# 2. Calcular KPI (solo con días laborables: A, F, R)
# ==============================
def calcular_kpi(df):
    df = df[df['asistencia'].isin(['A', 'F', 'R'])].copy()
    df['presente'] = (df['asistencia'] == 'A').astype(int)
    kpi = df.groupby('nombre_completo').agg(
        total_dias=('asistencia', 'count'),
        dias_asistidos=('presente', 'sum')
    ).reset_index()
    kpi['pct_asistencia'] = (kpi['dias_asistidos'] / kpi['total_dias'].replace(0, 1)) * 100
    kpi['pct_asistencia'] = kpi['pct_asistencia'].round(1)
    return kpi

# ==============================
# 3. Interfaz del dashboard
# ==============================
st.set_page_config(page_title="Dashboard de Asistencia - Femsa", layout="wide")
st.title("📊 Dashboard de Asistencia de Operadores – Femsa")

# Filtros
st.sidebar.header("🔍 Filtros")

# Periodo
periodos = sorted(df_long['periodo'].unique())
periodo_sel = st.sidebar.multiselect("Periodo", periodos, default=periodos)

# Ruta
rutas = sorted(df_long['ruta'].unique())
ruta_sel = st.sidebar.multiselect("Ruta", rutas, default=rutas)

# Tipo de asistencia
tipos = ["A", "F", "R", "DESC", "PCGS", "N/A"]
asistencia_sel = st.sidebar.multiselect("Tipo de Asistencia", tipos, default=tipos)

# Días
dias = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado', 'domingo']
dias_sel = st.sidebar.multiselect("Días", dias, default=dias)

# Aplicar todos los filtros
df_filtrado = df_long[
    (df_long['periodo'].isin(periodo_sel)) &
    (df_long['ruta'].isin(ruta_sel)) &
    (df_long['asistencia'].isin(asistencia_sel)) &
    (df_long['dia_semana'].isin(dias_sel))
]

if df_filtrado.empty:
    st.warning("No hay datos con los filtros seleccionados.")
else:
    # Calcular KPI con los mismos filtros, pero solo en días laborables (A/F/R)
    nombres_filtrados = df_filtrado['nombre_completo'].unique()
    kpi_df = calcular_kpi(df_long[df_long['nombre_completo'].isin(nombres_filtrados)])

    # ==============================
    # 4. KPI Cards
    # ==============================
    col1, col2, col3 = st.columns(3)
    total_registros = len(df_filtrado)
    total_asistencias = (df_filtrado['asistencia'] == 'A').sum()
    pct_general = (total_asistencias / total_registros * 100) if total_registros > 0 else 0

    col1.metric("Total Registros", f"{total_registros:,}")
    col2.metric("Asistencias (A)", f"{total_asistencias:,}")
    col3.metric("Tasa de Asistencia*", f"{pct_general:.1f}%")
    st.caption("*La tasa general se calcula sobre todos los registros filtrados. El % por operador solo considera días laborables (A, F, R).")

    # Top 5 operadores (solo si hay datos laborables)
    if not kpi_df.empty:
        st.subheader("🏆 Top 5 Operadores con Mayor % de Asistencia (días laborables)")
        top5 = kpi_df.nlargest(5, 'pct_asistencia')[['nombre_completo', 'pct_asistencia']]
        st.dataframe(
            top5.rename(columns={'nombre_completo': 'Operador', 'pct_asistencia': '% Asistencia'}),
            use_container_width=True
        )

    # ==============================
    # 5. Gráficos
    # ==============================
    order_asistencia = ["A", "F", "R", "DESC", "PCGS", "N/A"]
    orden_dias = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
    color_map = {
        "A": "#2E8B57", "F": "#DC143C", "R": "#FFD700",
        "DESC": "#4682B4", "PCGS": "#9370DB", "N/A": "#808080"
    }

    df_filtrado['asistencia'] = pd.Categorical(df_filtrado['asistencia'], categories=order_asistencia, ordered=True)
    df_filtrado['dia_semana'] = pd.Categorical(df_filtrado['dia_semana'], categories=orden_dias, ordered=True)

    st.subheader("Distribución de Tipos de Asistencia")
    fig1 = px.histogram(df_filtrado, x='asistencia', color='asistencia', color_discrete_map=color_map)
    st.plotly_chart(fig1, use_container_width=True)

    st.subheader("Asistencia por Día de la Semana")
    fig2 = px.histogram(df_filtrado, x='dia_semana', color='asistencia', barmode='stack', color_discrete_map=color_map)
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Desglose por Operador")
    asistencia_op = df_filtrado.groupby(['nombre_completo', 'asistencia']).size().reset_index(name='conteo')
    fig3 = px.bar(asistencia_op, x='nombre_completo', y='conteo', color='asistencia',
                  barmode='stack', color_discrete_map=color_map)
    fig3.update_layout(xaxis={'categoryorder': 'total descending'})
    st.plotly_chart(fig3, use_container_width=True)

# ==============================
# 6. Datos crudos
# ==============================
with st.expander("📋 Ver datos originales"):
    st.dataframe(df_original)