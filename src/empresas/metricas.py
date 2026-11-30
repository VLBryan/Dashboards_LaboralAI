import pandas as pd

def resumen_general(tablas):
    """Calcular indicadores generales sin aplicar filtros."""
    ofertas = tablas["ofertas"]
    postulaciones = tablas["postulaciones"]

    return {
        "empresas_registradas": len(tablas["empresas"]),
        "organizaciones_registradas": len(tablas["organizaciones"]),
        "ofertas": len(ofertas),
        "ofertas_abiertas": int(ofertas["status"].eq("OPEN").sum()),
        "postulaciones_registradas": len(postulaciones),
        "postulaciones_asociadas": int(
            postulaciones["vinculo_oferta"].eq("both").sum()
        ),
        "postulaciones_sin_oferta": int(
            postulaciones["vinculo_oferta"].eq("left_only").sum()
        ),
        "ofertas_con_postulaciones": int(
            ofertas["cantidad_postulaciones"].gt(0).sum()
        ),
        "ofertas_sin_postulaciones": int(
            ofertas["cantidad_postulaciones"].eq(0).sum()
        ),
    }



def ofertas_por_estado(ofertas):
    """Contar ofertas por estado e incluir su porcentaje."""
    estados = (
        ofertas["status"]
        .astype("string")
        .str.strip()
        .replace("", "Sin estado")
        .fillna("Sin estado")
    )

    resultado = (
        estados.value_counts()
        .rename_axis("estado")
        .reset_index(name="cantidad_ofertas")
    )

    total = len(ofertas)

    resultado["porcentaje"] = (
        resultado["cantidad_ofertas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def ofertas_por_modalidad(ofertas):
    """Contar ofertas por modalidad e incluir su porcentaje."""
    modalidades = (
        ofertas["modality"]
        .astype("string")
        .str.strip()
        .replace("", "Sin especificar")
        .fillna("Sin especificar")
    )

    resultado = (
        modalidades.value_counts()
        .rename_axis("modalidad")
        .reset_index(name="cantidad_ofertas")
    )

    total = len(ofertas)

    resultado["porcentaje"] = (
        resultado["cantidad_ofertas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado



def ofertas_por_modalidad(ofertas):
    """Contar ofertas por modalidad normalizando sus etiquetas."""
    modalidades = (
        ofertas["modality"]
        .astype("string")
        .str.strip()
        .str.lower()
        .replace("", "Sin especificar")
        .fillna("Sin especificar")
        .replace({
            "presencial": "Presencial",
            "hibrido": "Híbrido",
            "híbrido": "Híbrido",
            "remoto": "Remoto",
        })
    )

    resultado = (
        modalidades.value_counts()
        .rename_axis("modalidad")
        .reset_index(name="cantidad_ofertas")
    )

    total = len(ofertas)

    resultado["porcentaje"] = (
        resultado["cantidad_ofertas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def ofertas_por_nivel(ofertas):
    """Contar ofertas por nivel laboral unificado."""
    niveles = (
        ofertas["nivel_laboral_nombre"]
        .astype("string")
        .str.strip()
        .replace("", "Sin nivel reconocido")
        .fillna("Sin nivel reconocido")
    )

    resultado = (
        niveles.value_counts()
        .rename_axis("nivel_laboral")
        .reset_index(name="cantidad_ofertas")
    )

    total = len(ofertas)

    resultado["porcentaje"] = (
        resultado["cantidad_ofertas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def ofertas_por_mes(ofertas):
    """Contar ofertas por mes de creación en horario de Lima."""
    fechas = ofertas["createdAt"].dt.tz_convert("America/Lima")

    meses = (
        fechas.dropna()
        .dt.strftime("%Y-%m")
        .value_counts()
        .sort_index()
    )

    if meses.empty:
        return meses.rename_axis("mes").reset_index(
            name="cantidad_ofertas"
        )

    # Incluir meses intermedios sin publicaciones.
    rango = pd.period_range(
        start=meses.index.min(),
        end=meses.index.max(),
        freq="M",
    ).astype(str)

    meses = meses.reindex(rango, fill_value=0)

    return meses.rename_axis("mes").reset_index(
        name="cantidad_ofertas"
    )


def postulaciones_por_estado(postulaciones):
    """Contar postulaciones por su estado actual."""
    estados = (
        postulaciones["applicationStatus"]
        .astype("string")
        .str.strip()
        .replace("", "Sin estado")
        .fillna("Sin estado")
    )

    resultado = (
        estados.value_counts()
        .rename_axis("estado")
        .reset_index(name="cantidad_postulaciones")
    )

    total = len(postulaciones)

    resultado["porcentaje"] = (
        resultado["cantidad_postulaciones"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def postulaciones_por_mes(postulaciones):
    """Contar postulaciones por mes de creación en horario de Lima."""
    fechas = postulaciones["createdAt"].dt.tz_convert(
        "America/Lima"
    )

    meses = (
        fechas.dropna()
        .dt.strftime("%Y-%m")
        .value_counts()
        .sort_index()
    )

    if meses.empty:
        return meses.rename_axis("mes").reset_index(
            name="cantidad_postulaciones"
        )

    rango = pd.period_range(
        start=meses.index.min(),
        end=meses.index.max(),
        freq="M",
    ).astype(str)

    meses = meses.reindex(rango, fill_value=0)

    return meses.rename_axis("mes").reset_index(
        name="cantidad_postulaciones"
    )


def ranking_ofertas_postulaciones(ofertas, top=10):
    """Ordenar ofertas por su cantidad de postulaciones asociadas."""
    if not isinstance(top, int) or isinstance(top, bool) or top < 1:
        raise ValueError("top debe ser un número entero mayor que cero.")

    columnas = [
        "_id",
        "title",
        "empleador_mostrado",
        "status",
        "cantidad_postulaciones",
    ]

    resultado = ofertas[columnas].copy()

    resultado = resultado.sort_values(
        by=["cantidad_postulaciones", "_id"],
        ascending=[False, True],
    ).head(top)

    return resultado.rename(columns={
        "_id": "oferta_id",
        "title": "oferta_titulo",
        "status": "oferta_estado",
    }).reset_index(drop=True)


def cobertura_postulaciones(ofertas):
    """Medir la proporción de ofertas con postulaciones registradas."""
    total = len(ofertas)

    con_postulaciones = int(
        ofertas["cantidad_postulaciones"].gt(0).sum()
    )

    sin_postulaciones = int(
        ofertas["cantidad_postulaciones"].eq(0).sum()
    )

    total_postulaciones = int(
        ofertas["cantidad_postulaciones"].sum()
    )

    return {
        "total_ofertas": total,
        "ofertas_con_postulaciones": con_postulaciones,
        "ofertas_sin_postulaciones": sin_postulaciones,
        "porcentaje_con_postulaciones": (
            con_postulaciones / total * 100
            if total > 0
            else None
        ),
        "postulaciones_asociadas": total_postulaciones,
        "promedio_postulaciones_por_oferta": (
            total_postulaciones / total
            if total > 0
            else None
        ),
    }


def ofertas_por_categoria(ofertas_categorias):
    """Contar ofertas únicas por categoría con referencia válida."""
    vinculadas = ofertas_categorias.loc[
        ofertas_categorias["vinculo_categoria"].eq("both")
    ]

    resultado = (
        vinculadas.groupby(
            ["categoria_id", "categoria_nombre"],
            dropna=False,
        )["oferta_id"]
        .nunique()
        .reset_index(name="cantidad_ofertas")
    )

    return resultado.sort_values(
        by=["cantidad_ofertas", "categoria_id"],
        ascending=[False, True],
    ).reset_index(drop=True)


def ofertas_por_region(ofertas):
    """Contar ofertas por departamento geográfico informado."""
    regiones = (
        ofertas["geographicDepartment"]
        .astype("string")
        .str.strip()
        .replace("", "Sin ubicación informada")
        .fillna("Sin ubicación informada")
    )

    resultado = (
        regiones.value_counts()
        .rename_axis("region")
        .reset_index(name="cantidad_ofertas")
    )

    total = len(ofertas)

    resultado["porcentaje"] = (
        resultado["cantidad_ofertas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def ofertas_por_origen(ofertas):
    """Contar ofertas según el origen informado."""
    origenes = (
        ofertas["origen_oferta"]
        .astype("string")
        .fillna("Sin especificar")
    )

    resultado = (
        origenes.value_counts()
        .rename_axis("origen")
        .reset_index(name="cantidad_ofertas")
    )

    total = len(ofertas)

    resultado["porcentaje"] = (
        resultado["cantidad_ofertas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def cobertura_postulaciones_por_origen(ofertas):
    """Comparar postulaciones registradas por origen de oferta."""
    datos = ofertas[
        ["_id", "origen_oferta", "cantidad_postulaciones"]
    ].copy()

    datos["origen_oferta"] = (
        datos["origen_oferta"]
        .astype("string")
        .fillna("Sin especificar")
    )

    datos["tiene_postulaciones"] = (
        datos["cantidad_postulaciones"].gt(0)
    )

    resultado = (
        datos.groupby("origen_oferta")
        .agg(
            cantidad_ofertas=("_id", "size"),
            ofertas_con_postulaciones=(
                "tiene_postulaciones", "sum"
            ),
            postulaciones_asociadas=(
                "cantidad_postulaciones", "sum"
            ),
        )
        .reset_index()
        .rename(columns={"origen_oferta": "origen"})
    )

    resultado["porcentaje_con_postulaciones"] = (
        resultado["ofertas_con_postulaciones"]
        .div(resultado["cantidad_ofertas"])
        .mul(100)
    )

    resultado["promedio_postulaciones_por_oferta"] = (
        resultado["postulaciones_asociadas"]
        .div(resultado["cantidad_ofertas"])
    )

    return resultado


def ranking_empresas_por_ofertas(ofertas, top=10):
    """Ordenar empresas registradas por sus ofertas vinculadas."""
    if not isinstance(top, int) or isinstance(top, bool) or top < 1:
        raise ValueError("top debe ser un entero mayor que cero.")

    vinculadas = ofertas.loc[
        ofertas["vinculo_empresa"].eq("both")
    ].copy()

    resultado = (
        vinculadas.groupby(
            ["empresa_id", "empresa_nombre"],
            dropna=False,
        )
        .agg(
            cantidad_ofertas=("_id", "nunique"),
            postulaciones_asociadas=(
                "cantidad_postulaciones", "sum"
            ),
        )
        .reset_index()
    )

    return (
        resultado.sort_values(
            by=["cantidad_ofertas", "empresa_id"],
            ascending=[False, True],
        )
        .head(top)
        .reset_index(drop=True)
    )


def cobertura_empresas_con_ofertas(empresas, ofertas):
    """Medir empresas registradas con al menos una oferta vinculada."""
    ids_empresas = empresas["_id"].dropna().unique()

    ids_con_ofertas = (
        ofertas.loc[
            ofertas["vinculo_empresa"].eq("both"),
            "empresa_id",
        ]
        .dropna()
        .unique()
    )

    total = len(ids_empresas)

    con_ofertas = int(
        pd.Series(ids_empresas).isin(ids_con_ofertas).sum()
    )

    return {
        "empresas_registradas": total,
        "empresas_con_ofertas": con_ofertas,
        "empresas_sin_ofertas": total - con_ofertas,
        "porcentaje_con_ofertas": (
            con_ofertas / total * 100
            if total > 0
            else None
        ),
    }


def ranking_requisitos(ofertas_requisitos, top=20):
    """Contar ofertas únicas por requisito identificado."""
    if not isinstance(top, int) or isinstance(top, bool) or top < 1:
        raise ValueError("top debe ser un entero mayor que cero.")

    validas = ofertas_requisitos.loc[
        ofertas_requisitos["vinculo_requisito"].eq("both")
        & ofertas_requisitos["vinculo_oferta"].eq("both")
    ].copy()

    resultado = (
        validas.groupby(
            ["req_id", "requisito_texto", "requisito_tipo"],
            dropna=False,
        )["oferta_id"]
        .nunique()
        .reset_index(name="cantidad_ofertas")
    )

    return (
        resultado.sort_values(
            by=["cantidad_ofertas", "req_id"],
            ascending=[False, True],
        )
        .head(top)
        .reset_index(drop=True)
    )


def cobertura_requisitos(ofertas, ofertas_requisitos):
    """Medir ofertas con al menos un requisito vinculado válido."""
    validas = ofertas_requisitos.loc[
        ofertas_requisitos["vinculo_requisito"].eq("both")
        & ofertas_requisitos["vinculo_oferta"].eq("both")
    ]

    ids_con_requisitos = validas["oferta_id"].dropna().unique()

    total = len(ofertas)

    con_requisitos = int(
        ofertas["_id"].isin(ids_con_requisitos).sum()
    )

    return {
        "total_ofertas": total,
        "ofertas_con_requisitos_vinculados": con_requisitos,
        "ofertas_sin_requisitos_vinculados": total - con_requisitos,
        "porcentaje_con_requisitos_vinculados": (
            con_requisitos / total * 100
            if total > 0
            else None
        ),
    }


def resumen_por_organizacion(tablas):
    """Contar registros vinculados sin multiplicar organizaciones."""
    resultado = tablas["organizaciones"][
        ["_id", "organizacion_nombre"]
    ].copy()

    fuentes = [
        (
            "usuarios_organizaciones",
            "usuarios_administrativos",
        ),
        (
            "miembros_organizaciones",
            "registros_membresia",
        ),
        (
            "talentos_organizaciones",
            "registros_talento",
        ),
    ]

    for nombre_tabla, nombre_conteo in fuentes:
        fuente = tablas[nombre_tabla]

        vinculados = fuente.loc[
            fuente["vinculo_organizacion"].eq("both")
        ]

        conteos = (
            vinculados.groupby("organizacion_id")["_id"]
            .nunique()
            .reset_index(name=nombre_conteo)
        )

        resultado = resultado.merge(
            conteos,
            left_on="_id",
            right_on="organizacion_id",
            how="left",
            validate="one_to_one",
        ).drop(columns=["organizacion_id"])

        resultado[nombre_conteo] = (
            resultado[nombre_conteo]
            .fillna(0)
            .astype("int64")
        )

    return resultado.rename(
        columns={"_id": "organizacion_id"}
    )


def transacciones_por_organizacion(transacciones):
    """Contar transacciones vinculadas por organización y tipo."""
    vinculadas = transacciones.loc[
        transacciones["vinculo_organizacion"].eq("both")
    ].copy()

    vinculadas["tipo_movimiento"] = (
        vinculadas["type"]
        .astype("string")
        .str.strip()
        .replace("", "Sin tipo")
        .fillna("Sin tipo")
    )

    resultado = (
        vinculadas.groupby(
            [
                "organizacion_id",
                "organizacion_nombre",
                "tipo_movimiento",
            ],
            dropna=False,
        )["_id"]
        .nunique()
        .reset_index(name="cantidad_transacciones")
    )

    return resultado.sort_values(
        by=["organizacion_id", "tipo_movimiento"]
    ).reset_index(drop=True)


def transacciones_por_herramienta(transacciones):
    """Contar movimientos registrados por herramienta y tipo."""
    datos = transacciones.copy()

    for campo in ["tool", "type"]:
        datos[campo] = (
            datos[campo]
            .astype("string")
            .str.strip()
            .replace("", "Sin especificar")
            .fillna("Sin especificar")
        )

    resultado = (
        datos.groupby(["tool", "type"], dropna=False)["_id"]
        .nunique()
        .reset_index(name="cantidad_transacciones")
        .rename(columns={
            "tool": "herramienta",
            "type": "tipo_movimiento",
        })
    )

    return resultado.sort_values(
        by=["cantidad_transacciones", "herramienta", "tipo_movimiento"],
        ascending=[False, True, True],
    ).reset_index(drop=True)


def retos_por_estado(retos):
    """Contar retos por estado, conservando todos los registros."""
    estados = (
        retos["status"]
        .astype("string")
        .str.strip()
        .replace("", "Sin estado")
        .fillna("Sin estado")
    )

    resultado = (
        estados.value_counts()
        .rename_axis("estado")
        .reset_index(name="cantidad_retos")
    )

    total = len(retos)

    resultado["porcentaje"] = (
        resultado["cantidad_retos"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def preguntas_por_tipo(preguntas):
    """Contar preguntas de selección por tipo registrado."""
    tipos = (
        preguntas["type"]
        .astype("string")
        .str.strip()
        .replace("", "Sin tipo")
        .fillna("Sin tipo")
    )

    resultado = (
        tipos.value_counts()
        .rename_axis("tipo_pregunta")
        .reset_index(name="cantidad_preguntas")
    )

    total = len(preguntas)

    resultado["porcentaje"] = (
        resultado["cantidad_preguntas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def resumen_invitaciones(invitaciones):
    """Resumir uso informado y fechas de respuesta por separado."""
    total = len(invitaciones)

    utilizadas = int(
        invitaciones["used"].eq(True).fillna(False).sum()
    )

    no_utilizadas = int(
        invitaciones["used"].eq(False).fillna(False).sum()
    )

    con_fecha_respuesta = int(
        invitaciones["respondedAt"].notna().sum()
    )

    return {
        "invitaciones": total,
        "marcadas_utilizadas": utilizadas,
        "marcadas_no_utilizadas": no_utilizadas,
        "uso_sin_clasificar": total - utilizadas - no_utilizadas,
        "con_fecha_respuesta": con_fecha_respuesta,
        "sin_fecha_respuesta": total - con_fecha_respuesta,
        "porcentaje_con_fecha_respuesta": (
            con_fecha_respuesta / total * 100
            if total > 0
            else None
        ),
    }


def resumen_calidad_referencias(tablas):
    """Resumir coincidencias de los principales cruces."""
    cruces = [
        ("ofertas", "vinculo_empresa"),
        ("postulaciones", "vinculo_oferta"),
        ("postulaciones", "vinculo_solicitante"),
        ("membresias_empresas", "vinculo_empresa"),
        ("usuarios_organizaciones", "vinculo_organizacion"),
        ("miembros_organizaciones", "vinculo_organizacion"),
        ("talentos_organizaciones", "vinculo_organizacion"),
        ("creditos_organizaciones", "vinculo_organizacion"),
        ("transacciones_organizaciones", "vinculo_organizacion"),
        ("transacciones_organizaciones", "vinculo_talento"),
        ("auditoria_organizaciones", "vinculo_organizacion"),
        ("retos", "vinculo_empresa"),
        ("preguntas_seleccion", "vinculo_empresa"),
        ("invitaciones_seleccion", "vinculo_postulacion"),
        ("invitaciones_seleccion", "vinculo_oferta"),
        ("ofertas_requisitos", "vinculo_requisito"),
        ("ofertas_requisitos", "vinculo_oferta"),
        ("ofertas_categorias", "vinculo_categoria"),
    ]

    filas = []

    for nombre_tabla, columna in cruces:
        tabla = tablas[nombre_tabla]

        filas.append({
            "tabla": nombre_tabla,
            "cruce": columna,
            "registros": len(tabla),
            "con_coincidencia": int(
                tabla[columna].eq("both").sum()
            ),
            "sin_coincidencia": int(
                tabla[columna].eq("left_only").sum()
            ),
        })

    return pd.DataFrame(filas)


def empresas_por_verificacion(empresas):
    """Contar empresas según su estado de verificación."""
    estados = (
        empresas["verificationStatus"]
        .astype("string")
        .str.strip()
        .replace("", "Sin estado informado")
        .fillna("Sin estado informado")
    )

    resultado = (
        estados.value_counts()
        .rename_axis("estado_verificacion")
        .reset_index(name="cantidad_empresas")
    )

    total = len(empresas)

    resultado["porcentaje"] = (
        resultado["cantidad_empresas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def empresas_por_actividad(empresas):
    """Contar empresas según el valor informado en isActive."""
    estados = pd.Series(
        "Sin clasificar",
        index=empresas.index,
        dtype="string",
    )

    estados.loc[empresas["isActive"].isna()] = "Sin dato"

    estados.loc[
        empresas["isActive"].eq(True).fillna(False)
    ] = "Activa"

    estados.loc[
        empresas["isActive"].eq(False).fillna(False)
    ] = "Inactiva"

    resultado = (
        estados.value_counts()
        .rename_axis("estado_actividad")
        .reset_index(name="cantidad_empresas")
    )

    total = len(empresas)

    resultado["porcentaje"] = (
        resultado["cantidad_empresas"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def empresas_por_rubro(empresas):
    """Contar empresas únicas por rubro informado."""
    datos = empresas[["_id", "rubros"]].copy()

    datos = datos.explode("rubros")

    datos["rubro"] = (
        datos["rubros"]
        .astype("string")
        .str.strip()
        .replace("", "Sin rubro informado")
        .fillna("Sin rubro informado")
    )

    resultado = (
        datos.groupby("rubro")["_id"]
        .nunique()
        .reset_index(name="cantidad_empresas")
    )

    return resultado.sort_values(
        by=["cantidad_empresas", "rubro"],
        ascending=[False, True],
    ).reset_index(drop=True)


def membresias_empresas_por_estado(membresias):
    """Contar registros de membresía por su estado."""
    estados = (
        membresias["status"]
        .astype("string")
        .str.strip()
        .replace("", "Sin estado")
        .fillna("Sin estado")
    )

    resultado = (
        estados.value_counts()
        .rename_axis("estado_membresia")
        .reset_index(name="cantidad_membresias")
    )

    total = len(membresias)

    resultado["porcentaje"] = (
        resultado["cantidad_membresias"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def catalogo_por_validacion(catalogo):
    """Contar registros del catálogo por estado de validación."""
    estados = (
        catalogo["validationStatus"]
        .astype("string")
        .str.strip()
        .replace("", "Sin estado")
        .fillna("Sin estado")
    )

    resultado = (
        estados.value_counts()
        .rename_axis("estado_validacion")
        .reset_index(name="cantidad_empleadores")
    )

    total = len(catalogo)

    resultado["porcentaje"] = (
        resultado["cantidad_empleadores"].div(total).mul(100)
        if total > 0
        else 0.0
    )

    return resultado


def calcular_metricas(tablas):
    """Reunir los indicadores del dashboard de empresas."""
    ofertas = tablas["ofertas"]
    postulaciones = tablas["postulaciones"]
    empresas = tablas["empresas"]

    return {
        "resumen_general": resumen_general(tablas),
        "ofertas_por_estado": ofertas_por_estado(ofertas),
        "ofertas_por_modalidad": ofertas_por_modalidad(ofertas),
        "ofertas_por_nivel": ofertas_por_nivel(ofertas),
        "ofertas_por_mes": ofertas_por_mes(ofertas),
        "ofertas_por_region": ofertas_por_region(ofertas),
        "ofertas_por_origen": ofertas_por_origen(ofertas),
        "ofertas_por_categoria": ofertas_por_categoria(
            tablas["ofertas_categorias"]
        ),
        "postulaciones_por_estado": postulaciones_por_estado(
            postulaciones
        ),
        "postulaciones_por_mes": postulaciones_por_mes(
            postulaciones
        ),
        "ranking_ofertas": ranking_ofertas_postulaciones(ofertas),
        "cobertura_postulaciones": cobertura_postulaciones(ofertas),
        "cobertura_por_origen": cobertura_postulaciones_por_origen(
            ofertas
        ),
        "ranking_empresas": ranking_empresas_por_ofertas(ofertas),
        "cobertura_empresas": cobertura_empresas_con_ofertas(
            empresas, ofertas
        ),
        "ranking_requisitos": ranking_requisitos(
            tablas["ofertas_requisitos"]
        ),
        "cobertura_requisitos": cobertura_requisitos(
            ofertas, tablas["ofertas_requisitos"]
        ),
        "resumen_organizaciones": resumen_por_organizacion(tablas),
        "transacciones_por_organizacion": (
            transacciones_por_organizacion(
                tablas["transacciones_organizaciones"]
            )
        ),
        "transacciones_por_herramienta": (
            transacciones_por_herramienta(
                tablas["transacciones_organizaciones"]
            )
        ),
        "retos_por_estado": retos_por_estado(tablas["retos"]),
        "preguntas_por_tipo": preguntas_por_tipo(
            tablas["preguntas_seleccion"]
        ),
        "resumen_invitaciones": resumen_invitaciones(
            tablas["invitaciones_seleccion"]
        ),
        "calidad_referencias": resumen_calidad_referencias(tablas),
        "empresas_por_verificacion": empresas_por_verificacion(
            empresas
        ),
        "empresas_por_actividad": empresas_por_actividad(empresas),
        "empresas_por_rubro": empresas_por_rubro(empresas),
        "membresias_por_estado": membresias_empresas_por_estado(
            tablas["membresias_empresas"]
        ),
        "catalogo_por_validacion": catalogo_por_validacion(
            tablas["catalogo_empresas"]
        ),
    }


def validar_metricas(tablas, resultados):
    """Comparar los totales de las métricas con sus fuentes."""
    controles = []

    def comprobar(nombre, obtenido, esperado):
        controles.append({
            "control": nombre,
            "obtenido": int(obtenido),
            "esperado": int(esperado),
            "resultado": "OK" if obtenido == esperado else "REVISAR",
        })

    total_ofertas = len(tablas["ofertas"])
    total_postulaciones = len(tablas["postulaciones"])
    total_empresas = len(tablas["empresas"])

    for nombre in [
        "ofertas_por_estado",
        "ofertas_por_modalidad",
        "ofertas_por_nivel",
        "ofertas_por_region",
        "ofertas_por_origen",
    ]:
        comprobar(
            nombre,
            resultados[nombre]["cantidad_ofertas"].sum(),
            total_ofertas,
        )

    comprobar(
        "Ofertas mensuales más registros sin fecha",
        resultados["ofertas_por_mes"]["cantidad_ofertas"].sum()
        + tablas["ofertas"]["createdAt"].isna().sum(),
        total_ofertas,
    )

    comprobar(
        "Postulaciones por estado",
        resultados["postulaciones_por_estado"][
            "cantidad_postulaciones"
        ].sum(),
        total_postulaciones,
    )

    comprobar(
        "Postulaciones mensuales más registros sin fecha",
        resultados["postulaciones_por_mes"][
            "cantidad_postulaciones"
        ].sum()
        + tablas["postulaciones"]["createdAt"].isna().sum(),
        total_postulaciones,
    )

    for nombre in [
        "empresas_por_verificacion",
        "empresas_por_actividad",
    ]:
        comprobar(
            nombre,
            resultados[nombre]["cantidad_empresas"].sum(),
            total_empresas,
        )

    comprobar(
        "Postulaciones asociadas por origen",
        resultados["cobertura_por_origen"][
            "postulaciones_asociadas"
        ].sum(),
        tablas["postulaciones"]["vinculo_oferta"].eq("both").sum(),
    )

    comprobar(
        "Organizaciones conservadas en resumen",
        len(resultados["resumen_organizaciones"]),
        len(tablas["organizaciones"]),
    )

    comprobar(
        "Transacciones por herramienta",
        resultados["transacciones_por_herramienta"][
            "cantidad_transacciones"
        ].sum(),
        len(tablas["transacciones_organizaciones"]),
    )

    comprobar(
        "Retos por estado",
        resultados["retos_por_estado"]["cantidad_retos"].sum(),
        len(tablas["retos"]),
    )

    comprobar(
        "Preguntas por tipo",
        resultados["preguntas_por_tipo"][
            "cantidad_preguntas"
        ].sum(),
        len(tablas["preguntas_seleccion"]),
    )

    comprobar(
        "Membresías por estado",
        resultados["membresias_por_estado"][
            "cantidad_membresias"
        ].sum(),
        len(tablas["membresias_empresas"]),
    )

    comprobar(
        "Catálogo por validación",
        resultados["catalogo_por_validacion"][
            "cantidad_empleadores"
        ].sum(),
        len(tablas["catalogo_empresas"]),
    )

    return pd.DataFrame(controles)


def categorias_por_modalidad(ofertas, ofertas_categorias):
    """Contar ofertas únicas por categoría y modalidad."""
    categorias = ofertas_categorias.loc[
        ofertas_categorias["vinculo_categoria"].eq("both"),
        ["oferta_id", "categoria_id", "categoria_nombre"],
    ].copy()

    detalle = ofertas[["_id", "modality"]].copy()

    detalle["modalidad"] = (
        detalle["modality"]
        .astype("string")
        .str.strip()
        .str.lower()
        .replace("", "Sin especificar")
        .fillna("Sin especificar")
        .replace({
            "presencial": "Presencial",
            "hibrido": "Híbrido",
            "híbrido": "Híbrido",
            "remoto": "Remoto",
        })
    )

    cruces = categorias.merge(
        detalle[["_id", "modalidad"]],
        left_on="oferta_id",
        right_on="_id",
        how="inner",
        validate="many_to_one",
    )

    return (
        cruces.groupby(
            ["categoria_id", "categoria_nombre", "modalidad"],
            dropna=False,
        )["oferta_id"]
        .nunique()
        .reset_index(name="cantidad_ofertas")
    )

def resumen_vacantes(ofertas):
    """Sumar solo vacantes declaradas válidas, sin inventar las ausentes."""
    originales = ofertas["vacancies"]
    numericas = pd.to_numeric(originales, errors="coerce")
    booleanos = originales.map(lambda valor: isinstance(valor, bool))
    validas = (numericas.notna() & numericas.ge(0)
               & numericas.mod(1).eq(0) & ~booleanos)
    informadas = int(validas.sum())
    total = len(ofertas)
    return {
        "total_ofertas": total,
        "ofertas_con_vacantes_validas": informadas,
        "ofertas_sin_dato": int(originales.isna().sum()),
        "ofertas_con_dato_invalido": int((originales.notna() & ~validas).sum()),
        "vacantes_declaradas": int(numericas.loc[validas].sum()) if informadas else None,
        "porcentaje_cobertura": informadas / total * 100 if total else None,
    }
