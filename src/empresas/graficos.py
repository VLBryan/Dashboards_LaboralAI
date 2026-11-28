import plotly.express as px


def ofertas_por_estado(datos):
    """Graficar ofertas por estado con la paleta de Laboral.AI."""
    figura = px.bar(
        datos,
        x="estado",
        y="cantidad_ofertas",
        text="cantidad_ofertas",
        custom_data=["porcentaje"],
        title="Ofertas por estado registrado",
        labels={
            "estado": "Estado",
            "cantidad_ofertas": "Cantidad de ofertas",
        },
        color="estado",
        color_discrete_map={
            "OPEN": "#19B9EC",
            "CLOSED": "#087CFA",
            "Sin estado": "#536487",
        },
    )

    figura.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Estado: %{x}<br>"
            "Ofertas: %{y}<br>"
            "Porcentaje: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(
            color="#101C34",
            size=22,
        ),
        showlegend=False,
        margin=dict(t=90, b=60, l=70, r=40),
    )

    figura.update_xaxes(
        tickvals=["CLOSED", "OPEN"],
        ticktext=["Cerradas", "Abiertas"],
        showgrid=False,
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    return figura


def ofertas_por_modalidad(datos):
    """Graficar las modalidades de las ofertas seleccionadas."""
    ordenados = datos.sort_values(
        "cantidad_ofertas",
        ascending=True,
    )

    figura = px.bar(
        ordenados,
        x="cantidad_ofertas",
        y="modalidad",
        orientation="h",
        text="cantidad_ofertas",
        custom_data=["porcentaje"],
        color="modalidad",
        color_discrete_map={
            "Presencial": "#087CFA",
            "Híbrido": "#19B9EC",
            "Remoto": "#0047C7",
            "Sin especificar": "#536487",
        },
        labels={
            "cantidad_ofertas": "Cantidad de ofertas",
            "modalidad": "Modalidad",
        },
        title="Ofertas por modalidad de trabajo",
    )

    figura.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Modalidad: %{y}<br>"
            "Ofertas: %{x}<br>"
            "Porcentaje: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        showlegend=False,
        margin=dict(t=90, b=60, l=110, r=80),
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        categoryorder="array",
        categoryarray=ordenados["modalidad"].tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    return figura


def ofertas_por_mes(datos):
    """Graficar ofertas según su mes de creación."""
    ordenados = datos.sort_values("mes")

    figura = px.line(
        ordenados,
        x="mes",
        y="cantidad_ofertas",
        markers=True,
        text="cantidad_ofertas",
        title="Evolución mensual de ofertas",
        labels={
            "mes": "Mes de creación",
            "cantidad_ofertas": "Cantidad de ofertas",
        },
    )

    figura.update_traces(
        line=dict(color="#087CFA", width=3),
        marker=dict(
            color="#19B9EC",
            size=9,
            line=dict(color="#0047C7", width=1),
        ),
        textposition="top center",
        fill="tozeroy",
        fillcolor="rgba(8, 124, 250, 0.08)",
        cliponaxis=False,
        hovertemplate=(
            "Mes: %{x}<br>"
            "Ofertas creadas: %{y}"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        margin=dict(t=90, b=60, l=70, r=50),
    )

    figura.update_xaxes(
        type="category",
        showgrid=False,
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    return figura


def ofertas_por_region(datos):
    """Graficar ofertas por departamento geográfico."""
    ordenados = datos.sort_values(
        by=["cantidad_ofertas", "region"],
        ascending=[True, False],
    )

    figura = px.bar(
        ordenados,
        x="cantidad_ofertas",
        y="region",
        orientation="h",
        text="cantidad_ofertas",
        custom_data=["porcentaje"],
        title="Ofertas por región",
        labels={
            "cantidad_ofertas": "Cantidad de ofertas",
            "region": "Región",
        },
    )

    colores = [
        "#536487"
        if region == "Sin ubicación informada"
        else "#087CFA"
        for region in ordenados["region"]
    ]

    figura.update_traces(
        marker_color=colores,
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Región: %{y}<br>"
            "Ofertas: %{x}<br>"
            "Porcentaje: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        height=max(450, len(ordenados) * 30 + 160),
        showlegend=False,
        margin=dict(t=90, b=60, l=190, r=80),
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        categoryorder="array",
        categoryarray=ordenados["region"].tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    return figura


def ofertas_por_nivel(datos):
    """Graficar ofertas por nivel laboral reconocido."""
    ordenados = datos.sort_values(
        "cantidad_ofertas",
        ascending=True,
    )

    figura = px.bar(
        ordenados,
        x="cantidad_ofertas",
        y="nivel_laboral",
        orientation="h",
        text="cantidad_ofertas",
        custom_data=["porcentaje"],
        color="nivel_laboral",
        color_discrete_map={
            "Prácticas": "#087CFA",
            "Junior": "#19B9EC",
            "Semi Senior": "#005CC8",
            "Senior": "#0047C7",
            "Sin nivel reconocido": "#536487",
        },
        title="Ofertas por nivel laboral",
        labels={
            "cantidad_ofertas": "Cantidad de ofertas",
            "nivel_laboral": "Nivel laboral",
        },
    )

    figura.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Nivel: %{y}<br>"
            "Ofertas: %{x}<br>"
            "Porcentaje: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        showlegend=False,
        height=max(420, len(ordenados) * 65 + 150),
        margin=dict(t=90, b=60, l=190, r=80),
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        categoryorder="array",
        categoryarray=ordenados["nivel_laboral"].tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    return figura


def ofertas_por_categoria(datos):
    """Graficar ofertas únicas por categoría profesional."""
    ordenados = datos.sort_values(
        by=["cantidad_ofertas", "categoria_id"],
        ascending=[True, True],
    ).copy()

    # El ID evita combinar categorías que pudieran tener igual nombre.
    figura = px.bar(
        ordenados,
        x="cantidad_ofertas",
        y="categoria_id",
        orientation="h",
        text="cantidad_ofertas",
        custom_data=["categoria_nombre"],
        labels={
            "cantidad_ofertas": "Cantidad de ofertas",
            "categoria_id": "Categoría profesional",
        },
        title="Ofertas por categoría profesional",
    )

    figura.update_traces(
        marker_color="#087CFA",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Categoría: %{customdata[0]}<br>"
            "Ofertas: %{x}"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=13,
        ),
        title_font=dict(color="#101C34", size=22),
        height=max(450, len(ordenados) * 35 + 160),
        margin=dict(t=90, b=70, l=350, r=80),
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=ordenados["categoria_id"].tolist(),
        tickvals=ordenados["categoria_id"].tolist(),
        ticktext=ordenados["categoria_nombre"].tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    return figura


def ofertas_por_origen(datos):
    """Graficar el origen informado de las ofertas."""
    ordenados = datos.sort_values(
        "cantidad_ofertas",
        ascending=True,
    )

    figura = px.bar(
        ordenados,
        x="cantidad_ofertas",
        y="origen",
        orientation="h",
        text="cantidad_ofertas",
        custom_data=["porcentaje"],
        color="origen",
        color_discrete_map={
            "Externa": "#087CFA",
            "Interna": "#19B9EC",
            "Sin especificar": "#536487",
        },
        labels={
            "cantidad_ofertas": "Cantidad de ofertas",
            "origen": "Origen",
        },
        title="Ofertas por origen",
    )

    figura.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Origen: %{y}<br>"
            "Ofertas: %{x}<br>"
            "Porcentaje: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        showlegend=False,
        height=450,
        margin=dict(t=90, b=60, l=160, r=80),
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        categoryorder="array",
        categoryarray=ordenados["origen"].tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    return figura


def postulaciones_por_estado(datos):
    """Graficar postulaciones por su estado actual registrado."""
    ordenados = datos.sort_values(
        "cantidad_postulaciones",
        ascending=True,
    )

    figura = px.bar(
        ordenados,
        x="cantidad_postulaciones",
        y="estado",
        orientation="h",
        text="cantidad_postulaciones",
        custom_data=["porcentaje"],
        labels={
            "cantidad_postulaciones": "Cantidad de postulaciones",
            "estado": "Estado",
        },
        title="Postulaciones por estado actual",
    )

    figura.update_traces(
        marker_color=[
            "#536487" if estado == "Sin estado" else "#087CFA"
            for estado in ordenados["estado"]
        ],
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Estado: %{y}<br>"
            "Postulaciones: %{x}<br>"
            "Porcentaje: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        height=max(450, len(ordenados) * 40 + 160),
        margin=dict(t=90, b=60, l=180, r=80),
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        categoryorder="array",
        categoryarray=ordenados["estado"].tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    return figura


def postulaciones_por_mes(datos):
    """Graficar postulaciones según su mes de creación."""
    ordenados = datos.sort_values("mes")

    figura = px.line(
        ordenados,
        x="mes",
        y="cantidad_postulaciones",
        markers=True,
        text="cantidad_postulaciones",
        labels={
            "mes": "Mes de creación",
            "cantidad_postulaciones": "Cantidad de postulaciones",
        },
        title="Evolución mensual de postulaciones",
    )

    figura.update_traces(
        line=dict(color="#087CFA", width=3),
        marker=dict(
            color="#19B9EC",
            size=9,
            line=dict(color="#0047C7", width=1),
        ),
        textposition="top center",
        fill="tozeroy",
        fillcolor="rgba(8, 124, 250, 0.08)",
        cliponaxis=False,
        hovertemplate=(
            "Mes: %{x}<br>"
            "Postulaciones creadas: %{y}"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        margin=dict(t=90, b=60, l=70, r=50),
    )

    figura.update_xaxes(
        type="category",
        showgrid=False,
        title_font_color="#101C34",
    )

    figura.update_yaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    return figura


def ranking_ofertas_postulaciones(datos):
    """Graficar ofertas distinguiéndolas por su identificador."""
    ordenados = datos.sort_values(
        by=["cantidad_postulaciones", "oferta_id"],
        ascending=[True, True],
    ).copy()

    figura = px.bar(
        ordenados,
        x="cantidad_postulaciones",
        y="oferta_id",
        orientation="h",
        text="cantidad_postulaciones",
        custom_data=[
            "oferta_titulo",
            "empleador_mostrado",
            "oferta_id",
        ],
        labels={
            "cantidad_postulaciones": "Postulaciones del período",
            "oferta_id": "Oferta",
        },
        title="Ofertas con más postulaciones del período",
    )

    figura.update_traces(
        marker_color="#087CFA",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Oferta: %{customdata[0]}<br>"
            "Empleador: %{customdata[1]}<br>"
            "ID: %{customdata[2]}<br>"
            "Postulaciones del período: %{x}"
            "<extra></extra>"
        ),
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=13,
        ),
        title_font=dict(
            color="#101C34",
            size=22,
        ),
        height=max(450, len(ordenados) * 45 + 160),
        margin=dict(
            t=90,
            b=70,
            l=420,
            r=80,
        ),
    )

    # Acortar títulos largos solo para mostrarlos en el eje.
    titulos = (
        ordenados["oferta_titulo"]
        .fillna("Sin título")
        .astype("string")
        .map(
            lambda texto: texto
            if len(texto) <= 38
            else texto[:35] + "…"
        )
    )

    # Añadir parte del ID para distinguir títulos iguales.
    etiquetas = titulos

    figura.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=ordenados["oferta_id"].tolist(),
        tickvals=ordenados["oferta_id"].tolist(),
        ticktext=etiquetas.tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    return figura


def ranking_empresas_por_ofertas(datos):
    """Graficar empresas registradas por cantidad de ofertas."""
    ordenados = datos.sort_values(
        by=["cantidad_ofertas", "empresa_id"],
        ascending=[True, True],
    ).copy()

    figura = px.bar(
        ordenados,
        x="cantidad_ofertas",
        y="empresa_id",
        orientation="h",
        text="cantidad_ofertas",
        custom_data=[
            "empresa_nombre",
            "empresa_id",
        ],
        labels={
            "cantidad_ofertas": "Ofertas creadas en el período",
            "empresa_id": "Empresa",
        },
        title="Empresas con más ofertas del período",
    )

    figura.update_traces(
        marker_color="#087CFA",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Empresa: %{customdata[0]}<br>"
            "ID: %{customdata[1]}<br>"
            "Ofertas del período: %{x}"
            "<extra></extra>"
        ),
    )

    nombres = (
        ordenados["empresa_nombre"]
        .fillna("Sin nombre informado")
        .astype("string")
        .map(
            lambda nombre: nombre
            if len(nombre) <= 45
            else nombre[:42] + "…"
        )
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=13,
        ),
        title_font=dict(color="#101C34", size=22),
        height=max(450, len(ordenados) * 45 + 160),
        margin=dict(t=90, b=70, l=350, r=80),
    )

    figura.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=ordenados["empresa_id"].tolist(),
        tickvals=ordenados["empresa_id"].tolist(),
        ticktext=nombres.tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    figura.update_xaxes(
        rangemode="tozero",
        dtick=1,
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    return figura


def ranking_requisitos(datos):
    """Graficar ofertas únicas que incluyen cada requisito."""
    ordenados = datos.sort_values(
        by=["cantidad_ofertas", "req_id"],
        ascending=[True, True],
    ).copy()

    figura = px.bar(
        ordenados,
        x="cantidad_ofertas",
        y="req_id",
        orientation="h",
        text="cantidad_ofertas",
        custom_data=[
            "requisito_texto",
            "requisito_tipo",
            "req_id",
        ],
        labels={
            "cantidad_ofertas": "Ofertas con el requisito",
            "req_id": "Requisito registrado",
        },
        title="Requisitos más frecuentes en las ofertas",
    )

    figura.update_traces(
        marker_color="#087CFA",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Requisito: %{customdata[0]}<br>"
            "Tipo: %{customdata[1]}<br>"
            "ID: %{customdata[2]}<br>"
            "Ofertas: %{x}"
            "<extra></extra>"
        ),
    )

    etiquetas = (
        ordenados["requisito_texto"]
        .fillna("Sin texto informado")
        .astype("string")
        .map(
            lambda texto: texto
            if len(texto) <= 45
            else texto[:42] + "…"
        )
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=13,
        ),
        title_font=dict(color="#101C34", size=22),
        height=max(450, len(ordenados) * 35 + 160),
        margin=dict(t=90, b=70, l=330, r=80),
    )

    figura.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=ordenados["req_id"].tolist(),
        tickvals=ordenados["req_id"].tolist(),
        ticktext=etiquetas.tolist(),
        showgrid=False,
        title_font_color="#101C34",
    )

    figura.update_xaxes(
        rangemode="tozero",
        gridcolor="#E6EEFA",
        title_font_color="#101C34",
    )

    return figura


def cobertura_requisitos(resumen):
    """Mostrar la cobertura de requisitos en las ofertas seleccionadas."""
    etiquetas = [
        "Con requisitos vinculados",
        "Sin requisitos vinculados",
    ]

    cantidades = [
        resumen["ofertas_con_requisitos_vinculados"],
        resumen["ofertas_sin_requisitos_vinculados"],
    ]

    figura = px.pie(
        names=etiquetas,
        values=cantidades,
        hole=0.65,
        color=etiquetas,
        color_discrete_map={
            "Con requisitos vinculados": "#087CFA",
            "Sin requisitos vinculados": "#D6E4FF",
        },
        title="Cobertura de requisitos vinculados",
    )

    figura.update_traces(
        textinfo="percent",
        textposition="outside",
        hovertemplate=(
            "%{label}<br>"
            "Ofertas: %{value}<br>"
            "Porcentaje: %{percent}"
            "<extra></extra>"
        ),
        marker=dict(line=dict(color="#FFFFFF", width=3)),
        sort=False,
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        height=450,
        legend=dict(
            orientation="h",
            y=-0.15,
            x=0.5,
            xanchor="center",
        ),
        margin=dict(t=90, b=90, l=60, r=60),
    )

    figura.add_annotation(
        text=f"{resumen['total_ofertas']:,}<br>ofertas",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=22, color="#101C34"),
    )

    return figura


def cobertura_postulaciones(resumen):
    """Mostrar ofertas con y sin postulaciones de la selección."""
    etiquetas = [
        "Con postulaciones del período",
        "Sin postulaciones del período",
    ]

    cantidades = [
        resumen["ofertas_con_postulaciones"],
        resumen["ofertas_sin_postulaciones"],
    ]

    figura = px.pie(
        names=etiquetas,
        values=cantidades,
        hole=0.65,
        color=etiquetas,
        color_discrete_map={
            "Con postulaciones del período": "#087CFA",
            "Sin postulaciones del período": "#D6E4FF",
        },
        title="Cobertura de postulaciones del período",
    )

    figura.update_traces(
        textinfo="percent",
        textposition="outside",
        hovertemplate=(
            "%{label}<br>"
            "Ofertas: %{value}<br>"
            "Porcentaje: %{percent}"
            "<extra></extra>"
        ),
        marker=dict(line=dict(color="#FFFFFF", width=3)),
        sort=False,
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(color="#101C34", size=22),
        height=450,
        legend=dict(
            orientation="h",
            y=-0.15,
            x=0.5,
            xanchor="center",
        ),
        margin=dict(t=90, b=90, l=60, r=60),
    )

    figura.add_annotation(
        text=f"{resumen['total_ofertas']:,}<br>ofertas",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=22, color="#101C34"),
    )

    return figura


def cobertura_postulaciones(resumen):
    """Mostrar ofertas con al menos una postulación del período."""
    etiquetas = [
        "Con al menos una postulación",
        "Sin postulaciones registradas",
    ]

    cantidades = [
        resumen["ofertas_con_postulaciones"],
        resumen["ofertas_sin_postulaciones"],
    ]

    figura = px.pie(
        names=etiquetas,
        values=cantidades,
        hole=0.65,
        color=etiquetas,
        color_discrete_map={
            "Con al menos una postulación": "#087CFA",
            "Sin postulaciones registradas": "#D6E4FF",
        },
        title="Ofertas con al menos una postulación registrada",
    )

    figura.update_traces(
        texttemplate="%{value} ofertas<br>%{percent}",
        textposition="outside",
        hovertemplate=(
            "%{label}<br>"
            "Ofertas: %{value}<br>"
            "Porcentaje: %{percent}"
            "<extra></extra>"
        ),
        marker=dict(
            line=dict(color="#FFFFFF", width=3)
        ),
        sort=False,
    )

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=14,
        ),
        title_font=dict(
            color="#101C34",
            size=20,
        ),
        height=650,
        legend=dict(
            orientation="h",
            y=-0.18,
            yanchor="top",
            x=0.5,
            xanchor="center",
        ),
        margin=dict(
            t=110,
            b=200,
            l=90,
            r=90,
        ),
    )

    figura.add_annotation(
        text=f"{resumen['total_ofertas']:,}<br>ofertas",
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(
            size=22,
            color="#101C34",
        ),
    )

    figura.add_annotation(
        text=(
            "Ofertas y postulaciones creadas dentro del período.<br>"
            "No incluye candidaturas recibidas fuera de la plataforma."
        ),
        x=0.5,
        y=-0.40,
        xref="paper",
        yref="paper",
        xanchor="center",
        yanchor="top",
        showarrow=False,
        font=dict(
            size=12,
            color="#536487",
        ),
        align="center",
    )

    return figura


def categorias_por_modalidad(datos):
    """Mostrar categorías y modalidades en un mapa de calor."""
    matriz = datos.pivot(
        index="categoria_nombre",
        columns="modalidad",
        values="cantidad_ofertas",
    ).fillna(0).astype(int)

    orden_filas = matriz.sum(axis=1).sort_values(
        ascending=False
    ).index

    orden_columnas = [
        modalidad
        for modalidad in [
            "Presencial", "Híbrido", "Remoto", "Sin especificar"
        ]
        if modalidad in matriz.columns
    ]

    otras = [
        columna
        for columna in matriz.columns
        if columna not in orden_columnas
    ]

    matriz = matriz.loc[
        orden_filas, orden_columnas + otras
    ]

    figura = px.imshow(
        matriz,
        text_auto=True,
        aspect="auto",
        color_continuous_scale=[
            "#F2F6FF",
            "#19B9EC",
            "#087CFA",
            "#0047C7",
        ],
        labels={
            "x": "Modalidad",
            "y": "Categoría profesional",
            "color": "Ofertas",
        },
        title="Categorías profesionales por modalidad",
    )

    figura.update_traces(
        hovertemplate=(
            "Categoría: %{y}<br>"
            "Modalidad: %{x}<br>"
            "Ofertas: %{z}"
            "<extra></extra>"
        )
    )

    figura.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial, sans-serif",
            color="#536487",
            size=13,
        ),
        title_font=dict(color="#101C34", size=22),
        height=max(450, len(matriz) * 32 + 170),
        margin=dict(t=100, b=70, l=350, r=90),
    )

    figura.update_xaxes(side="bottom")

    return figura