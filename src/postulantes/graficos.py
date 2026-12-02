"""Funciones de visualización (Plotly) de alto impacto visual para Postulantes."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

PALETA_MODERNA = [
    "#0F4C81",  # Azul profundo
    "#00897B",  # Verde esmeralda
    "#F4B400",  # Dorado ejecutivo
    "#5E35B1",  # Índigo
    "#039BE5",  # Cian brillante
    "#E53935",  # Coral
    "#43A047",  # Verde bosque
    "#FB8C00",  # Ámbar
]


def _estilizar_figura(fig: go.Figure, titulo: str, alto: int = 360, margen_der: int = 45) -> go.Figure:
    """Aplica estética moderna, limpia, con aire y tipografía clara."""
    fig.update_layout(
        title=dict(text=f"<b>{titulo}</b>", font=dict(size=14, color="#102A43"), x=0.01),
        height=alto,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=48, b=24, l=16, r=margen_der),
        font=dict(family="sans-serif", size=12, color="#334E68"),
        hoverlabel=dict(bgcolor="#102A43", font_size=12, font_color="#FFFFFF"),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(16, 42, 67, 0.08)", zeroline=False)
    fig.update_yaxes(showgrid=False, zeroline=False)
    return fig


def grafico_evolucion_area(df_mensual: pd.DataFrame) -> go.Figure:
    """Gráfico de área + línea suavizada con marcadores para evolución mensual."""
    if df_mensual.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_mensual["mes_registro"],
            y=df_mensual["cantidad"],
            mode="lines+markers+text",
            text=df_mensual["cantidad"],
            textposition="top center",
            line=dict(color="#0F4C81", width=3, shape="spline"),
            marker=dict(size=8, color="#F4B400", line=dict(width=2, color="#0F4C81")),
            fill="tozeroy",
            fillcolor="rgba(15, 76, 129, 0.14)",
            name="Registros",
        )
    )
    fig.update_layout(xaxis_type="category", showlegend=False)
    return _estilizar_figura(fig, "Evolución Mensual de Postulantes Registrados", alto=370)


def grafico_embudo_conversion(df_embudo: pd.DataFrame) -> go.Figure:
    """Embudo de conversión con paleta contrastada."""
    if df_embudo.empty:
        return go.Figure()

    fig = go.Figure(
        go.Funnel(
            y=df_embudo["etapa"],
            x=df_embudo["cantidad"],
            textinfo="value+percent initial",
            textfont=dict(size=12, color="#FFFFFF"),
            marker=dict(color=["#0F4C81", "#039BE5", "#00897B", "#F4B400"]),
            connector=dict(line=dict(color="rgba(16, 42, 67, 0.15)", width=1)),
        )
    )
    return _estilizar_figura(fig, "Embudo de Conversión de Usuarios", alto=370)


def grafico_dona(df_grupo: pd.DataFrame, col_cat: str, titulo: str, alto: int = 350) -> go.Figure:
    """Gráfico de dona moderno con etiquetas limpias."""
    if df_grupo.empty or col_cat not in df_grupo.columns:
        return go.Figure()

    fig = px.pie(
        df_grupo,
        names=col_cat,
        values="cantidad",
        hole=0.52,
        color_discrete_sequence=PALETA_MODERNA,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        marker=dict(line=dict(color="#FFFFFF", width=2)),
    )
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.15, x=0.5, xanchor="center"))
    return _estilizar_figura(fig, titulo, alto=alto, margen_der=16)


def grafico_barras_horizontales(
    df_grupo: pd.DataFrame,
    col_cat: str,
    col_val: str,
    titulo: str,
    escala_color: str = "Blues",
    etiqueta_x: str = "Postulantes",
    alto: int = 360,
) -> go.Figure:
    """Barras horizontales con degradado continuo según volumen."""
    if df_grupo.empty or col_cat not in df_grupo.columns:
        return go.Figure()

    df_ord = df_grupo.sort_values(col_val, ascending=True)
    fig = px.bar(
        df_ord,
        x=col_val,
        y=col_cat,
        orientation="h",
        text=col_val,
        color=col_val,
        color_continuous_scale=escala_color,
        labels={col_val: etiqueta_x, col_cat: ""},
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_coloraxes(showscale=False)
    return _estilizar_figura(fig, titulo, alto=alto, margen_der=55)


def grafico_barras_verticales(
    df_grupo: pd.DataFrame,
    col_cat: str,
    titulo: str,
    color_unico: str = "#00897B",
    alto: int = 350,
) -> go.Figure:
    """Barras verticales con valores destacados encima."""
    if df_grupo.empty or col_cat not in df_grupo.columns:
        return go.Figure()

    fig = px.bar(
        df_grupo,
        x=col_cat,
        y="cantidad",
        text="cantidad",
        color_discrete_sequence=[color_unico],
        labels={col_cat: "", "cantidad": "Postulantes"},
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    return _estilizar_figura(fig, titulo, alto=alto, margen_der=25)


def grafico_radar_individual(fila: pd.Series) -> go.Figure:
    """Gráfico Radar (Araña) que compara la madurez del perfil de un postulante en 6 dimensiones."""
    categorias = [
        "Completitud CV",
        "Experiencia",
        "Skills",
        "Formación/Cursos",
        "Actividad IA/Quiz",
        "Postulaciones",
    ]
    valores = [
        min(float(fila.get("pct_perfil_completado", 0)), 100.0),
        min(float(fila.get("total_experiencias", 0)) * 25.0, 100.0),
        min(float(fila.get("total_skills", 0)) * 12.5, 100.0),
        min(float(fila.get("total_educaciones", 0) + fila.get("total_cursos", 0)) * 25.0, 100.0),
        min(float(fila.get("total_chats_ia", 0) + fila.get("total_quizzes", 0)) * 20.0, 100.0),
        min(float(fila.get("total_postulaciones", 0)) * 20.0, 100.0),
    ]

    fig = go.Figure(
        go.Scatterpolar(
            r=valores + [valores[0]],
            theta=categorias + [categorias[0]],
            fill="toself",
            fillcolor="rgba(0, 137, 123, 0.22)",
            line=dict(color="#00897B", width=2.5),
            marker=dict(size=7, color="#0F4C81"),
            name=str(fila.get("nombre_completo", "Postulante")),
        )
    )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], showticklabels=False, gridcolor="rgba(16,42,67,0.12)"),
            angularaxis=dict(gridcolor="rgba(16,42,67,0.12)"),
            bgcolor="rgba(0,0,0,0)",
        ),
        showlegend=False,
    )
    return _estilizar_figura(fig, "Radar de Madurez del Perfil (0 a 100 pts)", alto=330, margen_der=25)


def grafico_actividad_individual(fila: pd.Series) -> go.Figure:
    """Gráfico de barras horizontales con toda la actividad del postulante seleccionado."""
    df_ind = pd.DataFrame(
        {
            "dimension": [
                "Experiencias Laborales",
                "Prácticas",
                "Educaciones",
                "Skills Registradas",
                "Idiomas",
                "Cursos Inscritos",
                "Quizzes Resueltos",
                "Chats con IA",
                "Eventos Plataforma",
                "Postulaciones",
            ],
            "cantidad": [
                int(fila.get("total_experiencias", 0)),
                int(fila.get("total_practicas", 0)),
                int(fila.get("total_educaciones", 0)),
                int(fila.get("total_skills", 0)),
                int(fila.get("total_idiomas", 0)),
                int(fila.get("total_cursos", 0)),
                int(fila.get("total_quizzes", 0)),
                int(fila.get("total_chats_ia", 0)),
                int(fila.get("total_eventos_plataforma", 0)),
                int(fila.get("total_postulaciones", 0)),
            ],
        }
    )
    return grafico_barras_horizontales(
        df_ind,
        "dimension",
        "cantidad",
        "Desglose Completo de Perfil e Interacciones del Postulante",
        escala_color="Teal",
        etiqueta_x="Cantidad",
        alto=330,
    )