"""Página unificada del dashboard de Postulantes (25 visualizaciones, filtros por pestaña y Ficha Individual)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

from src.postulantes.cargar_datos import actualizar_cache_postulantes, cargar_postulantes
from src.postulantes.graficos import (
    grafico_actividad_individual,
    grafico_barras_horizontales,
    grafico_barras_verticales,
    grafico_brecha_skills,
    grafico_ciclo_postulante,
    grafico_demanda_ofertas_acumulada,
    grafico_dona,
    grafico_embudo_conversion,
    grafico_evolucion_area,
    grafico_radar_individual,
    grafico_uso_creditos,
)
from src.postulantes.metricas import (
    agrupar_ciclo_postulante,
    agrupar_columna_categorica,
    agrupar_registros_por_mes,
    calcular_brecha_skills_mercado,
    calcular_demanda_ofertas_mensual,
    calcular_embudo_conversion,
    calcular_kpis_postulantes,
    calcular_uso_creditos,
    normalizar_serie_carreras,
    resumen_uso_herramientas,
    volumen_interacciones_totales,
    calcular_kpis_creditos,
    calcular_reactivacion_postulantes,
    calcular_tiempos_hitos,
)
from src.postulantes.transformaciones import extraer_top_coleccion_filtrada, preparar_postulantes
from ui_helpers import render_sidebar_cache_memoria

# Estilos visuales de alto contraste para jerarquía ejecutiva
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
        margin: 18px 0 12px 0;
        letter-spacing: 0.2px;
    }
    .header-historico {
        background: linear-gradient(90deg, #0B2545 0%, #134074 100%);
        color: #FFFFFF;
        padding: 10px 16px;
        border-radius: 8px 8px 0 0;
        font-weight: 700;
        font-size: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 3px solid #F4B400;
        margin-top: 8px;
    }
    .header-historico span.badge {
        background-color: rgba(244, 180, 0, 0.2);
        color: #FCD34D;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
        border: 1px solid rgba(244, 180, 0, 0.45);
    }
    .card-hist {
        background: linear-gradient(180deg, #F0F6FC 0%, #FFFFFF 100%);
        border: 1px solid #CBD5E1;
        border-top: 3px solid #0F4C81;
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: 0 2px 6px rgba(15, 76, 129, 0.06);
    }
    .card-hist.destacada {
        border-top: 3px solid #00897B;
        background: linear-gradient(180deg, #ECFDF5 0%, #FFFFFF 100%);
    }
    .card-hist .lbl {
        font-size: 12px;
        font-weight: 600;
        color: #475569;
        margin-bottom: 4px;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }
    .card-hist .val {
        font-size: 26px;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.15;
    }
    .card-hist .sub {
        font-size: 12px;
        font-weight: 600;
        color: #00897B;
        margin-top: 4px;
    }
    .tarjeta-kpi-ind {
        background: linear-gradient(180deg, #F0F6FC 0%, #FFFFFF 100%);
        border: 1px solid #CBD5E1;
        border-left: 4px solid #0F4C81;
        padding: 14px 16px;
        border-radius: 8px;
        box-shadow: 0 2px 5px rgba(15, 76, 129, 0.05);
    }
    .tarjeta-kpi-ind .titulo {
        font-size: 12px;
        font-weight: 600;
        color: #475569;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .tarjeta-kpi-ind .valor {
        font-size: 22px;
        font-weight: 800;
        color: #0F172A;
    }
    .ficha-dato-lbl {
        font-size: 11px;
        font-weight: 700;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        margin-bottom: 2px;
    }
    .ficha-dato-val {
        font-size: 14px;
        font-weight: 600;
        color: #0F172A;
    }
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
df_postulantes["carrera"] = normalizar_serie_carreras(df_postulantes["carrera"])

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


tipos_globales = ["Todos"] + sorted(df_postulantes["tipo_postulante"].dropna().unique().tolist())
tipo_global_sel = st.sidebar.selectbox(
    "Origen (Código de invitación)",
    tipos_globales,
    key="flt_tipo_global",
)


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

if tipo_global_sel != "Todos":
    df_global = df_global[df_global["tipo_postulante"] == tipo_global_sel]

# ==============================================================================
# NAVEGACIÓN POR PESTAÑAS CON FILTROS PERSONALIZADOS
# ==============================================================================
tab_resumen, tab_perfil, tab_actividad, tab_individual,tab_creditos = st.tabs(
    [
        "1. Resumen y Conversión (6 gráficos)",
        "2. Perfil Profesional y Talent (10 gráficos)",
        "3. Uso de Plataforma y Formación (8 gráficos)",
        "4. Ficha Individual y Registros (2 gráficos + Ficha)",
        "5. Créditos (Saldo, Uso y Funciones Más Pedidas)"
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

    # --- BLOQUE 1: PANORAMA HISTÓRICO GLOBAL ---
    st.markdown(
        """
        <div class="header-historico">
            <span>PANORAMA HISTÓRICO GLOBAL (TODA LA BASE DE DATOS)</span>
            <span class="badge">Sin filtros aplicados</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div style="height: 8px;"></div>', unsafe_allow_html=True)

    h1, h2, h3, h4, h5 = st.columns(5)
    with h1:
        st.markdown(
            f"""
            <div class="card-hist">
                <div class="lbl">Total Postulantes</div>
                <div class="val">{kpis_hist['total_postulantes']:,}</div>
                <div class="sub" style="color:#475569;">100% universo registrado</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h2:
        st.markdown(
            f"""
            <div class="card-hist destacada">
                <div class="lbl">Activos Reales (30d)</div>
                <div class="val">{kpis_hist['activos_30d']:,}</div>
                <div class="sub">↑ {kpis_hist['frecuentes_30d']} frecuentes (≥3d)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h3:
        st.markdown(
            f"""
            <div class="card-hist">
                <div class="lbl">Con CV Creado</div>
                <div class="val">{kpis_hist['postulantes_con_cv']:,}</div>
                <div class="sub">↑ {kpis_hist['pct_con_cv']}% del total</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h4:
        st.markdown(
            f"""
            <div class="card-hist">
                <div class="lbl">Postulaciones Totales</div>
                <div class="val">{kpis_hist['total_postulaciones']:,}</div>
                <div class="sub" style="color:#475569;">Histórico acumulado</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h5:
        st.markdown(
            f"""
            <div class="card-hist">
                <div class="lbl">Usuarios Pagadores</div>
                <div class="val">{kpis_hist['usuarios_pagadores']:,}</div>
                <div class="sub" style="color:#475569;">Conversión monetaria</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)

    # --- BLOQUE 2: DESPLEGABLE INTERACTIVO DEL FILTRO ACTIVO ---
    with st.expander(
        f"Métricas detalladas del filtro activo: {etiqueta_periodo} ({kpis['total_postulantes']:,} postulantes — {pct_hist_postulantes}% del histórico)",
        expanded=False,
    ):
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1.container(border=True):
            st.metric(
                f"Postulantes ({etiqueta_periodo})",
                f"{kpis['total_postulantes']:,}",
                f"{pct_hist_postulantes}% del histórico",
            )
        with c2.container(border=True):
            st.metric("Activos Reales (30d)", f"{kpis['activos_30d']:,}", f"{kpis['frecuentes_30d']} frecuentes (≥3d)")
        with c3.container(border=True):
            st.metric("Dormidos (>30d sin uso)", f"{kpis['dormidos_30d']:,}")
        with c4.container(border=True):
            st.metric("Con CV Creado", f"{kpis['postulantes_con_cv']:,}", f"{kpis['pct_con_cv']}%")
        with c5.container(border=True):
            st.metric("Usuarios Pagadores", f"{kpis['usuarios_pagadores']:,}")

        c6, c7, c8, c9, c10 = st.columns(5)
        with c6.container(border=True):
            st.metric("Postulaciones", f"{kpis['total_postulaciones']:,}")
        with c7.container(border=True):
            st.metric("Segmento Talent", f"{kpis['talent_invitados']:,}")
        with c8.container(border=True):
            st.metric("Eval. Empleabilidad", f"{kpis['total_analisis_empleabilidad']:,}")
        with c9.container(border=True):
            st.metric("Promedio Experiencias", kpis["promedio_experiencias"])
        with c10.container(border=True):
            st.metric("Promedio Skills", kpis["promedio_skills"])

    # --- BLOQUE 3: GRÁFICOS PRINCIPALES DE CONVERSIÓN Y CICLO ---
    st.markdown('<div class="seccion-banner">Ciclo de Vida, Conversión y Crecimiento Temporal</div>', unsafe_allow_html=True)

    g1_1, g1_2 = st.columns(2)
    with g1_1.container(border=True):
        st.plotly_chart(grafico_ciclo_postulante(agrupar_ciclo_postulante(df_t1)), width="stretch")
    with g1_2.container(border=True):
        st.plotly_chart(grafico_embudo_conversion(calcular_embudo_conversion(df_t1)), width="stretch")

    g1_3, g1_4 = st.columns(2)
    with g1_3.container(border=True):
        st.plotly_chart(grafico_evolucion_area(agrupar_registros_por_mes(df_t1)), width="stretch")
    with g1_4.container(border=True):
        st.plotly_chart(
            grafico_barras_verticales(
                agrupar_columna_categorica(df_t1, "anio_registro", excluir_valores=("Sin fecha",)).sort_values("anio_registro"),
                "anio_registro",
                "Postulantes Registrados por Año",
                color_unico="#0F4C81",
            ),
            width="stretch",
        )

    g1_5, g1_6 = st.columns(2)
    with g1_5.container(border=True):
        st.plotly_chart(
            grafico_dona(
                agrupar_columna_categorica(df_t1, "tipo_postulante"),
                "tipo_postulante",
                "Distribución por Código de Invitación (Heroes / Core / Aliados)",
            ),
            width="stretch",
        )
    with g1_6.container(border=True):
        df_cv_estado = pd.DataFrame(
            {
                "estado": ["Con CV Creado", "Sin CV"],
                "cantidad": [int(df_t1["tiene_cv"].sum()), int((~df_t1["tiene_cv"]).sum())],
            }
        )
        st.plotly_chart(grafico_dona(df_cv_estado, "estado", "Proporción de Postulantes con CV"), width="stretch")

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
# PESTAÑA 3: USO DE PLATAFORMA Y FORMACIÓN (8 GRÁFICOS + DESAFÍO 1)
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

    df_uso_cred = calcular_uso_creditos(datos_crudos, df_t3, top_n=10)
    with st.container(border=True):
        if df_uso_cred.empty:
            st.markdown("**Consumo de Créditos por Funcionalidad de Plataforma**")
            st.info("No se registran consumos de créditos para los postulantes en el filtro actual.")
        else:
            st.plotly_chart(grafico_uso_creditos(df_uso_cred), width="stretch")

    st.markdown(
        '<div class="seccion-banner">Tiempo Promedio de Reactivación (Retorno entre Acciones Reales)</div>',
        unsafe_allow_html=True,
    )
    react = calcular_reactivacion_postulantes(datos_crudos, df_t3)

    rc1, rc2, rc3, rc4 = st.columns(4)
    with rc1.container(border=True):
        st.metric("Promedio global de retorno", f"{react['global_dias']} días", f"{react['global_horas']} horas")
    with rc2.container(border=True):
        st.metric("Mediana global de retorno", f"{react['mediana_horas']} h")
    with rc3.container(border=True):
        st.metric("Usuarios reactivados", f"{react['usuarios_reactivados']:,}")
    with rc4.container(border=True):
        st.metric("Criterio", "Entre acciones", "6 colecciones MongoDB")

    df_react_func = react["por_funcionalidad"]
    if df_react_func.empty:
        st.info("No hay suficientes acciones repetidas para calcular el tiempo de reactivación en el filtro actual.")
    else:
        gr1, gr2 = st.columns(2)
        with gr1.container(border=True):
            st.plotly_chart(
                grafico_barras_horizontales(
                    df_react_func,
                    "funcionalidad",
                    "promedio_dias",
                    "Tiempo Promedio de Retorno por Funcionalidad (Días)",
                    escala_color="Blues",
                    etiqueta_x="Días promedio entre acciones",
                ),
                width="stretch",
                key="chart_t3_reactivacion_dias",
            )
        with gr2.container(border=True):
            st.markdown("**Detalle de Reactivación por Funcionalidad**")
            st.dataframe(
                df_react_func.rename(
                    columns={
                        "funcionalidad": "Funcionalidad",
                        "promedio_dias": "Promedio (días)",
                        "promedio_horas": "Promedio (horas)",
                        "mediana_horas": "Mediana (horas)",
                        "usuarios_con_retorno": "Usuarios con retorno",
                        "retornos": "Retornos medidos",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

    st.markdown(
        '<div class="seccion-banner">Tiempo de Uso de Funcionalidades (Hitos Reales Registrados)</div>',
        unsafe_allow_html=True,
    )
    hitos = calcular_tiempos_hitos(datos_crudos, df_t3)

    th1, th2, th3 = st.columns(3)
    with th1.container(border=True):
        st.metric(
            "Registro → Primer CV",
            f"{hitos['reg_a_cv_dias']} días prom.",
            f"Mediana: {hitos['reg_a_cv_mediana_h']} h ({hitos['n_cv']} usuarios)",
        )
    with th2.container(border=True):
        st.metric(
            "Registro → 1.ª Postulación",
            f"{hitos['reg_a_app_dias']} días prom.",
            f"Mediana: {hitos['reg_a_app_mediana_h']} h ({hitos['n_app']} usuarios)",
        )
    with th3.container(border=True):
        st.metric(
            "Primer CV → 1.ª Postulación",
            f"{hitos['cv_a_app_dias']} días prom.",
            f"Mediana: {hitos['cv_a_app_mediana_h']} h ({hitos['n_cv_app']} usuarios)",
        )

    st.caption(
        "Nota técnica: MongoDB registra únicamente el evento de finalización (cv_created, cv_uploaded, applications.createdAt) "
        "y no la hora de inicio del formulario. Por ello se muestra el tiempo entre hitos. "
        "Para medir la duración intra-tarea en minutos se requiere instrumentar eventos de inicio y fin en el backend."
    )

    st.markdown(
        '<div class="seccion-banner">Desafío 1: Demanda del Mercado vs. Prioridad de Cursos y Habilidades</div>',
        unsafe_allow_html=True,
    )

    df_demanda_jobs = calcular_demanda_ofertas_mensual(datos_crudos)
    df_brecha_sk = calcular_brecha_skills_mercado(datos_crudos, df_postulantes, top_n=10)

    d1_1, d1_2 = st.columns(2)
    with d1_1.container(border=True):
        st.plotly_chart(grafico_demanda_ofertas_acumulada(df_demanda_jobs), width="stretch")
    with d1_2.container(border=True):
        st.plotly_chart(grafico_brecha_skills(df_brecha_sk), width="stretch")

    if not df_brecha_sk.empty:
        with st.container(border=True):
            st.markdown("**Matriz de Priorización de Cursos y Capacitación (Basada en Demanda vs. Cobertura)**")
            tabla_prio = df_brecha_sk[
                ["skill_titulo", "demanda_ofertas", "postulantes_con_skill", "pct_cobertura", "prioridad_curso"]
            ].rename(
                columns={
                    "skill_titulo": "Habilidad Demandada",
                    "demanda_ofertas": "Menciones en Ofertas",
                    "postulantes_con_skill": "Postulantes que la tienen",
                    "pct_cobertura": "% Cobertura Universo",
                    "prioridad_curso": "Prioridad de Curso",
                }
            )
            st.dataframe(tabla_prio, width="stretch", hide_index=True)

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

        st.markdown('<div class="seccion-banner">Ficha Ejecutiva del Postulante</div>', unsafe_allow_html=True)

        with st.container(border=True):
            info1, info2, info3, info4, info5, info6 = st.columns([1.4, 1.5, 1.0, 1.1, 1.3, 1.3])
            info1.markdown(
                f'<div class="ficha-dato-lbl">Nombre</div><div class="ficha-dato-val">{fila.get("nombre_completo", "Sin nombre")}</div>',
                unsafe_allow_html=True,
            )
            info2.markdown(
                f'<div class="ficha-dato-lbl">Correo</div><div class="ficha-dato-val">{fila.get("email", "Sin dato")}</div>',
                unsafe_allow_html=True,
            )
            info3.markdown(
                f'<div class="ficha-dato-lbl">Registro</div><div class="ficha-dato-val">{fila.get("fecha_registro_str", "Sin fecha")}</div>',
                unsafe_allow_html=True,
            )
            info4.markdown(
                f'<div class="ficha-dato-lbl">Origen</div><div class="ficha-dato-val">{fila.get("tipo_postulante", "No especificado")}</div>',
                unsafe_allow_html=True,
            )
            info5.markdown(
                f'<div class="ficha-dato-lbl">Carrera</div><div class="ficha-dato-val">{fila.get("carrera", "No especificada")}</div>',
                unsafe_allow_html=True,
            )
            info6.markdown(
                f'<div class="ficha-dato-lbl">Etapa de Ciclo</div><div class="ficha-dato-val">{fila.get("etapa_ciclo", "Sin dato")}</div>',
                unsafe_allow_html=True,
            )

        st.markdown('<div style="height: 8px;"></div>', unsafe_allow_html=True)

        r1, r2, r3, r4, r5 = st.columns(5)
        r1.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Perfil completado</div><div class="valor">{int(fila.get("pct_perfil_completado", 0))}%</div></div>',
            unsafe_allow_html=True,
        )
        r2.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Días activos</div><div class="valor">{int(fila.get("dias_distintos_actividad", 0))} d</div></div>',
            unsafe_allow_html=True,
        )
        r3.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Postulaciones</div><div class="valor">{int(fila.get("total_postulaciones", 0))}</div></div>',
            unsafe_allow_html=True,
        )
        r4.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Empleabilidad</div><div class="valor">{fila.get("estado_empleabilidad", "No evaluado")}</div></div>',
            unsafe_allow_html=True,
        )
        r5.markdown(
            f'<div class="tarjeta-kpi-ind"><div class="titulo">Créditos disponibles</div><div class="valor">{int(fila.get("creditos_disponibles", 0))}</div></div>',
            unsafe_allow_html=True,
        )

        st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)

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

        st.markdown(
            f'<div class="seccion-banner">Base de Datos de Postulantes Filtrados ({len(df_t4):,} registros)</div>',
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            columnas_vista = [
                "nombre_completo",
                "email",
                "fecha_registro_str",
                "etapa_ciclo",
                "dias_distintos_actividad",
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
            st.dataframe(df_t4[columnas_existentes], width="stretch", hide_index=True)


# ------------------------------------------------------------------------------
# PESTAÑA 5: CRÉDITOS (SALDO, USO Y FUNCIONES MÁS PEDIDAS)
# ------------------------------------------------------------------------------
with tab_creditos:
    st.markdown('<div class="seccion-banner">Resumen de Créditos y Funcionalidades Más Pedidas</div>', unsafe_allow_html=True)

    kpis_cred = calcular_kpis_creditos(datos_crudos, df_global)
    df_uso_cred_t5 = calcular_uso_creditos(datos_crudos, df_global, top_n=15)

    kc1, kc2, kc3, kc4 = st.columns(4)
    with kc1.container(border=True):
        st.metric("Usuarios con créditos hoy", f"{kpis_cred['usuarios_con_saldo']:,}", f"{kpis_cred['total_saldo']:,} créditos totales")
    with kc2.container(border=True):
        st.metric("Usuarios que usaron créditos", f"{kpis_cred['usuarios_que_usaron']:,}")
    with kc3.container(border=True):
        st.metric("Créditos consumidos (válidos)", f"{kpis_cred['total_creditos_usados']:,}", f"{kpis_cred['total_operaciones']:,} operaciones")
    with kc4.container(border=True):
        st.metric("Función más pedida", kpis_cred["funcion_mas_pedida"], f"{kpis_cred['usos_mas_pedida']:,} usos")

    gc1, gc2 = st.columns(2)
    with gc1.container(border=True):
        if df_uso_cred_t5.empty:
            st.markdown("**Consumo de Créditos por Funcionalidad**")
            st.info("No se registran consumos de créditos para el filtro actual.")
        else:
            st.plotly_chart(grafico_uso_creditos(df_uso_cred_t5), width="stretch", key="chart_t5_uso_creditos")

    with gc2.container(border=True):
        if df_uso_cred_t5.empty:
            st.markdown("**Funciones Más Pedidas (por cantidad de usos)**")
            st.info("Sin operaciones registradas para el filtro actual.")
        else:
            st.plotly_chart(
                grafico_barras_horizontales(
                    df_uso_cred_t5.sort_values("operaciones", ascending=False),
                    "concepto",
                    "operaciones",
                    "Funciones Más Pedidas (por cantidad de usos)",
                    escala_color="Teal",
                    etiqueta_x="Cantidad de usos (operaciones)",
                ),
                width="stretch",
                key="chart_t5_funciones_mas_pedidas"
            )

    if not df_uso_cred_t5.empty:
        with st.container(border=True):
            st.markdown("**Detalle de Uso de Créditos por Funcionalidad**")
            st.dataframe(
                df_uso_cred_t5.rename(
                    columns={
                        "concepto": "Funcionalidad",
                        "operaciones": "Cantidad de usos",
                        "creditos_usados": "Créditos consumidos",
                    }
                ),
                width="stretch",
                hide_index=True,
            )