"""Cálculo de KPIs y agregaciones completas para el dominio de Postulantes."""

from __future__ import annotations

import pandas as pd


def calcular_kpis_postulantes(df: pd.DataFrame) -> dict[str, int | float]:
    """Calcula los indicadores clave (KPIs) unificados del módulo de Postulantes."""
    if df.empty:
        return {
            "total_postulantes": 0,
            "usuarios_activos_cuenta": 0,
            "postulantes_con_cv": 0,
            "pct_con_cv": 0.0,
            "activos_7d": 0,
            "usuarios_pagadores": 0,
            "total_postulaciones": 0,
            "promedio_experiencias": 0.0,
            "promedio_skills": 0.0,
            "total_cursos_inscritos": 0,
            "usuarios_con_cursos": 0,
            "total_quizzes": 0,
            "usuarios_con_quizzes": 0,
            "total_chats_ia": 0,
            "usuarios_con_chat": 0,
            "total_eventos": 0,
            "usuarios_con_eventos": 0,
            "total_analisis_empleabilidad": 0,
            "talent_invitados": 0,
        }

    total = len(df)
    con_cv = int(df["tiene_cv"].sum()) if "tiene_cv" in df.columns else 0
    pct_cv = round((con_cv / total) * 100, 1) if total > 0 else 0.0

    return {
        "total_postulantes": total,
        "usuarios_activos_cuenta": int(df["cuenta_activa"].sum()) if "cuenta_activa" in df.columns else total,
        "postulantes_con_cv": con_cv,
        "pct_con_cv": pct_cv,
        "activos_7d": int(df["activo_7d"].sum()) if "activo_7d" in df.columns else 0,
        "usuarios_pagadores": int(df["es_pagador"].sum()) if "es_pagador" in df.columns else 0,
        "total_postulaciones": int(df["total_postulaciones"].sum()) if "total_postulaciones" in df.columns else 0,
        "promedio_experiencias": round(float(df["total_experiencias"].mean()), 1) if "total_experiencias" in df.columns else 0.0,
        "promedio_skills": round(float(df["total_skills"].mean()), 1) if "total_skills" in df.columns else 0.0,
        "total_cursos_inscritos": int(df["total_cursos"].sum()) if "total_cursos" in df.columns else 0,
        "usuarios_con_cursos": int((df["total_cursos"] > 0).sum()) if "total_cursos" in df.columns else 0,
        "total_quizzes": int(df["total_quizzes"].sum()) if "total_quizzes" in df.columns else 0,
        "usuarios_con_quizzes": int((df["total_quizzes"] > 0).sum()) if "total_quizzes" in df.columns else 0,
        "total_chats_ia": int(df["total_chats_ia"].sum()) if "total_chats_ia" in df.columns else 0,
        "usuarios_con_chat": int((df["total_chats_ia"] > 0).sum()) if "total_chats_ia" in df.columns else 0,
        "total_eventos": int(df["total_eventos_plataforma"].sum()) if "total_eventos_plataforma" in df.columns else 0,
        "usuarios_con_eventos": int((df["total_eventos_plataforma"] > 0).sum()) if "total_eventos_plataforma" in df.columns else 0,
        "total_analisis_empleabilidad": int(df["total_analisis_empleabilidad"].sum()) if "total_analisis_empleabilidad" in df.columns else 0,
        "talent_invitados": int(df["tiene_codigo_invitacion"].sum()) if "tiene_codigo_invitacion" in df.columns else 0,
    }


def calcular_embudo_conversion(df: pd.DataFrame) -> pd.DataFrame:
    """Construye el embudo de conversión completo de postulantes en 6 etapas progresivas."""
    if df.empty:
        return pd.DataFrame(columns=["etapa", "cantidad"])

    total = len(df)
    activas = int(df["cuenta_activa"].sum()) if "cuenta_activa" in df.columns else total
    con_cv = int(df["tiene_cv"].sum()) if "tiene_cv" in df.columns else 0

    cols_interaccion = [
        c for c in ("total_chats_ia", "total_quizzes", "total_cursos", "total_analisis_empleabilidad")
        if c in df.columns
    ]
    con_interaccion = int((df[cols_interaccion].sum(axis=1) > 0).sum()) if cols_interaccion else 0
    con_postulacion = int((df["total_postulaciones"] > 0).sum()) if "total_postulaciones" in df.columns else 0
    pagadores = int(df["es_pagador"].sum()) if "es_pagador" in df.columns else 0

    etapas = [
        ("1. Usuarios Registrados", total),
        ("2. Cuentas Activas", activas),
        ("3. Con CV Completado", con_cv),
        ("4. Interactuaron (IA / Cursos / Quiz)", con_interaccion),
        ("5. Con Postulaciones Realizadas", con_postulacion),
        ("6. Usuarios Pagadores", pagadores),
    ]
    return pd.DataFrame(etapas, columns=["etapa", "cantidad"])


def agrupar_columna_categorica(
    df: pd.DataFrame,
    columna: str,
    top_n: int | None = None,
    excluir_valores: tuple[str, ...] = (),
) -> pd.DataFrame:
    """Agrupa y cuenta registros por cualquier columna categórica del DataFrame."""
    if df.empty or columna not in df.columns:
        return pd.DataFrame(columns=[columna, "cantidad"])

    filtrado = df[~df[columna].isin(excluir_valores)] if excluir_valores else df
    if filtrado.empty:
        return pd.DataFrame(columns=[columna, "cantidad"])

    res = (
        filtrado.groupby(columna, as_index=False)
        .size()
        .rename(columns={"size": "cantidad"})
        .sort_values("cantidad", ascending=False)
    )
    return res.head(top_n) if top_n else res


def agrupar_registros_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa la evolución mensual de registros de postulantes."""
    if df.empty or "mes_registro" not in df.columns:
        return pd.DataFrame(columns=["mes_registro", "cantidad"])

    return (
        df[df["mes_registro"].notna() & (df["mes_registro"] != "Sin fecha")]
        .groupby("mes_registro", as_index=False)
        .size()
        .rename(columns={"size": "cantidad"})
        .sort_values("mes_registro", ascending=True)
    )


def resumen_uso_herramientas(df: pd.DataFrame) -> pd.DataFrame:
    """Resume cuántos postulantes han utilizado cada herramienta de la plataforma."""
    if df.empty:
        return pd.DataFrame(columns=["herramienta", "usuarios_activos"])

    herramientas = [
        ("CV Creado", int(df["tiene_cv"].sum()) if "tiene_cv" in df.columns else 0),
        ("Quizzes Completados", int((df["total_quizzes"] > 0).sum()) if "total_quizzes" in df.columns else 0),
        ("Eventos Plataforma", int((df["total_eventos_plataforma"] > 0).sum()) if "total_eventos_plataforma" in df.columns else 0),
        ("Postulaciones Realizadas", int((df["total_postulaciones"] > 0).sum()) if "total_postulaciones" in df.columns else 0),
        ("Cursos Inscritos", int((df["total_cursos"] > 0).sum()) if "total_cursos" in df.columns else 0),
        ("Análisis Empleabilidad", int((df["total_analisis_empleabilidad"] > 0).sum()) if "total_analisis_empleabilidad" in df.columns else 0),
        ("Asistente IA (Chat)", int((df["total_chats_ia"] > 0).sum()) if "total_chats_ia" in df.columns else 0),
    ]
    return pd.DataFrame(herramientas, columns=["herramienta", "usuarios_activos"]).sort_values(
        "usuarios_activos", ascending=False
    )


def volumen_interacciones_totales(df: pd.DataFrame) -> pd.DataFrame:
    """Resume el volumen acumulado de interacciones realizadas en la plataforma."""
    if df.empty:
        return pd.DataFrame(columns=["interaccion", "total"])

    items = [
        ("Eventos Registrados", int(df["total_eventos_plataforma"].sum())),
        ("Quizzes Resueltos", int(df["total_quizzes"].sum())),
        ("Postulaciones Enviadas", int(df["total_postulaciones"].sum())),
        ("Inscripciones a Cursos", int(df["total_cursos"].sum())),
        ("Evaluaciones Empleabilidad", int(df["total_analisis_empleabilidad"].sum())),
        ("Conversaciones IA", int(df["total_chats_ia"].sum())),
    ]
    return pd.DataFrame(items, columns=["interaccion", "total"]).sort_values("total", ascending=False)