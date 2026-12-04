"""Página unificada del dashboard de Postulantes (23 visualizaciones, filtros por pestaña y Ficha Individual)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

from src.postulantes.cargar_datos import actualizar_cache_postulantes, cargar_postulantes
from src.postulantes.graficos import (
    grafico_actividad_individual,
    grafico_barras_horizontales,
    grafico_barras_verticales,
    grafico_dona,
    grafico_embudo_conversion,
    grafico_evolucion_area,
    grafico_radar_individual,
)
from src.postulantes.metricas import (
    agrupar_columna_categorica,
    agrupar_registros_por_mes,
    calcular_embudo_conversion,
    calcular_kpis_postulantes,
    resumen_uso_herramientas,
    volumen_interacciones_totales,
)
from src.postulantes.transformaciones import extraer_top_coleccion_filtrada, preparar_postulantes
from ui_helpers import render_sidebar_cache_memoria

# Estilos visuales de alto contraste para tarjetas, encabezados y separadores dorados
st.markdown(
    """
    <style>
    .seccion-banner {
        background: linear-gradient(90deg, #0F4C81 0%, #1B6CA8 100%);
        color: white;
        padding: 10px 16px;
        border-radius: 8px;
        font-weight: 600;
        font-size: 15px;
        margin: 14px 0 10px 0;
        letter-spacing: 0.2px;
    }
    .linea-dorada {
        border: 0;
        height: 2px;
        background: linear-gradient(90deg, #F4B400 0%, rgba(244,180,0,0.15) 100%);
        margin: 4px 0 14px 0;
    }
    .tarjeta-kpi-ind {
        background-color: #EBF3F7;
        border-left: 4px solid #0F4C81;
        padding: 14px 16px;
        border-radius: 8px;
    }
    .tarjeta-kpi-ind .titulo { font-size: 12px; color: #486581; margin-bottom: 4px; }
    .tarjeta-kpi-ind .valor { font-size: 24px; font-weight: 700; color: #102A43; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Dashboard Unificado de Postulantes")
st.caption("Consolidado ejecutivo integral: Población General, Métricas de Conversión, Perfil Talent y Ficha Individual")

render_sidebar_cache_memoria(
    nombre_modulo="Postulantes",
    actualizar_fn=actualizar_cache_postulantes,
    key_prefix="postulantes",
)

datos_crudos = cargar_postulantes()
if not datos_crudos or datos_crudos.get("usuarios_base") is None or datos_crudos["usuarios_base"].empty:
    st.warning("No se encontraron datos de postulantes en MongoDB.")
    st.stop()

df_postulantes = preparar_postulantes(datos_crudos)

# ==============================================================================
# FILTROS GLOBALES EN BARRA LATERAL
# ==============================================================================
st.sidebar.header("Filtros Globales")

if st.sidebar.button("Limpiar todos los filtros", width="stretch"):
    for clave in list(st.session_state.keys()):
        if clave.startswith("flt_"):
            del st.session_state[clave]
    st.rerun()

anios_disponibles = sorted(
    [a for a in df_postulantes["anio_registro"].unique().tolist() if a != "Sin fecha"],
    reverse=True,
)
opciones_periodo = ["Últimos 6 meses", "Histórico completo"] + [f"Año {a}" for a in anios_disponibles]
periodo_sel = st.sidebar.selectbox("Periodo de registro", opciones_periodo, key="flt_periodo")

solo_activos = st.sidebar.checkbox("Solo cuentas activas", value=False, key="flt_activos")
solo_con_cv = st.sidebar.checkbox("Solo postulantes con CV", value=False, key="flt_cv")

df_global = df_postulantes.copy()
if periodo_sel == "Últimos 6 meses" and "createdAt" in df_global.columns:
    limite_6m = datetime.now(timezone.utc) - timedelta(days=180)
    df_global = df_global[df_global["createdAt"] >= limite_6m]
elif periodo_sel.startswith("Año "):
    anio_obj = periodo_sel.replace("Año ", "").strip()
    df_global = df_global[df_global["anio_registro"] == anio_obj]

if solo_activos:
    df_global = df_global[df_global["cuenta_activa"]]
if solo_con_cv:
    df_global = df_global[df_global["tiene_cv"]]

# ==============================================================================
# NAVEGACIÓN POR PESTAÑAS CON FILTROS PERSONALIZADOS
# ==============================================================================
tab_resumen, tab_perfil, tab_actividad, tab_individual = st.tabs(
    [
        "1. Resumen y Conversión (6 gráficos)",
        "2. Perfil Profesional y Talent (10 gráficos)",
        "3. Uso de Plataforma y Formación (5 gráficos)",
        "4. Ficha Individual y Registros (2 gráficos + Ficha)",
    ]
)

# ------------------------------------------------------------------------------
# PESTAÑA 1: RESUMEN, CRECIMIENTO Y CONVERSIÓN
# ------------------------------------------------------------------------------
with tab_resumen:
    with st.container(border=True):
        f1_c1, f1_c2, f1_c3 = st.columns([2, 2, 1])
        tipos_disp_t1 = ["Todos"] + sorted(df_global["tipo_postulante"].dropna().unique().tolist())
        tipo_t1 = f1_c1.selectbox("Origen (Código de invitación)", tipos_disp_t1, key="flt_t1_tipo")
        estado_cv_t1 = f1_c2.selectbox("Estado de CV", ["Todos", "Con CV", "Sin CV"], key="flt_t1_cv")
        solo_pagadores_t1 = f1_c3.checkbox("Solo pagadores", value=False, key="flt_t1_pag")

    df_t1 = df_global.copy()
    if tipo_t1 != "Todos":
        df_t1 = df_t1[df_t1["tipo_postulante"] == tipo_t1]
    if estado_cv_t1 == "Con CV":
        df_t1 = df_t1[df_t1["tiene_cv"]]
    elif estado_cv_t1 == "Sin CV":
        df_t1 = df_t1[~df_t1["tiene_cv"]]
    if solo_pagadores_t1:
        df_t1 = df_t1[df_t1["es_pagador"]]

    kpis_hist = calcular_kpis_postulantes(df_postulantes)
    kpis = calcular_kpis_postulantes(df_t1)

    etiqueta_periodo = "Últimos 6 meses" if periodo_sel == "Últimos 6 meses" else periodo_sel
    pct_hist_postulantes = (
        round((kpis["total_postulantes"] / kpis_hist["total_postulantes"]) * 100, 1)
        if kpis_hist["total_postulantes"] > 0
        else 0.0
    )

    st.markdown("##### Consolidado Histórico Total (Toda la data)")
    h1, h2, h3, h4, h5 = st.columns(5)
    with h1.container(border=True):
        st.metric("Total Postulantes (Histórico)", f"{kpis_hist['total_postulantes']:,}")
    with h2.container(border=True):
        st.metric("Cuentas Activas (Histórico)", f"{kpis_hist['usuarios_activos_cuenta']:,}")
    with h3.container(border=True):
        st.metric("Con CV Creado (Histórico)", f"{kpis_hist['postulantes_con_cv']:,}", f"{kpis_hist['pct_con_cv']}%")
    with h4.container(border=True):
        st.metric("Postulaciones (Histórico)", f"{kpis_hist['total_postulaciones']:,}")
    with h5.container(border=True):
        st.metric("Usuarios Pagadores (Histórico)", f"{kpis_hist['usuarios_pagadores']:,}")

    st.markdown(f"##### Métricas del Filtro Activo ({etiqueta_periodo})")
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1.container(border=True):
        st.metric(
            f"Total Postulantes ({etiqueta_periodo})",
            f"{kpis['total_postulantes']:,}",
            f"{pct_hist_postulantes}% del histórico",
        )
    with c2.container(border=True):
        st.metric("Cuentas Activas", f"{kpis['usuarios_activos_cuenta']:,}")
    with c3.container(border=True):
        st.metric("Con CV Creado", f"{kpis['postulantes_con_cv']:,}", f"{kpis['pct_con_cv']}%")
    with c4.container(border=True):
        st.metric("Activos (Últimos 7d)", f"{kpis['activos_7d']:,}")
    with c5.container(border=True):
        st.metric("Usuarios Pagadores", f"{kpis['usuarios_pagadores']:,}")

    c6, c7, c8, c9, c10 = st.columns(5)
    with c6.container(border=True):
        st.metric("Postulaciones Totales", f"{kpis['total_postulaciones']:,}")
    with c7.container(border=True):
        st.metric("Segmento Talent", f"{kpis['talent_invitados']:,}")
    with c8.container(border=True):
        st.metric("Eval. Empleabilidad", f"{kpis['total_analisis_empleabilidad']:,}")
    with c9.container(border=True):
        st.metric("Promedio Experiencias", kpis["promedio_experiencias"])
    with c10.container(border=True):
        st.metric("Promedio Skills", kpis["promedio_skills"])

    st.markdown('<div class="seccion-banner">Crecimiento Temporal y Conversión</div>', unsafe_allow_html=True)

    g1_1, g1_2 = st.columns(2)
    with g1_1.container(border=True):
        st.plotly_chart(grafico_evolucion_area(agrupar_registros_por_mes(df_t1)), width="stretch")
    with g1_2.container(border=True):
        st.plotly_chart(grafico_embudo_conversion(calcular_embudo_conversion(df_t1)), width="stretch")

    g1_3, g1_4 = st.columns(2)
    with g1_3.container(border=True):
        st.plotly_chart(
            grafico_barras_verticales(
                agrupar_columna_categorica(df_t1, "anio_registro", excluir_valores=("Sin fecha",)).sort_values("anio_registro"),
                "anio_registro",
                "Postulantes Registrados por Año",
                color_unico="#0F4C81",
            ),
            width="stretch",
        )
    with g1_4.container(border=True):
        st.plotly_chart(
            grafico_dona(
                agrupar_columna_categorica(df_t1, "tipo_postulante"),
                "tipo_postulante",
                "Distribución por Código de Invitación (Heroes / Core / Aliados)",
            ),
            width="stretch",
        )

    g1_5, g1_6 = st.columns(2)
    with g1_5.container(border=True):
        df_cv_estado = pd.DataFrame(
            {
                "estado": ["Con CV Creado", "Sin CV"],
                "cantidad": [int(df_t1["tiene_cv"].sum()), int((~df_t1["tiene_cv"]).sum())],
            }
        )
        st.plotly_chart(grafico_dona(df_cv_estado, "estado", "Proporción de Postulantes con CV"), width="stretch")
    with g1_6.container(border=True):
        df_act_estado = pd.DataFrame(
            {
                "estado": ["Activos (Últimos 7d)", "Sin actividad reciente"],
                "cantidad": [int(df_t1["activo_7d"].sum()), int((~df_t1["activo_7d"]).sum())],
            }
        )
        st.plotly_chart(grafico_dona(df_act_estado, "estado", "Retención Activa (7 días)"), width="stretch")

# ------------------------------------------------------------------------------
# PESTAÑA 2: PERFIL PROFESIONAL, EXPERIENCIA Y TALENT (10 GRÁFICOS)
# ------------------------------------------------------------------------------
with tab_perfil:
    with st.container(border=True):
        fp1, fp2, fp3, fp4 = st.columns(4)
        areas_disp = ["Todas"] + sorted(df_global["area_profesional"].dropna().unique().tolist())
        area_sel = fp1.selectbox("Área profesional", areas_disp, key="flt_t2_area")

        df_t2 = df_global if area_sel == "Todas" else df_global[df_global["area_profesional"] == area_sel]

        ubicaciones_disp = ["Todas"] + sorted(df_t2["ubicacion"].dropna().unique().tolist())
        ubicacion_sel = fp2.selectbox("Ubicación", ubicaciones_disp, key="flt_t2_ubi")
        if ubicacion_sel != "Todas":
            df_t2 = df_t2[df_t2["ubicacion"] == ubicacion_sel]

        disp_opciones = ["Todas"] + sorted(df_t2["disponibilidad"].dropna().unique().tolist())
        disp_sel = fp3.selectbox("Disponibilidad", disp_opciones, key="flt_t2_disp")
        if disp_sel != "Todas":
            df_t2 = df_t2[df_t2["disponibilidad"] == disp_sel]

        mod_opciones = ["Todas"] + sorted(df_t2["modalidad_trabajo"].dropna().unique().tolist())
        mod_sel = fp4.selectbox("Modalidad de trabajo", mod_opciones, key="flt_t2_mod")
        if mod_sel != "Todas":
            df_t2 = df_t2[df_t2["modalidad_trabajo"] == mod_sel]

    st.markdown('<div class="seccion-banner">Formación Académica, Carreras y Áreas</div>', unsafe_allow_html=True)

    g2_1, g2_2 = st.columns(2)
    with g2_1.container(border=True):
        st.plotly_chart(
            grafico_barras_horizontales(
                agrupar_columna_categorica(df_t2, "carrera", top_n=10, excluir_valores=("No especificada",)),
                "carrera",
                "cantidad",
                "Top 10 Carreras con Mayor Cantidad de Postulantes",
                escala_color="Blues",
            ),
            width="stretch",
        )
    with g2_2.container(border=True):
        st.plotly_chart(
            grafico_barras_horizontales(
                agrupar_columna_categorica(df_t2, "area_profesional", top_n=8),
                "area_profesional",
                "cantidad",
                "Top 8 Áreas Profesionales",
                escala_color="YlOrBr",
            ),
            width="stretch",
        )

    g2_3, g2_4 = st.columns(2)
    with g2_3.container(border=True):
        df_edu = agrupar_columna_categorica(df_t2, "nivel_educativo", top_n=8, excluir_valores=("Sin dato",))
        if df_edu.empty:
            st.markdown("**Nivel Educativo / Grado Académico**")
            st.info("Sin registros de nivel educativo para los filtros seleccionados.")
        else:
            st.plotly_chart(
                grafico_barras_horizontales(
                    df_edu,
                    "nivel_educativo",
                    "cantidad",
                    "Nivel Educativo / Grado Académico",
                    escala_color="Purples",
                ),
                width="stretch",
            )
    with g2_4.container(border=True):
        df_top_idiomas = extraer_top_coleccion_filtrada(
            datos_crudos, df_t2, "languages", "user", "user_id", ["name", "language"], top_n=8
        )
        if df_top_idiomas.empty:
            st.markdown("**Top Idiomas Registrados por Postulantes**")
            st.info("Sin registros de idiomas para los filtros seleccionados.")
        else:
            st.plotly_chart(
                grafico_barras_horizontales(
                    df_top_idiomas,
                    "etiqueta",
                    "cantidad",
                    "Top Idiomas Registrados por Postulantes",
                    escala_color="Teal",
                ),
                width="stretch",
            )

    st.markdown('<div class="seccion-banner">Experiencia Laboral, Prácticas y Habilidades</div>', unsafe_allow_html=True)

    g2_5, g2_6 = st.columns(2)
    with g2_5.container(border=True):
        st.plotly_chart(
            grafico_barras_verticales(
                agrupar_columna_categorica(df_t2, "rango_experiencia"),
                "rango_experiencia",
                "Distribución por Experiencia Laboral",
                color_unico="#00897B",
            ),
            width="stretch",
        )
    with g2_6.container(border=True):
        st.plotly_chart(
            grafico_barras_verticales(
                agrupar_columna_categorica(df_t2, "rango_practicas"),
                "rango_practicas",
                "Distribución por Experiencia en Prácticas",
                color_unico="#5E35B1",
            ),
            width="stretch",
        )

    g2_7, g2_8 = st.columns(2)
    with g2_7.container(border=True):
        df_top_skills = extraer_top_coleccion_filtrada(
            datos_crudos, df_t2, "skills", "cv", "cv_id", ["name", "skill", "title"], top_n=10
        )
        if df_top_skills.empty:
            st.markdown("**Top 10 Habilidades (Skills) Más Frecuentes**")
            st.info("Sin registros de habilidades para los filtros seleccionados.")
        else:
            st.plotly_chart(
                grafico_barras_horizontales(
                    df_top_skills,
                    "etiqueta",
                    "cantidad",
                    "Top 10 Habilidades (Skills) Más Frecuentes",
                    escala_color="GnBu",
                ),
                width="stretch",
            )
    with g2_8.container(border=True):
        st.plotly_chart(
            grafico_barras_horizontales(
                agrupar_columna_categorica(df_t2, "rubro_principal", top_n=8),
                "rubro_principal",
                "cantidad",
                "Top Rubros de Interés",
                escala_color="Oranges",
            ),
            width="stretch",
        )

    st.markdown('<div class="seccion-banner">Atributos de Empleabilidad (Segmento Talent)</div>', unsafe_allow_html=True)

    g2_9, g2_10 = st.columns(2)
    with g2_9.container(border=True):
        st.plotly_chart(
            grafico_barras_horizontales(
                agrupar_columna_categorica(df_t2, "disponibilidad", top_n=8),
                "disponibilidad",
                "cantidad",
                "Disponibilidad Laboral",
                escala_color="Teal",
            ),
            width="stretch",
        )
    with g2_10.container(border=True):
        g_ubi, g_mod = st.columns(2)
        with g_ubi:
            st.plotly_chart(
                grafico_barras_horizontales(
                    agrupar_columna_categorica(df_t2, "ubicacion", top_n=6),
                    "ubicacion",
                    "cantidad",
                    "Top Ubicaciones",
                    escala_color="Blues",
                ),
                width="stretch",
            )
        with g_mod:
            st.plotly_chart(
                grafico_dona(
                    agrupar_columna_categorica(df_t2, "modalidad_trabajo", top_n=5),
                    "modalidad_trabajo",
                    "Modalidad Preferida",
                ),
                width="stretch",
            )

# ------------------------------------------------------------------------------
# PESTAÑA 3: USO DE PLATAFORMA Y FORMACIÓN (5 GRÁFICOS)
# ------------------------------------------------------------------------------
with tab_actividad:
    with st.container(border=True):
        fa1, fa2 = st.columns(2)
        herramienta_filtro = fa1.selectbox(
            "Segmentar por herramienta utilizada",
            [
                "Todos los postulantes",
                "Usuarios con Cursos Inscritos",
                "Usuarios con Quizzes Completados",
                "Usuarios con Asistente IA (Chat)",
                "Usuarios con Eventos en Plataforma",
                "Usuarios con Análisis de Empleabilidad",
            ],
            key="flt_t3_herr",
        )
        nivel_completitud = fa2.selectbox(
            "Nivel de completitud de perfil",
            ["Todos", "Perfil completo (80% - 100%)", "Perfil intermedio (40% - 79%)", "Perfil inicial (< 40%)"],
            key="flt_t3_comp",
        )

    df_t3 = df_global.copy()
    if herramienta_filtro == "Usuarios con Cursos Inscritos":
        df_t3 = df_t3[df_t3["total_cursos"] > 0]
    elif herramienta_filtro == "Usuarios con Quizzes Completados":
        df_t3 = df_t3[df_t3["total_quizzes"] > 0]
    elif herramienta_filtro == "Usuarios con Asistente IA (Chat)":
        df_t3 = df_t3[df_t3["total_chats_ia"] > 0]
    elif herramienta_filtro == "Usuarios con Eventos en Plataforma":
        df_t3 = df_t3[df_t3["total_eventos_plataforma"] > 0]
    elif herramienta_filtro == "Usuarios con Análisis de Empleabilidad":
        df_t3 = df_t3[df_t3["total_analisis_empleabilidad"] > 0]

    if nivel_completitud == "Perfil completo (80% - 100%)":
        df_t3 = df_t3[df_t3["pct_perfil_completado"] >= 80]
    elif nivel_completitud == "Perfil intermedio (40% - 79%)":
        df_t3 = df_t3[(df_t3["pct_perfil_completado"] >= 40) & (df_t3["pct_perfil_completado"] < 80)]
    elif nivel_completitud == "Perfil inicial (< 40%)":
        df_t3 = df_t3[df_t3["pct_perfil_completado"] < 40]

    kpis_t3 = calcular_kpis_postulantes(df_t3)

    u1, u2, u3, u4 = st.columns(4)
    with u1.container(border=True):
        st.metric("Uso de Chatbot IA", f"{kpis_t3['usuarios_con_chat']:,}", f"{kpis_t3['total_chats_ia']:,} chats")
    with u2.container(border=True):
        st.metric("Participación Eventos", f"{kpis_t3['usuarios_con_eventos']:,}", f"{kpis_t3['total_eventos']:,} eventos")
    with u3.container(border=True):
        st.metric("Usuarios con Cursos", f"{kpis_t3['usuarios_con_cursos']:,}", f"{kpis_t3['total_cursos_inscritos']:,} inscripciones")
    with u4.container(border=True):
        st.metric("Usuarios con Quizzes", f"{kpis_t3['usuarios_con_quizzes']:,}", f"{kpis_t3['total_quizzes']:,} quizzes")

    st.markdown('<div class="seccion-banner">Adopción de Funcionalidades e Interacciones</div>', unsafe_allow_html=True)

    g3_1, g3_2 = st.columns(2)
    with g3_1.container(border=True):
        st.plotly_chart(
            grafico_barras_horizontales(
                resumen_uso_herramientas(df_t3),
                "herramienta",
                "usuarios_activos",
                "Usuarios Únicos por Herramienta de Plataforma",
                escala_color="Teal",
                etiqueta_x="Postulantes únicos",
            ),
            width="stretch",
        )
    with g3_2.container(border=True):
        st.plotly_chart(
            grafico_barras_horizontales(
                volumen_interacciones_totales(df_t3),
                "interaccion",
                "total",
                "Volumen Acumulado de Interacciones",
                escala_color="Blues",
                etiqueta_x="Total de interacciones",
            ),
            width="stretch",
        )

    g3_3, g3_4, g3_5 = st.columns(3)
    with g3_3.container(border=True):
        df_top_eventos = extraer_top_coleccion_filtrada(
            datos_crudos,
            df_t3,
            "user_events",
            "userId",
            "user_id",
            ["event", "eventName", "eventType", "type", "action", "name", "category", "page"],
            top_n=8,
        )
        if df_top_eventos.empty:
            st.markdown("**Tipos de Eventos Más Frecuentes**")
            st.info("Sin registros categorizados de eventos para el filtro actual.")
        else:
            st.plotly_chart(
                grafico_barras_horizontales(
                    df_top_eventos,
                    "etiqueta",
                    "cantidad",
                    "Tipos de Eventos Más Frecuentes",
                    escala_color="Purples",
                    etiqueta_x="Eventos",
                ),
                width="stretch",
            )
    with g3_4.container(border=True):
        st.plotly_chart(
            grafico_dona(
                agrupar_columna_categorica(df_t3, "estado_empleabilidad"),
                "estado_empleabilidad",
                "Evaluación de Empleabilidad",
            ),
            width="stretch",
        )
    with g3_5.container(border=True):
        df_t3_comp = df_t3.copy()
        df_t3_comp["tramo_perfil"] = pd.cut(
            df_t3_comp["pct_perfil_completado"],
            bins=[-1, 39, 79, 100],
            labels=["Inicial (< 40%)", "Intermedio (40-79%)", "Completo (80-100%)"],
        ).astype(str)
        st.plotly_chart(
            grafico_barras_verticales(
                agrupar_columna_categorica(df_t3_comp, "tramo_perfil"),
                "tramo_perfil",
                "Nivel de Completitud del Perfil",
                color_unico="#F4B400",
            ),
            width="stretch",
        )

# ------------------------------------------------------------------------------
# PESTAÑA 4: FICHA INDIVIDUAL Y TABLA DE REGISTROS (2 GRÁFICOS + FICHA EJECUTIVA)
# ------------------------------------------------------------------------------
with tab_individual:
    with st.container(border=True):
        fi1, fi2, fi3, fi4 = st.columns(4)
        busqueda = fi1.text_input("Buscar postulante (Nombre, correo o ID)", placeholder="Ej. Ana, gmail...", key="flt_t4_busq")
        tipo_t4 = fi2.selectbox(
            "Tipo de postulante",
            ["Todos"] + sorted(df_global["tipo_postulante"].dropna().unique().tolist()),
            key="flt_t4_tipo",
        )
        carrera_t4 = fi3.selectbox(
            "Carrera",
            ["Todas"] + sorted(df_global["carrera"].dropna().unique().tolist()),
            key="flt_t4_carr",
        )
        exp_t4 = fi4.selectbox(
            "Experiencia laboral",
            ["Todas"] + sorted(df_global["rango_experiencia"].dropna().unique().tolist()),
            key="flt_t4_exp",
        )

    df_t4 = df_global.copy()
    if busqueda.strip():
        q = busqueda.strip().lower()
        df_t4 = df_t4[
            df_t4["nombre_completo"].str.lower().str.contains(q, na=False)
            | df_t4["email"].fillna("").str.lower().str.contains(q, na=False)
            | df_t4["user_id"].str.lower().str.contains(q, na=False)
        ]
    if tipo_t4 != "Todos":
        df_t4 = df_t4[df_t4["tipo_postulante"] == tipo_t4]
    if carrera_t4 != "Todas":
        df_t4 = df_t4[df_t4["carrera"] == carrera_t4]
    if exp_t4 != "Todas":
        df_t4 = df_t4[df_t4["rango_experiencia"] == exp_t4]

    if df_t4.empty:
        st.info("No se encontraron postulantes con los filtros de búsqueda actuales.")
    else:
        etiquetas_usuario = (
            df_t4["nombre_completo"] + " — " + df_t4["email"].fillna("sin correo")
        ).tolist()
        sel_etiqueta = st.selectbox("Selecciona un postulante para inspeccionar su perfil:", etiquetas_usuario, key="flt_t4_sel")
        fila = df_t4.iloc[etiquetas_usuario.index(sel_etiqueta)]

        st.markdown("### Información del postulante")
        st.markdown('<hr class="linea-dorada">', unsafe_allow_html=True)
        with st.container(border=True):
            info1, info2, info3, info4, info5 = st.columns(5)
            info1.markdown(f"**Nombre**\n\n{fila.get('nombre_completo', 'Sin nombre')}")
            info2.markdown(f"**Correo**\n\n{fila.get('email', 'Sin dato')}")
            info3.markdown(f"**Fecha de registro**\n\n{fila.get('fecha_registro_str', 'Sin fecha')}")
            info4.markdown(f"**Tipo de postulante**\n\n{fila.get('tipo_postulante', 'No especificado')}")
            info5.markdown(f"**Carrera**\n\n{fila.get('carrera', 'No especificada')}")

        st.markdown("### Resumen del postulante")
        st.markdown('<hr class="linea-dorada">', unsafe_allow_html=True)
        r1, r2, r3, r4 = st.columns(4)
        r1.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Perfil completado</div><div class="valor">{int(fila.get("pct_perfil_completado", 0))}%</div></div>',
            unsafe_allow_html=True,
        )
        r2.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Postulaciones</div><div class="valor">{int(fila.get("total_postulaciones", 0))}</div></div>',
            unsafe_allow_html=True,
        )
        r3.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Empleabilidad</div><div class="valor">{fila.get("estado_empleabilidad", "No evaluado")}</div></div>',
            unsafe_allow_html=True,
        )
        r4.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Créditos disponibles</div><div class="valor">{int(fila.get("creditos_disponibles", 0))}</div></div>',
            unsafe_allow_html=True,
        )

        st.markdown("### Perfil profesional y gráficos individuales")
        st.markdown('<hr class="linea-dorada">', unsafe_allow_html=True)

        p1, p2 = st.columns(2)
        with p1.container(border=True):
            st.markdown("**Habilidades registradas**")
            skills_txt = fila.get("lista_skills", "")
            st.write(skills_txt if skills_txt else "Sin habilidades registradas en el CV.")
        with p2.container(border=True):
            st.markdown("**Idiomas registrados**")
            idiomas_txt = fila.get("lista_idiomas", "")
            st.write(idiomas_txt if idiomas_txt else "Sin idiomas registrados.")

        gi_1, gi_2 = st.columns(2)
        with gi_1.container(border=True):
            st.plotly_chart(grafico_radar_individual(fila), width="stretch")
        with gi_2.container(border=True):
            st.plotly_chart(grafico_actividad_individual(fila), width="stretch")

        st.markdown(f"### Listado General Filtrado ({len(df_t4):,} registros)")
        st.markdown('<hr class="linea-dorada">', unsafe_allow_html=True)
        columnas_vista = [
            "nombre_completo",
            "email",
            "fecha_registro_str",
            "tipo_postulante",
            "area_profesional",
            "carrera",
            "ubicacion",
            "disponibilidad",
            "modalidad_trabajo",
            "pct_perfil_completado",
            "total_experiencias",
            "total_practicas",
            "total_skills",
            "total_postulaciones",
            "creditos_disponibles",
            "es_pagador",
        ]
        columnas_existentes = [c for c in columnas_vista if c in df_t4.columns]
        st.dataframe(df_t4[columnas_existentes], width="stretch")