import streamlit as st
import pandas as pd
import plotly.express as px
import time
from streamlit_option_menu import option_menu
from streamlit_extras.metric_cards import style_metric_cards

# etCONFIGURACIÓN DE LA PÁGINA
st.set_page_config(page_title="Dashboard Moodle", layout="wide")

orden_meses = ["Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]

# FUNCIONES

@st.cache_data
def load_data():
    df = pd.read_csv("loggedin_2024_2_docentes.csv")
    df["fecha"] = pd.to_datetime(df["timecreated"], errors="coerce", unit="s")
    
    meses_validos = {7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"}
    df["mes"] = df["fecha"].dt.month.map(meses_validos)
    
    df["department"] = df["department"].astype("category")
    df["mes"] = pd.Categorical(df["mes"], categories=orden_meses, ordered=True)
    
    df["dia_de_mes"] = df["fecha"].dt.day.astype("Int8")
    df["hora"] = df["fecha"].dt.hour.astype("Int8")
    
    return df

def animated_metric(label, value):
    """Métrica numérica instantánea."""
    st.metric(label, f"{int(value):,}")

def display_chart_or_table(title, df_data, chart_label="Gráfico", table_label="Tabla", key_suffix="", fig=None, **kwargs):
    st.subheader(title)
    col_title, col_view_select = st.columns([0.7, 0.3])
    
    with col_view_select:
        view_mode = st.selectbox(
            "Modo de Visualización:",
            (chart_label, table_label),
            key=f"view_mode_{key_suffix}"
        )
    
    if view_mode == chart_label and fig is not None:
        st.plotly_chart(fig, use_container_width=True, **kwargs)
    elif view_mode == table_label:
        st.dataframe(df_data, use_container_width=True, hide_index=True, **kwargs)
        
    return st.markdown("---")


# CARGA DE DATOS
try:
    df = load_data()
except FileNotFoundError:
    st.error("Error: Archivo 'loggedin_2024_2_docentes.csv' no encontrado.")
    st.stop()


# MENÚ DE NAVEGACIÓN
selected_tab = option_menu(
    menu_title=None,
    options=["Datos generales", "Programa general", "Programa seleccionado"],
    icons=["activity", "bar-chart", "layers"],
    menu_icon="cast",
    default_index=0,
    orientation="horizontal",
)

# DATOS GENERALES
if selected_tab == "Datos generales":
    st.header("📊 Datos Generales")

    col1, col2, col3 = st.columns(3)
    with col1:
        animated_metric("Eventos Totales", len(df))
    with col2:
        animated_metric("Programas Activos", df["department"].nunique())
    with col3:
        animated_metric("Profesores", df["userid"].nunique())

    style_metric_cards(
        background_color="#F8F9FA",
        border_color="#DEE2E6",
        border_left_color="#4A90E2",
    )

    df_programas = (
        df.groupby("department")["userid"]
        .count()
        .reset_index()
        .rename(columns={"userid": "Total Ingresos"})
        .sort_values(by="Total Ingresos", ascending=False)
    )

    # INGRESOS POR PROGRAMA
    fig_programas = px.bar(df_programas, x="department", y="Total Ingresos", title="Total de Ingresos por Programa", text_auto=True, color="department", color_discrete_sequence=px.colors.sequential.Viridis,)
    fig_programas.update_layout(xaxis_title="Programa", yaxis_title="Ingresos", showlegend=False, title_x=0.3)
    
    display_chart_or_table(
        title="🎓 Ingresos por Programa", 
        df_data=df_programas, 
        chart_label="Gráfico de Barras", 
        table_label="Tabla", 
        key_suffix="programas_dg", 
        fig=fig_programas
    )


    # DISTRIBUCIÓN PORCENTUAL
    fig_pie = px.pie(df_programas, names="department", values="Total Ingresos", color_discrete_sequence=px.colors.sequential.Viridis, hole=0.4,)
    fig_pie.update_traces(textinfo="percent+label", pull=[0.05]*len(df_programas))
    
    df_porcentajes = df_programas.copy()
    total_ingresos = df_porcentajes["Total Ingresos"].sum()
    df_porcentajes["Porcentaje"] = (df_porcentajes["Total Ingresos"] / total_ingresos)
    
    display_chart_or_table(
        title="📈 Distribución porcentual por Programa", 
        df_data=df_porcentajes, 
        chart_label="Gráfico Circular", 
        table_label="Tabla", 
        key_suffix="distribucion_dg", 
        fig=fig_pie
    )

    # INGRESOS POR MES
    df_ingresos_mes = df.dropna(subset=['mes']).groupby("mes")["userid"].count().reset_index().rename(columns={"userid": "Total Ingresos"})
    df_ingresos_mes = df_ingresos_mes.sort_values("mes")

    fig_mes = px.line(df_ingresos_mes, x="mes", y="Total Ingresos", markers=True, text="Total Ingresos", title="Evolución de Ingresos por Mes (Julio a Diciembre)", line_shape="spline",)
    fig_mes.update_traces(textposition="top center", line_color="#4A90E2", marker_size=10)
    fig_mes.update_layout(xaxis_title="Mes", yaxis_title="Total de Ingresos", title_x=0.25, plot_bgcolor="rgba(0,0,0,0)")

    display_chart_or_table(
        title="📅 Ingresos por Mes (Jul–Dic)", 
        df_data=df_ingresos_mes, 
        chart_label="Gráfico de Línea", 
        table_label="Tabla", 
        key_suffix="ingresos_mes_dg", 
        fig=fig_mes
    )


# PROGRAMA GENERAL
elif selected_tab == "Programa general":
    st.header("📈 Análisis General Detallado")
    
    st.sidebar.header("⚙️ Configuración de Análisis")
    
    total_ingresos_general = len(df)
    
    meses_a_filtrar = [m for m in orden_meses if m in df['mes'].cat.categories]
    
    selected_month_gen = st.sidebar.selectbox(
        "Seleccionar Mes para Análisis Temporal:",
        options=["Total Semestre"] + meses_a_filtrar,
        index=0,
        key="select_month_gen"
    )

    if selected_month_gen == "Total Semestre":
        df_filtered_gen = df
        titulo_analisis_gen = "Total Semestre"
    else:
        df_filtered_gen = df[df["mes"] == selected_month_gen]
        titulo_analisis_gen = selected_month_gen

    st.subheader(f"Total de Ingresos: {total_ingresos_general:,} (Total Semestre)")
    
    st.markdown("### Totales por Programa (Ranking)")
    
    df_prog_general = (
        df_filtered_gen.groupby("department")["userid"]
        .count()
        .reset_index()
        .rename(columns={"userid": "Total Ingresos"})
        .sort_values(by="Total Ingresos", ascending=False)
    )


    fig_prog_general = px.bar(df_prog_general, x="department", y="Total Ingresos", title=f"Ingresos por Programa - {titulo_analisis_gen}", text_auto=True, color="department", color_discrete_sequence=px.colors.sequential.Agsunset,)
    fig_prog_general.update_layout(xaxis_title="Programa", yaxis_title="Ingresos", showlegend=False)
    
    display_chart_or_table(
        title=f"Ingresos por Programa en {titulo_analisis_gen}", 
        df_data=df_prog_general, 
        chart_label="Gráfico de Programas", 
        table_label="Tabla de Programas", 
        key_suffix="prog_general", 
        fig=fig_prog_general
    )

    st.subheader(f"Análisis Temporal Detallado ({selected_month_gen})")
    
    col_day, col_hour = st.columns(2)

    with col_day:
        st.markdown("#### Ingresos por Día del Mes")
        if not df_filtered_gen.empty:
            df_ingresos_dia = (df_filtered_gen.groupby("dia_de_mes")["userid"].count().reset_index().rename(columns={"userid": "Total Ingresos"}))
            fig_dia = px.line(df_ingresos_dia, x="dia_de_mes", y="Total Ingresos", markers=True, title=f"Ingresos por Día en {titulo_analisis_gen}")
            fig_dia.update_layout(xaxis_title="Día del Mes", yaxis_title="Ingresos")
            st.plotly_chart(fig_dia, use_container_width=True)
        else: st.info("No hay datos para este mes.")

    with col_hour:
        st.markdown("#### Ingresos por Hora del Día")
        if not df_filtered_gen.empty:
            df_ingresos_hora = (df_filtered_gen.groupby("hora")["userid"].count().reset_index().rename(columns={"userid": "Total Ingresos"}))
            fig_hora = px.bar(df_ingresos_hora, x="hora", y="Total Ingresos", title=f"Distribución de Ingresos por Hora en {titulo_analisis_gen}", text_auto=True)
            fig_hora.update_layout(xaxis_title="Hora del Día (0-23)", yaxis_title="Ingresos")
            st.plotly_chart(fig_hora, use_container_width=True)
        else: st.info("No hay datos para este mes.")
    
    st.markdown("---")

    st.subheader("Ranking de Profesores")

    if not df_filtered_gen.empty:
        df_profesores_ranking = (df_filtered_gen.groupby("userid")["timecreated"].count().reset_index().rename(columns={"timecreated": "Ingresos Totales"}).sort_values(by="Ingresos Totales", ascending=False))

        st.markdown("#### Top 100 Profesores con Más Ingresos")
        top_100_profesores = df_profesores_ranking.head(100).reset_index(drop=True)
        top_100_profesores.index = top_100_profesores.index + 1
        st.dataframe(top_100_profesores, use_container_width=True, column_config={"userid": "ID Profesor"})

        st.markdown(f"#### Top 10 Profesores en {titulo_analisis_gen}")
        top_10_profesores = df_profesores_ranking.head(10).reset_index(drop=True)
        top_10_profesores.index = top_10_profesores.index + 1
        st.table(top_10_profesores.head(10))
    else: st.info(f"No hay datos para calcular el ranking en {selected_month_gen}.")


# PROGRAMA SELECCIONADO
elif selected_tab == "Programa seleccionado":
    st.header("🎓 Análisis Detallado por Programa")
    
    st.sidebar.header("⚙️ Configuración de Programa")
    
    # FILTRO PRINCIPAL (PROGRAMA)
    programas_unicos = df["department"].dropna().unique()
    selected_program = st.sidebar.selectbox(
        "Seleccionar Programa:",
        options=sorted(programas_unicos),
        key="select_program_spec"
    )

    df_program_filtered = df[df["department"] == selected_program]

    total_registros = len(df_program_filtered)
    st.subheader(f"Programa: **{selected_program}**")
    animated_metric("Total de Registros (Eventos) en el Programa", total_registros)
    
    st.markdown("---")

    # FILTRO SECUNDARIO (MES)
    meses_a_filtrar = [m for m in orden_meses if m in df_program_filtered['mes'].cat.categories]
    selected_month_spec = st.sidebar.selectbox(
        "Seleccionar Mes para Análisis Temporal:",
        options=["Total Semestre"] + meses_a_filtrar,
        index=0,
        key="select_month_spec"
    )

    if selected_month_spec == "Total Semestre":
        df_filtered_spec = df_program_filtered
        titulo_analisis_spec = "Total Semestre"
    else:
        df_filtered_spec = df_program_filtered[df_program_filtered["mes"] == selected_month_spec]
        titulo_analisis_spec = selected_month_spec

    # Cantidad de ingresos por profesor ordenado
    st.subheader("Ranking de Profesores")
    
    if not df_filtered_spec.empty:
        df_profesores_ranking_spec = (
            df_filtered_spec.groupby("userid")["timecreated"]
            .count()
            .reset_index()
            .rename(columns={"timecreated": "Ingresos Totales"})
            .sort_values(by="Ingresos Totales", ascending=False)
        )
        st.markdown(f"#### Cantidad de Ingresos por Profesor ({titulo_analisis_spec})")
        st.dataframe(
            df_profesores_ranking_spec,
            use_container_width=True,
            hide_index=True,
            column_config={"userid": "ID Profesor", "Ingresos Totales": st.column_config.NumberColumn("Ingresos Totales", format="%d")}
        )
    else:
        st.info(f"No hay datos de ingresos para el programa **{selected_program}** en **{titulo_analisis_spec}**.")
    
    st.markdown("---")

    # Análisis Temporal
    st.subheader(f"Análisis Temporal Detallado ({titulo_analisis_spec})")
    
    if not df_filtered_spec.empty:
        col_month, col_day, col_hour = st.columns(3)

        # Ingresos por profesor y mes
        with col_month:
            st.markdown("#### Ingresos Agrupados por Mes")
            if selected_month_spec == "Total Semestre":
                df_prof_mes = (
                    df_filtered_spec.groupby(["mes", "userid"])["timecreated"]
                    .count()
                    .reset_index()
                    .rename(columns={"timecreated": "Total Ingresos"})
                )
                fig_prof_mes = px.bar(
                    df_prof_mes.head(50), 
                    x="mes",
                    y="Total Ingresos",
                    color="userid",
                    title="Ingresos Prof. vs. Mes (Top 50 Ingresos)"
                )
                fig_prof_mes.update_layout(xaxis_title="Mes", yaxis_title="Ingresos", showlegend=False)
                st.plotly_chart(fig_prof_mes, use_container_width=True)
            else:
                st.info("Este gráfico solo es relevante si se selecciona 'Total Semestre'.")


        with col_day:
            st.markdown("#### Ingresos por Día del Mes")
            df_ingresos_dia = (df_filtered_spec.groupby("dia_de_mes")["userid"].count().reset_index().rename(columns={"userid": "Total Ingresos"}))
            fig_dia = px.line(df_ingresos_dia, x="dia_de_mes", y="Total Ingresos", markers=True, title="Evolución Diaria")
            fig_dia.update_layout(xaxis_title="Día del Mes", yaxis_title="Ingresos")
            st.plotly_chart(fig_dia, use_container_width=True)


        with col_hour:
            st.markdown("#### Ingresos por Hora del Día")
            df_ingresos_hora = (df_filtered_spec.groupby("hora")["userid"].count().reset_index().rename(columns={"userid": "Total Ingresos"}))
            fig_hora = px.bar(df_ingresos_hora, x="hora", y="Total Ingresos", title="Distribución por Hora", text_auto=True)
            fig_hora.update_layout(xaxis_title="Hora del Día (0-23)", yaxis_title="Ingresos")
            st.plotly_chart(fig_hora, use_container_width=True)
    else:
        st.info(f"No hay suficientes datos para el análisis temporal del programa **{selected_program}** en **{titulo_analisis_spec}**.")

    st.markdown("---")
    

    st.subheader("Análisis de Dispersión (Boxplot)")

    if total_registros > 0:
        df_boxplot_data = (
            df_program_filtered.groupby("userid")["timecreated"]
            .count()
            .reset_index()
            .rename(columns={"timecreated": "Ingresos por Profesor"})
        )

        st.markdown("#### Distribución de Ingresos por Profesor")
        st.caption("El boxplot muestra la mediana (línea central), los cuartiles y los valores atípicos (puntos).")
        
        fig_boxplot = px.box(
            df_boxplot_data,
            y="Ingresos por Profesor",
            title=f"Dispersión de Ingresos por Profesor en {selected_program}"
        )
        fig_boxplot.update_layout(yaxis_title="Cantidad de Ingresos")
        st.plotly_chart(fig_boxplot, use_container_width=True)

    else:
        st.warning("No hay datos suficientes en este programa para generar el Boxplot.")