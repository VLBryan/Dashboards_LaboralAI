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
    """Embudo de conversión con métricas iniciales, paso a paso y drop-off."""
    if df_embudo.empty:
        return go.Figure()

    df = df_embudo.copy()
    inicial = max(float(df["cantidad"].iloc[0]), 1.0)
    df["pct_inicial"] = (df["cantidad"] / inicial) * 100
    df["pct_anterior"] = (df["cantidad"] / df["cantidad"].shift(1).fillna(df["cantidad"])) * 100
    df["dropoff"] = (100 - df["pct_anterior"]).clip(lower=0)

    etiquetas = [
        f"<b>{cant:,}</b> ({p_ini:.1f}% total | {p_ant:.1f}% paso)"
        if i > 0
        else f"<b>{cant:,}</b> (100% base)"
        for i, (cant, p_ini, p_ant) in enumerate(
            zip(df["cantidad"], df["pct_inicial"], df["pct_anterior"])
        )
    ]

    paleta_embudo = ["#0F4C81", "#039BE5", "#00897B", "#5E35B1", "#F4B400", "#FB8C00"]

    fig = go.Figure(
        go.Funnel(
            y=df["etapa"],
            x=df["cantidad"],
            text=etiquetas,
            textinfo="text",
            textposition="auto",
            insidetextfont=dict(size=12, color="#FFFFFF"),
            outsidetextfont=dict(size=12, color="#102A43"),
            marker=dict(color=paleta_embudo[: len(df)]),
            connector=dict(line=dict(color="rgba(16, 42, 67, 0.18)", width=1.5)),
            customdata=df[["pct_inicial", "pct_anterior", "dropoff"]].to_numpy(),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Postulantes: <b>%{x:,}</b><br>"
                "% del total registrado: <b>%{customdata[0]:.1f}%</b><br>"
                "Conversión desde etapa previa: <b>%{customdata[1]:.1f}%</b><br>"
                "Caída en este paso (drop-off): <b>%{customdata[2]:.1f}%</b>"
                "<extra></extra>"
            ),
        )
    )
    return _estilizar_figura(fig, "Embudo de Conversión y Retención de Usuarios", alto=400, margen_der=110)


def grafico_ciclo_postulante(df_ciclo: pd.DataFrame) -> go.Figure:
    """Gráfico de barras horizontales ordenado para las 4 etapas del Ciclo del Postulante."""
    if df_ciclo.empty or "etapa_ciclo" not in df_ciclo.columns:
        return go.Figure()

    total = max(int(df_ciclo["cantidad"].sum()), 1)
    df = df_ciclo.copy()
    df["texto"] = df["cantidad"].apply(lambda c: f"<b>{c:,}</b> ({(c / total) * 100:.1f}%)")
    colores = ["#94A3B8", "#F59E0B", "#039BE5", "#00897B"]

    fig = go.Figure(
        go.Bar(
            y=df["etapa_ciclo"],
            x=df["cantidad"],
            orientation="h",
            text=df["texto"],
            textposition="outside",
            cliponaxis=False,
            marker=dict(color=colores[: len(df)]),
            hovertemplate="<b>%{y}</b><br>Postulantes: <b>%{x:,}</b><extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    return _estilizar_figura(fig, "Ciclo de Vida del Postulante (Actividad Real Multi-Colección)", alto=350, margen_der=95)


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
    fig.update_layout(xaxis_type="category")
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


def grafico_demanda_ofertas_acumulada(df_demanda: pd.DataFrame) -> go.Figure:
    """Gráfico combinado de barras (demanda mensual) y línea (demanda acumulada) de ofertas laborales."""
    if df_demanda.empty:
        return go.Figure()

    max_mes = max(float(df_demanda["ofertas_mes"].max()), 1.0)
    max_acum = max(float(df_demanda["ofertas_acumuladas"].max()), 1.0)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df_demanda["mes"],
            y=df_demanda["ofertas_mes"],
            name="Ofertas del mes",
            text=df_demanda["ofertas_mes"],
            textposition="outside",
            cliponaxis=False,
            marker=dict(color="#039BE5"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df_demanda["mes"],
            y=df_demanda["ofertas_acumuladas"],
            name="Acumulado histórico",
            mode="lines+markers+text",
            text=df_demanda["ofertas_acumuladas"],
            textposition="top center",
            cliponaxis=False,
            yaxis="y2",
            line=dict(color="#F4B400", width=3),
            marker=dict(size=8, color="#0F4C81"),
        )
    )
    fig = _estilizar_figura(fig, "Demanda Mensual y Acumulada de Ofertas Laborales", alto=400, margen_der=55)
    fig.update_layout(
        xaxis_type="category",
        margin=dict(t=55, b=65, l=16, r=55),
        yaxis=dict(
            title="Ofertas mensuales",
            range=[0, max_mes * 1.18],
            showgrid=True,
            gridcolor="rgba(16, 42, 67, 0.08)",
            zeroline=False,
        ),
        yaxis2=dict(
            title="Acumulado",
            range=[0, max_acum * 1.18],
            overlaying="y",
            side="right",
            showgrid=False,
            zeroline=False,
        ),
        legend=dict(
            orientation="h",
            y=-0.22,
            x=0.5,
            xanchor="center",
            yanchor="top",
        ),
    )
    return fig


def grafico_brecha_skills(df_brecha: pd.DataFrame) -> go.Figure:
    """Barras horizontales de las Hard Skills más demandadas indicando cobertura en postulantes."""
    if df_brecha.empty:
        return go.Figure()

    df_ord = df_brecha.sort_values("demanda_ofertas", ascending=True)
    etiquetas = [
        f"<b>{dem}</b> ofertas (Cobertura: {cov}%)"
        for dem, cov in zip(df_ord["demanda_ofertas"], df_ord["pct_cobertura"])
    ]
    fig = go.Figure(
        go.Bar(
            y=df_ord["skill_titulo"],
            x=df_ord["demanda_ofertas"],
            orientation="h",
            text=etiquetas,
            textposition="outside",
            cliponaxis=False,
            marker=dict(color="#0F4C81"),
            hovertemplate="<b>%{y}</b><br>Demanda en ofertas: <b>%{x}</b><extra></extra>",
        )
    )
    return _estilizar_figura(fig, "Top Hard Skills Demandadas vs. Cobertura en Postulantes", alto=380, margen_der=165)

def grafico_uso_creditos(df_creditos: pd.DataFrame) -> go.Figure:
    """Barras horizontales que muestran en qué funcionalidades gastan más créditos los postulantes."""
    if df_creditos.empty:
        return go.Figure()

    df_ord = df_creditos.sort_values("creditos_usados", ascending=True)
    etiquetas = [
        f"<b>{cred:,}</b> créditos ({ops:,} usos)"
        for cred, ops in zip(df_ord["creditos_usados"], df_ord["operaciones"])
    ]
    fig = go.Figure(
        go.Bar(
            y=df_ord["concepto"],
            x=df_ord["creditos_usados"],
            orientation="h",
            text=etiquetas,
            textposition="outside",
            cliponaxis=False,
            marker=dict(color="#5E35B1"),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Créditos consumidos: <b>%{x:,}</b><br>"
                "Operaciones realizadas: <b>%{customdata:,}</b><extra></extra>"
            ),
            customdata=df_ord["operaciones"],
        )
    )
    return _estilizar_figura(fig, "Consumo de Créditos por Funcionalidad de Plataforma", alto=360, margen_der=155)