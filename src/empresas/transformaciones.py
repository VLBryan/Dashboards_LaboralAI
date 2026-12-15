"""Limpieza, cruces y filtros de Empresas. Sin consultas a MongoDB."""

import pandas as pd


def limpiar_empresas(df):
    """Preparar la tabla de empresas sin modificar MongoDB."""
    empresas = df.copy()

    # Unificar identificadores como texto, conservando los nulos.
    empresas["_id"] = empresas["_id"].astype("string").str.strip()

    # Limpiar espacios y convertir textos vacíos en valores ausentes.
    columnas_texto = [
        "businessName", "name", "country", "region", "city",
        "employeeCount", "companyType", "verificationStatus",
    ]

    for columna in columnas_texto:
        empresas[columna] = (
            empresas[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Priorizar la razón social; usar name cuando no esté informada.
    empresas["empresa_nombre"] = (
        empresas["businessName"]
        .fillna(empresas["name"])
        .fillna("Sin nombre informado")
    )

    # industry puede contener texto, una lista o un valor ausente.
    def normalizar_rubros(valor):
        elementos = valor if isinstance(valor, list) else [valor]
        rubros = []

        for elemento in elementos:
            if isinstance(elemento, str):
                texto = elemento.strip()
                if texto and texto not in rubros:
                    rubros.append(texto)

        return rubros

    empresas["rubros"] = empresas["industry"].apply(normalizar_rubros)

    # Mantener fechas con zona horaria UTC.
    for columna in ["createdAt", "updatedAt"]:
        empresas[columna] = pd.to_datetime(
            empresas[columna],
            errors="coerce",
            utc=True,
        )

    return empresas


def limpiar_organizaciones(df):
    """Preparar organizaciones conservando todas sus filas."""
    organizaciones = df.copy()

    organizaciones["_id"] = (
        organizaciones["_id"].astype("string").str.strip()
    )

    columnas_texto = [
        "businessName", "name", "cohortName",
        "country", "region", "city", "industry",
        "employeeCount", "type", "status",
        "verificationStatus",
    ]

    for columna in columnas_texto:
        organizaciones[columna] = (
            organizaciones[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    organizaciones["organizacion_nombre"] = (
        organizaciones["businessName"]
        .fillna(organizaciones["name"])
        .fillna("Sin nombre informado")
    )

    for columna in ["createdAt", "updatedAt"]:
        organizaciones[columna] = pd.to_datetime(
            organizaciones[columna],
            errors="coerce",
            utc=True,
        )

    return organizaciones


def cruzar_usuarios_organizaciones(usuarios, organizaciones):
    """Vincular cada usuario con su organización, si existe."""
    usuarios = usuarios.copy()

    for columna in ["_id", "organizationId"]:
        usuarios[columna] = (
            usuarios[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["createdAt", "updatedAt", "lastAccessAt"]:
        usuarios[columna] = pd.to_datetime(
            usuarios[columna],
            errors="coerce",
            utc=True,
        )

    referencia = organizaciones[
        ["_id", "organizacion_nombre"]
    ].rename(columns={"_id": "organizacion_id"})

    # Evitar coincidencias entre identificadores nulos.
    referencia = referencia.dropna(subset=["organizacion_id"])

    return usuarios.merge(
        referencia,
        left_on="organizationId",
        right_on="organizacion_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_organizacion",
    )


def cruzar_miembros_organizaciones(miembros, organizaciones):
    """Vincular cada membresía con su organización."""
    miembros = miembros.copy()

    for columna in ["_id", "organizationId", "userId"]:
        miembros[columna] = (
            miembros[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["createdAt", "updatedAt", "lastAccessAt"]:
        miembros[columna] = pd.to_datetime(
            miembros[columna],
            errors="coerce",
            utc=True,
        )

    referencia = organizaciones[
        ["_id", "organizacion_nombre"]
    ].rename(columns={"_id": "organizacion_id"})

    referencia = referencia.dropna(subset=["organizacion_id"])

    resultado = miembros.merge(
        referencia,
        left_on="organizationId",
        right_on="organizacion_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_organizacion",
    )

    resultado["estado_referencia"] = "Sin organización coincidente"

    resultado.loc[
        resultado["organizationId"].isna(),
        "estado_referencia",
    ] = "Sin organizationId"

    resultado.loc[
        resultado["vinculo_organizacion"].eq("both"),
        "estado_referencia",
    ] = "Organización encontrada"

    return resultado


def cruzar_talentos_organizaciones(talentos, organizaciones):
    """Vincular cada registro de talento con su organización."""
    talentos = talentos.copy()

    # Convertir ObjectId a texto para poder comparar las claves.
    for columna in ["_id", "organizationId", "userId"]:
        talentos[columna] = (
            talentos[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["program", "status"]:
        talentos[columna] = (
            talentos[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["createdAt", "updatedAt", "lastUsedAt"]:
        talentos[columna] = pd.to_datetime(
            talentos[columna],
            errors="coerce",
            utc=True,
        )

    referencia = organizaciones[
        ["_id", "organizacion_nombre"]
    ].rename(columns={"_id": "organizacion_id"})

    referencia = referencia.dropna(subset=["organizacion_id"])

    resultado = talentos.merge(
        referencia,
        left_on="organizationId",
        right_on="organizacion_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_organizacion",
    )

    resultado["estado_referencia"] = "Sin organización coincidente"

    resultado.loc[
        resultado["organizationId"].isna(),
        "estado_referencia",
    ] = "Sin organizationId"

    resultado.loc[
        resultado["vinculo_organizacion"].eq("both"),
        "estado_referencia",
    ] = "Organización encontrada"

    return resultado


def cruzar_creditos_organizaciones(creditos, organizaciones):
    """Vincular registros de créditos conservando cada fila."""
    creditos = creditos.copy()

    for columna in ["_id", "organizationId"]:
        creditos[columna] = (
            creditos[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["createdAt", "updatedAt"]:
        creditos[columna] = pd.to_datetime(
            creditos[columna],
            errors="coerce",
            utc=True,
        )

    referencia = organizaciones[
        ["_id", "organizacion_nombre"]
    ].rename(columns={"_id": "organizacion_id"})

    referencia = referencia.dropna(subset=["organizacion_id"])

    resultado = creditos.merge(
        referencia,
        left_on="organizationId",
        right_on="organizacion_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_organizacion",
    )

    resultado["estado_referencia"] = "Sin organización coincidente"

    resultado.loc[
        resultado["organizationId"].isna(),
        "estado_referencia",
    ] = "Sin organizationId"

    resultado.loc[
        resultado["vinculo_organizacion"].eq("both"),
        "estado_referencia",
    ] = "Organización encontrada"

    return resultado


def cruzar_transacciones_organizaciones(
    transacciones, organizaciones
):
    """Vincular cada transacción con su organización."""
    transacciones = transacciones.copy()

    for columna in [
        "_id", "organizationId", "talentId", "operationId"
    ]:
        transacciones[columna] = (
            transacciones[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["createdAt", "updatedAt"]:
        transacciones[columna] = pd.to_datetime(
            transacciones[columna],
            errors="coerce",
            utc=True,
        )

    referencia = organizaciones[
        ["_id", "organizacion_nombre"]
    ].rename(columns={"_id": "organizacion_id"})

    referencia = referencia.dropna(subset=["organizacion_id"])

    resultado = transacciones.merge(
        referencia,
        left_on="organizationId",
        right_on="organizacion_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_organizacion",
    )

    resultado["estado_referencia"] = "Sin organización coincidente"

    resultado.loc[
        resultado["organizationId"].isna(),
        "estado_referencia",
    ] = "Sin organizationId"

    resultado.loc[
        resultado["vinculo_organizacion"].eq("both"),
        "estado_referencia",
    ] = "Organización encontrada"

    return resultado


def cruzar_transacciones_talentos(transacciones, talentos):
    """Vincular transacciones con talentos y comprobar su organización."""
    transacciones = transacciones.copy()

    for columna in ["talentId", "organizationId"]:
        transacciones[columna] = (
            transacciones[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    referencia = talentos[
        ["_id", "organizationId"]
    ].copy()

    for columna in ["_id", "organizationId"]:
        referencia[columna] = (
            referencia[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    referencia = referencia.rename(columns={
        "_id": "talento_id",
        "organizationId": "talento_organizacion_id",
    })

    referencia = referencia.dropna(subset=["talento_id"])

    resultado = transacciones.merge(
        referencia,
        left_on="talentId",
        right_on="talento_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_talento",
    )

    resultado["estado_talento"] = "Sin talento coincidente"

    resultado.loc[
        resultado["talentId"].isna(),
        "estado_talento",
    ] = "Sin talentId"

    encontrado = resultado["vinculo_talento"].eq("both")

    resultado.loc[
        encontrado,
        "estado_talento",
    ] = "Talento encontrado"

    resultado["coherencia_organizacion"] = "No comprobable"

    comprobable = (
        encontrado
        & resultado["organizationId"].notna()
        & resultado["talento_organizacion_id"].notna()
    )

    coinciden = resultado["organizationId"].eq(
        resultado["talento_organizacion_id"]
    ).fillna(False)

    resultado.loc[
        comprobable & coinciden,
        "coherencia_organizacion",
    ] = "Coincide"

    resultado.loc[
        comprobable & ~coinciden,
        "coherencia_organizacion",
    ] = "No coincide"

    return resultado


def cruzar_auditoria_organizaciones(auditoria, organizaciones):
    """Vincular cada acción con su organización."""
    auditoria = auditoria.copy()

    for columna in [
        "_id", "organizationId", "actorId", "targetUserId"
    ]:
        auditoria[columna] = (
            auditoria[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    auditoria["createdAt"] = pd.to_datetime(
        auditoria["createdAt"],
        errors="coerce",
        utc=True,
    )

    referencia = organizaciones[
        ["_id", "organizacion_nombre"]
    ].rename(columns={"_id": "organizacion_id"})

    referencia = referencia.dropna(subset=["organizacion_id"])

    resultado = auditoria.merge(
        referencia,
        left_on="organizationId",
        right_on="organizacion_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_organizacion",
    )

    resultado["estado_referencia"] = "Sin organización coincidente"

    resultado.loc[
        resultado["organizationId"].isna(),
        "estado_referencia",
    ] = "Sin organizationId"

    resultado.loc[
        resultado["vinculo_organizacion"].eq("both"),
        "estado_referencia",
    ] = "Organización encontrada"

    return resultado


def limpiar_ofertas(df):
    """Preparar ofertas conservando todas las filas."""
    ofertas = df.copy()

    for columna in ["_id", "companyId"]:
        ofertas[columna] = (
            ofertas[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    columnas_texto = [
        "companyName",
        "externalCompanyName",
        "normalizedCompanyName",
        "title",
        "department",
        "geographicDepartment",
        "country",
        "province",
        "district",
        "location",
        "modality",
        "jobType",
        "jobLevel",
        "status",
        "currency",
    ]

    for columna in columnas_texto:
        ofertas[columna] = (
            ofertas[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["createdAt", "updatedAt", "publishUntil"]:
        ofertas[columna] = pd.to_datetime(
            ofertas[columna],
            errors="coerce",
            utc=True,
        )

    # Crear una etiqueta sin asumir que los valores ausentes
    # corresponden a ofertas internas.
    ofertas["origen_oferta"] = "Sin especificar"

    ofertas.loc[
        ofertas["isExternalOffer"].eq(True).fillna(False),
        "origen_oferta",
    ] = "Externa"

    ofertas.loc[
        ofertas["isExternalOffer"].eq(False).fillna(False),
        "origen_oferta",
    ] = "Interna"

    return ofertas


def cruzar_ofertas_empresas(ofertas, empresas):
    """Vincular ofertas con empresas registradas sin perder filas."""
    ofertas = ofertas.copy()

    referencia = empresas[
        ["_id", "empresa_nombre"]
    ].rename(columns={"_id": "empresa_id"})

    referencia = referencia.dropna(subset=["empresa_id"])

    resultado = ofertas.merge(
        referencia,
        left_on="companyId",
        right_on="empresa_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_empresa",
    )

    resultado["estado_referencia_empresa"] = (
        "Sin empresa coincidente"
    )

    resultado.loc[
        resultado["companyId"].isna(),
        "estado_referencia_empresa",
    ] = "Sin companyId"

    resultado.loc[
        resultado["vinculo_empresa"].eq("both"),
        "estado_referencia_empresa",
    ] = "Empresa encontrada"

    # Nombre para mostrar; no implica una identidad empresarial validada.
    resultado["empleador_mostrado"] = (
        resultado["empresa_nombre"]
        .fillna(resultado["companyName"])
        .fillna(resultado["externalCompanyName"])
    )

    externas = resultado["origen_oferta"].eq("Externa")

    resultado.loc[externas, "empleador_mostrado"] = (
        resultado.loc[externas, "externalCompanyName"]
        .fillna(resultado.loc[externas, "companyName"])
        .fillna(resultado.loc[externas, "empresa_nombre"])
    )

    resultado["empleador_mostrado"] = (
        resultado["empleador_mostrado"]
        .fillna("Sin nombre informado")
    )

    return resultado


def limpiar_postulaciones(df):
    """Preparar postulaciones conservando todas las filas."""
    postulaciones = df.copy()

    for columna in ["_id", "job", "applicant", "user"]:
        postulaciones[columna] = (
            postulaciones[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    postulaciones["applicationStatus"] = (
        postulaciones["applicationStatus"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

    for columna in ["createdAt", "updatedAt"]:
        postulaciones[columna] = pd.to_datetime(
            postulaciones[columna],
            errors="coerce",
            utc=True,
        )

    return postulaciones


def cruzar_postulaciones_ofertas(postulaciones, ofertas):
    """Vincular postulaciones con ofertas conservando cada registro."""
    postulaciones = postulaciones.copy()

    referencia = ofertas[
        [
            "_id",
            "title",
            "companyId",
            "empleador_mostrado",
            "origen_oferta",
            "status",
            "createdAt",
        ]
    ].rename(columns={
        "_id": "oferta_id",
        "title": "oferta_titulo",
        "companyId": "oferta_companyId",
        "empleador_mostrado": "oferta_empleador",
        "origen_oferta": "oferta_origen",
        "status": "oferta_estado",
        "createdAt": "oferta_createdAt",
    })

    referencia = referencia.dropna(subset=["oferta_id"])

    resultado = postulaciones.merge(
        referencia,
        left_on="job",
        right_on="oferta_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_oferta",
    )

    resultado["estado_referencia_oferta"] = (
        "Sin oferta coincidente"
    )

    resultado.loc[
        resultado["job"].isna(),
        "estado_referencia_oferta",
    ] = "Sin referencia de oferta"

    resultado.loc[
        resultado["vinculo_oferta"].eq("both"),
        "estado_referencia_oferta",
    ] = "Oferta encontrada"

    return resultado


def agregar_conteo_postulaciones(ofertas, postulaciones):
    """Añadir postulaciones por oferta sin multiplicar sus filas."""
    conteos = (
        postulaciones
        .dropna(subset=["job"])
        .groupby("job")["_id"]
        .nunique()
        .reset_index(name="cantidad_postulaciones")
    )

    resultado = ofertas.merge(
        conteos,
        left_on="_id",
        right_on="job",
        how="left",
        validate="one_to_one",
    )

    resultado = resultado.drop(columns=["job"])

    resultado["cantidad_postulaciones"] = (
        resultado["cantidad_postulaciones"]
        .fillna(0)
        .astype("int64")
    )

    return resultado


def limpiar_solicitantes(df):
    """Preparar los registros de applicants."""
    solicitantes = df.copy()

    solicitantes["_id"] = (
        solicitantes["_id"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

    for columna in ["createdAt", "updatedAt"]:
        solicitantes[columna] = pd.to_datetime(
            solicitantes[columna],
            errors="coerce",
            utc=True,
        )

    return solicitantes


def cruzar_postulaciones_solicitantes(postulaciones, solicitantes):
    """Comprobar la referencia a applicants sin perder postulaciones."""
    referencia = solicitantes[
        ["_id"]
    ].rename(columns={"_id": "solicitante_id"})

    referencia = referencia.dropna(subset=["solicitante_id"])

    resultado = postulaciones.merge(
        referencia,
        left_on="applicant",
        right_on="solicitante_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_solicitante",
    )

    resultado["estado_referencia_solicitante"] = (
        "Sin solicitante coincidente"
    )

    resultado.loc[
        resultado["applicant"].isna(),
        "estado_referencia_solicitante",
    ] = "Sin referencia de solicitante"

    resultado.loc[
        resultado["vinculo_solicitante"].eq("both"),
        "estado_referencia_solicitante",
    ] = "Solicitante encontrado"

    return resultado


def cruzar_ofertas_requisitos(relaciones, requisitos, ofertas):
    """Construir una tabla por par oferta-requisito."""
    relaciones = relaciones.copy()

    # Conservar una relación por par en la tabla analítica.
    relaciones = relaciones.drop_duplicates(
        subset=["puesto_id", "req_id"]
    )

    referencia_requisitos = requisitos[
        [
            "req_id",
            "text",
            "type",
            "categoria_detectada",
            "nivel_conocimiento",
        ]
    ].rename(columns={
        "text": "requisito_texto",
        "type": "requisito_tipo",
    })

    referencia_requisitos = referencia_requisitos.dropna(
        subset=["req_id"]
    )

    resultado = relaciones.merge(
        referencia_requisitos,
        on="req_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_requisito",
    )

    referencia_ofertas = ofertas[
        ["_id", "title"]
    ].rename(columns={
        "_id": "oferta_id",
        "title": "oferta_titulo",
    })

    referencia_ofertas = referencia_ofertas.dropna(
        subset=["oferta_id"]
    )

    resultado = resultado.merge(
        referencia_ofertas,
        left_on="puesto_id",
        right_on="oferta_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_oferta",
    )

    return resultado


def cruzar_ofertas_categorias(ofertas, categorias):
    """Crear una fila por par oferta-categoría informado."""
    relaciones = ofertas[["_id", "categoryIds"]].copy()

    # Seleccionar únicamente arreglos con elementos.
    con_categorias = relaciones["categoryIds"].map(
        lambda valor: isinstance(valor, list) and len(valor) > 0
    )

    relaciones = relaciones.loc[con_categorias].explode(
        "categoryIds"
    )

    relaciones = relaciones.rename(columns={
        "_id": "oferta_id",
        "categoryIds": "categoria_id",
    })

    for columna in ["oferta_id", "categoria_id"]:
        relaciones[columna] = (
            relaciones[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    relaciones = relaciones.drop_duplicates(
        subset=["oferta_id", "categoria_id"]
    )

    referencia = categorias[
        ["_id", "name", "isActive"]
    ].rename(columns={
        "_id": "categoria_catalogo_id",
        "name": "categoria_nombre",
        "isActive": "categoria_activa",
    })

    referencia = referencia.dropna(
        subset=["categoria_catalogo_id"]
    )

    return relaciones.merge(
        referencia,
        left_on="categoria_id",
        right_on="categoria_catalogo_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_categoria",
    )


def cruzar_membresias_empresas(usuarios, empresas):
    """Desplegar membresías y vincularlas con empresas registradas."""
    filas = []

    for _, usuario in usuarios.iterrows():
        membresias = usuario["memberships"]

        if not isinstance(membresias, list):
            continue

        for posicion, membresia in enumerate(membresias):
            if not isinstance(membresia, dict):
                raise ValueError(
                    "Se encontró una membresía con estructura inesperada."
                )

            filas.append({
                "usuario_empresa_id": usuario["_id"],
                "membresia_posicion": posicion,
                "companyId": membresia.get("companyId"),
                "role": membresia.get("role"),
                "status": membresia.get("status"),
                "joinedAt": membresia.get("joinedAt"),
                "rejectedAt": membresia.get("rejectedAt"),
            })

    columnas = [
        "usuario_empresa_id",
        "membresia_posicion",
        "companyId",
        "role",
        "status",
        "joinedAt",
        "rejectedAt",
    ]

    relaciones = pd.DataFrame(filas, columns=columnas)

    for columna in [
        "usuario_empresa_id", "companyId", "role", "status"
    ]:
        relaciones[columna] = (
            relaciones[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    for columna in ["joinedAt", "rejectedAt"]:
        relaciones[columna] = pd.to_datetime(
            relaciones[columna],
            errors="coerce",
            utc=True,
        )

    referencia = empresas[
        ["_id", "empresa_nombre"]
    ].rename(columns={"_id": "empresa_id"})

    referencia = referencia.dropna(subset=["empresa_id"])

    resultado = relaciones.merge(
        referencia,
        left_on="companyId",
        right_on="empresa_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_empresa",
    )

    resultado["estado_referencia_empresa"] = (
        "Sin empresa coincidente"
    )

    resultado.loc[
        resultado["companyId"].isna(),
        "estado_referencia_empresa",
    ] = "Sin companyId"

    resultado.loc[
        resultado["vinculo_empresa"].eq("both"),
        "estado_referencia_empresa",
    ] = "Empresa encontrada"

    return resultado


def cruzar_retos_empresas(retos, empresas):
    """Vincular retos con empresas sin eliminar registros."""
    referencia = empresas[
        ["_id", "empresa_nombre"]
    ].rename(columns={"_id": "empresa_id"})

    referencia = referencia.dropna(subset=["empresa_id"])

    resultado = retos.merge(
        referencia,
        left_on="companyId",
        right_on="empresa_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_empresa",
    )

    resultado["estado_referencia_empresa"] = (
        "Sin empresa coincidente"
    )

    resultado.loc[
        resultado["companyId"].isna(),
        "estado_referencia_empresa",
    ] = "Sin companyId"

    resultado.loc[
        resultado["vinculo_empresa"].eq("both"),
        "estado_referencia_empresa",
    ] = "Empresa encontrada"

    return resultado


def cruzar_preguntas_empresas(preguntas, empresas):
    """Vincular preguntas con empresas conservando todas las filas."""
    referencia = empresas[
        ["_id", "empresa_nombre"]
    ].rename(columns={"_id": "empresa_id"})

    referencia = referencia.dropna(subset=["empresa_id"])

    resultado = preguntas.merge(
        referencia,
        left_on="companyId",
        right_on="empresa_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_empresa",
    )

    resultado["estado_referencia_empresa"] = (
        "Sin empresa coincidente"
    )

    resultado.loc[
        resultado["companyId"].isna(),
        "estado_referencia_empresa",
    ] = "Sin companyId"

    resultado.loc[
        resultado["vinculo_empresa"].eq("both"),
        "estado_referencia_empresa",
    ] = "Empresa encontrada"

    return resultado


def cruzar_invitaciones_seleccion(
    invitaciones, postulaciones, ofertas
):
    """Vincular invitaciones y comprobar la coherencia de sus ofertas."""
    referencia_postulaciones = postulaciones[
        ["_id", "job"]
    ].rename(columns={
        "_id": "postulacion_id",
        "job": "postulacion_oferta_id",
    }).dropna(subset=["postulacion_id"])

    resultado = invitaciones.merge(
        referencia_postulaciones,
        left_on="application",
        right_on="postulacion_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_postulacion",
    )

    referencia_ofertas = ofertas[
        ["_id", "title"]
    ].rename(columns={
        "_id": "oferta_id",
        "title": "oferta_titulo",
    }).dropna(subset=["oferta_id"])

    resultado = resultado.merge(
        referencia_ofertas,
        left_on="job",
        right_on="oferta_id",
        how="left",
        validate="many_to_one",
        indicator="vinculo_oferta",
    )

    resultado["coherencia_oferta"] = "No comprobable"

    comprobable = (
        resultado["vinculo_postulacion"].eq("both")
        & resultado["job"].notna()
        & resultado["postulacion_oferta_id"].notna()
    )

    coinciden = resultado["job"].eq(
        resultado["postulacion_oferta_id"]
    ).fillna(False)

    resultado.loc[
        comprobable & coinciden,
        "coherencia_oferta",
    ] = "Coincide"

    resultado.loc[
        comprobable & ~coinciden,
        "coherencia_oferta",
    ] = "No coincide"

    return resultado


def preparar_niveles_laborales(taxonomias):
    """Crear equivalencias entre niveles, etiquetas y alias."""
    filas = []

    seleccion = taxonomias.loc[
        taxonomias["key"].eq("labor-levels")
    ]

    for _, taxonomia in seleccion.iterrows():
        niveles = taxonomia["levels"]

        if not isinstance(niveles, list):
            raise ValueError("La taxonomía levels debe ser una lista.")

        for nivel in niveles:
            clave = nivel["key"]
            etiqueta = nivel["label"]
            alias = nivel.get("aliases", [])

            for valor in [clave, etiqueta] + alias:
                filas.append({
                    "valor_normalizado": valor.strip().upper(),
                    "nivel_clave": clave,
                    "nivel_nombre": etiqueta,
                })

    equivalencias = pd.DataFrame(
        filas,
        columns=[
            "valor_normalizado",
            "nivel_clave",
            "nivel_nombre",
        ],
    ).drop_duplicates()

    ambiguos = (
        equivalencias.groupby("valor_normalizado")["nivel_clave"]
        .nunique()
        .gt(1)
    )

    if ambiguos.any():
        raise ValueError(
            "Hay valores asociados a más de un nivel laboral."
        )

    return equivalencias.reset_index(drop=True)


def comparar_niveles_ofertas(ofertas, equivalencias):
    """Comparar jobLevel y jobType usando la taxonomía."""
    resultado = ofertas.copy()

    mapa = equivalencias.set_index(
        "valor_normalizado"
    )["nivel_clave"]

    for campo in ["jobLevel", "jobType"]:
        normalizado = (
            resultado[campo]
            .astype("string")
            .str.strip()
            .str.upper()
            .replace("", pd.NA)
        )

        resultado[f"{campo}_reconocido"] = normalizado.map(mapa)

    nivel = resultado["jobLevel_reconocido"]
    tipo = resultado["jobType_reconocido"]

    resultado["comparacion_nivel"] = "Sin nivel reconocido"

    resultado.loc[
        nivel.notna() & tipo.isna(),
        "comparacion_nivel",
    ] = "Solo jobLevel reconocido"

    resultado.loc[
        nivel.isna() & tipo.notna(),
        "comparacion_nivel",
    ] = "Solo jobType reconocido"

    ambos = nivel.notna() & tipo.notna()
    coinciden = nivel.eq(tipo).fillna(False)

    resultado.loc[
        ambos & coinciden,
        "comparacion_nivel",
    ] = "Ambos coinciden"

    resultado.loc[
        ambos & ~coinciden,
        "comparacion_nivel",
    ] = "Conflicto entre campos"

    return resultado


def unificar_nivel_ofertas(ofertas, equivalencias):
    """Crear un nivel unificado conservando origen y diagnóstico."""
    resultado = comparar_niveles_ofertas(
        ofertas, equivalencias
    )

    resultado["nivel_laboral_clave"] = (
        resultado["jobLevel_reconocido"]
        .combine_first(resultado["jobType_reconocido"])
        .astype("string")
    )

    resultado["fuente_nivel"] = "Sin nivel reconocido"

    resultado.loc[
        resultado["comparacion_nivel"].eq("Ambos coinciden"),
        "fuente_nivel",
    ] = "Ambos campos"

    resultado.loc[
        resultado["comparacion_nivel"].eq(
            "Solo jobLevel reconocido"
        ),
        "fuente_nivel",
    ] = "jobLevel"

    resultado.loc[
        resultado["comparacion_nivel"].eq(
            "Solo jobType reconocido"
        ),
        "fuente_nivel",
    ] = "jobType"

    # Si aparecen conflictos en futuras lecturas, no elegir
    # automáticamente uno de los dos niveles.
    conflicto = resultado["comparacion_nivel"].eq(
        "Conflicto entre campos"
    )

    resultado.loc[
        conflicto, "nivel_laboral_clave"
    ] = pd.NA

    resultado.loc[
        conflicto, "fuente_nivel"
    ] = "Conflicto pendiente de revisión"

    nombres = (
        equivalencias[["nivel_clave", "nivel_nombre"]]
        .drop_duplicates()
        .set_index("nivel_clave")["nivel_nombre"]
    )

    resultado["nivel_laboral_nombre"] = (
        resultado["nivel_laboral_clave"]
        .map(nombres)
        .astype("string")
    )

    return resultado


def validar_tablas_constructor(tablas):
    """Comprobar integridad básica de las tablas construidas."""
    controles = []

    def registrar(control, correcto):
        controles.append({
            "control": control,
            "resultado": "OK" if correcto else "REVISAR",
        })

    # Tablas que deben conservar una fila por documento.
    tablas_principales = [
        "empresas",
        "catalogo_empresas",
        "usuarios_empresas",
        "organizaciones",
        "usuarios_organizaciones",
        "miembros_organizaciones",
        "talentos_organizaciones",
        "creditos_organizaciones",
        "transacciones_organizaciones",
        "auditoria_organizaciones",
        "categorias",
        "taxonomias",
        "ofertas",
        "postulaciones",
        "solicitantes",
        "requisitos",
        "relaciones_requisitos",
        "retos",
        "preguntas_seleccion",
        "invitaciones_seleccion",
    ]

    for nombre in tablas_principales:
        tabla = tablas[nombre]

        registrar(
            f"{nombre}: IDs completos y únicos",
            tabla["_id"].notna().all()
            and not tabla["_id"].duplicated().any(),
        )

    ofertas = tablas["ofertas"]
    postulaciones = tablas["postulaciones"]

    asociadas = postulaciones["vinculo_oferta"].eq("both").sum()

    registrar(
        "Conteo por oferta coincide con postulaciones asociadas",
        ofertas["cantidad_postulaciones"].sum() == asociadas,
    )

    registrar(
        "Conteos de postulaciones no negativos",
        ofertas["cantidad_postulaciones"].ge(0).all(),
    )

    pares_requisitos = tablas[
        "relaciones_requisitos"
    ].drop_duplicates(subset=["puesto_id", "req_id"])

    registrar(
        "Cruce de requisitos conserva los pares únicos",
        len(tablas["ofertas_requisitos"]) == len(pares_requisitos),
    )

    registrar(
        "Puente de categorías sin pares duplicados",
        not tablas["ofertas_categorias"].duplicated(
            subset=["oferta_id", "categoria_id"]
        ).any(),
    )

    return pd.DataFrame(controles)


def obtener_periodo_seis_meses():
    """Obtener los últimos seis meses calendario completos."""
    hoy = pd.Timestamp.now(tz="America/Lima")

    fin_exclusivo = hoy.normalize().replace(day=1)
    inicio = fin_exclusivo - pd.DateOffset(months=6)

    return inicio, fin_exclusivo


def filtrar_por_periodo(
    tabla, columna_fecha, inicio, fin_exclusivo
):
    """Seleccionar registros por fecha sin modificar la tabla original."""
    fechas = pd.to_datetime(
        tabla[columna_fecha],
        errors="coerce",
        utc=True,
    )

    seleccion = (
        fechas.ge(inicio.tz_convert("UTC"))
        & fechas.lt(fin_exclusivo.tz_convert("UTC"))
    )

    return tabla.loc[seleccion].copy()


def recalcular_postulaciones_por_oferta(ofertas, postulaciones):
    """Contar postulaciones de la selección para cada oferta."""
    resultado = ofertas.drop(
        columns=["cantidad_postulaciones"],
        errors="ignore",
    ).copy()

    conteos = (
        postulaciones
        .dropna(subset=["job"])
        .groupby("job")["_id"]
        .nunique()
    )

    resultado["cantidad_postulaciones"] = (
        resultado["_id"]
        .map(conteos)
        .fillna(0)
        .astype("int64")
    )

    return resultado


def preparar_datos_periodo(tablas, modo="seis_meses"):
    """Preparar ofertas y postulaciones para todo el historial o seis meses completos."""
    if modo == "seis_meses":
        inicio, fin = obtener_periodo_seis_meses()
    elif modo == "todo":
        fechas = []
        for tabla in (tablas["ofertas"], tablas["postulaciones"]):
            if "createdAt" in tabla:
                fecha = pd.to_datetime(tabla["createdAt"], errors="coerce", utc=True).dropna()
                if not fecha.empty:
                    fechas.append(fecha)
        if fechas:
            inicio = min(serie.min() for serie in fechas).tz_convert("America/Lima").normalize()
            fin = max(serie.max() for serie in fechas).tz_convert("America/Lima").normalize() + pd.Timedelta(days=1)
        else:
            fin = pd.Timestamp.now(tz="America/Lima").normalize()
            inicio = fin
    else:
        raise ValueError("modo debe ser 'todo' o 'seis_meses'.")

    postulaciones = filtrar_por_periodo(
        tablas["postulaciones"],
        "createdAt",
        inicio,
        fin,
    )

    ofertas = filtrar_por_periodo(
        tablas["ofertas"],
        "createdAt",
        inicio,
        fin,
    )

    ofertas = recalcular_postulaciones_por_oferta(
        ofertas,
        postulaciones,
    )

    # Contexto para el ranking de las postulaciones del período:
    # incluye ofertas publicadas en otros meses.
    ofertas_contexto = recalcular_postulaciones_por_oferta(
        tablas["ofertas"],
        postulaciones,
    )

    ids_ofertas = ofertas["_id"]

    categorias = tablas["ofertas_categorias"].loc[
        tablas["ofertas_categorias"]["oferta_id"].isin(
            ids_ofertas
        )
    ].copy()

    requisitos = tablas["ofertas_requisitos"].loc[
        tablas["ofertas_requisitos"]["oferta_id"].isin(
            ids_ofertas
        )
    ].copy()

    return {
        "inicio": inicio,
        "fin_exclusivo": fin,
        "ofertas": ofertas,
        "postulaciones": postulaciones,
        "ofertas_contexto": ofertas_contexto,
        "ofertas_categorias": categorias,
        "ofertas_requisitos": requisitos,
    }


def preparar_requisitos(df):
    campos = ['_id', 'req_id', 'text', 'type', 'categoria_detectada', 'nivel_conocimiento']
    requisitos = df.copy()
    for columna in campos:
        requisitos[columna] = requisitos[columna].astype('string').str.strip().replace('', pd.NA)
    return requisitos


def preparar_puestos_requisitos(df):
    campos = ['_id', 'puesto_id', 'req_id']
    relaciones = df.copy()
    for columna in campos:
        relaciones[columna] = relaciones[columna].astype('string').str.strip().replace('', pd.NA)
    return relaciones


def preparar_categorias(df):
    campos = ['_id', 'name', 'normalizedName', 'shortName', 'slug', 'isActive', 'createdAt', 'updatedAt']
    categorias = df.copy()
    for columna in ['_id', 'name', 'normalizedName', 'shortName', 'slug']:
        categorias[columna] = categorias[columna].astype('string').str.strip().replace('', pd.NA)
    for columna in ['createdAt', 'updatedAt']:
        categorias[columna] = pd.to_datetime(categorias[columna], errors='coerce', utc=True)
    return categorias


def preparar_catalogo_empresas(df):
    campos = ['_id', 'name', 'normalizedName', 'aliases', 'normalizedAliases', 'isActive', 'validationStatus', 'usageCount', 'createdAt', 'updatedAt']
    catalogo = df.copy()
    for columna in ['_id', 'name', 'normalizedName', 'validationStatus']:
        catalogo[columna] = catalogo[columna].astype('string').str.strip().replace('', pd.NA)
    for columna in ['createdAt', 'updatedAt']:
        catalogo[columna] = pd.to_datetime(catalogo[columna], errors='coerce', utc=True)
    return catalogo


def preparar_usuarios_empresas(df):
    campos = ['_id', 'memberships', 'verificationStatus', 'isEmailVerified', 'termsAccepted', 'createdAt', 'updatedAt']
    usuarios = df.copy()
    usuarios['_id'] = usuarios['_id'].astype('string').str.strip().replace('', pd.NA)
    for columna in ['createdAt', 'updatedAt']:
        usuarios[columna] = pd.to_datetime(usuarios[columna], errors='coerce', utc=True)
    return usuarios


def preparar_retos(df):
    campos = ['_id', 'companyId', 'title', 'status', 'publisherType', 'contextEvent', 'isDeleted', 'createdAt', 'updatedAt', 'publishedAt', 'closedAt', 'deadline']
    retos = df.copy()
    for columna in ['_id', 'companyId', 'title', 'status', 'publisherType', 'contextEvent']:
        retos[columna] = retos[columna].astype('string').str.strip().replace('', pd.NA)
    for columna in ['createdAt', 'updatedAt', 'publishedAt', 'closedAt', 'deadline']:
        retos[columna] = pd.to_datetime(retos[columna], errors='coerce', utc=True)
    return retos


def preparar_preguntas_seleccion(df):
    campos = ['_id', 'companyId', 'type', 'required', 'tags', 'createdAt', 'updatedAt', 'deletedAt']
    preguntas = df.copy()
    for columna in ['_id', 'companyId', 'type']:
        preguntas[columna] = preguntas[columna].astype('string').str.strip().replace('', pd.NA)
    for columna in ['createdAt', 'updatedAt', 'deletedAt']:
        preguntas[columna] = pd.to_datetime(preguntas[columna], errors='coerce', utc=True)
    return preguntas


def preparar_invitaciones_seleccion(df):
    campos = ['_id', 'application', 'job', 'used', 'createdAt', 'updatedAt', 'expiryDate', 'respondedAt']
    invitaciones = df.copy()
    for columna in ['_id', 'application', 'job']:
        invitaciones[columna] = invitaciones[columna].astype('string').str.strip().replace('', pd.NA)
    for columna in ['createdAt', 'updatedAt', 'expiryDate', 'respondedAt']:
        invitaciones[columna] = pd.to_datetime(invitaciones[columna], errors='coerce', utc=True)
    return invitaciones


def preparar_taxonomias(df):
    campos = ['_id', 'key', 'levels']
    taxonomias = df.copy()
    for columna in ['_id', 'key']:
        taxonomias[columna] = taxonomias[columna].astype('string').str.strip().replace('', pd.NA)
    return taxonomias



def filtrar_seleccion_por_empresa(seleccion, empresa_id=None):
    """Filtrar ofertas, postulaciones y puentes por empresa."""
    resultado = seleccion.copy()

    if empresa_id is None:
        return resultado

    ofertas = seleccion["ofertas"].loc[
        seleccion["ofertas"]["empresa_id"].eq(empresa_id)
    ].copy()

    # Incluye ofertas anteriores que recibieron postulaciones
    # dentro del período.
    contexto = seleccion["ofertas_contexto"].loc[
        seleccion["ofertas_contexto"]["empresa_id"].eq(
            empresa_id
        )
    ].copy()

    postulaciones = seleccion["postulaciones"].loc[
        seleccion["postulaciones"]["job"].isin(
            contexto["_id"]
        )
    ].copy()

    resultado["ofertas"] = ofertas
    resultado["ofertas_contexto"] = contexto
    resultado["postulaciones"] = postulaciones

    for nombre in [
        "ofertas_categorias",
        "ofertas_requisitos",
    ]:
        resultado[nombre] = seleccion[nombre].loc[
            seleccion[nombre]["oferta_id"].isin(
                ofertas["_id"]
            )
        ].copy()

    return resultado


def normalizar_modalidad_oferta(serie):
    """Unificar las etiquetas de modalidad."""
    return (
        serie.astype("string")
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


def normalizar_region_oferta(serie):
    """Preparar regiones y señalar valores ausentes."""
    return (
        serie.astype("string")
        .str.strip()
        .replace("", "Sin ubicación informada")
        .fillna("Sin ubicación informada")
    )


def filtrar_seleccion_por_caracteristicas(
    seleccion, modalidades=None, regiones=None, niveles=None, categorias=None
):
    """Filtrar las tablas por características de sus ofertas."""
    modalidades = list(modalidades or [])
    regiones = list(regiones or [])
    niveles = list(niveles or [])
    categorias = list(categorias or [])

    if not modalidades and not regiones and not niveles and not categorias:
        return seleccion.copy()

    resultado = seleccion.copy()
    contexto = seleccion["ofertas_contexto"]

    mascara = pd.Series(True, index=contexto.index)

    if modalidades:
        mascara &= normalizar_modalidad_oferta(
            contexto["modality"]
        ).isin(modalidades)

    if regiones:
        mascara &= normalizar_region_oferta(
            contexto["geographicDepartment"]
        ).isin(regiones)

    if niveles:
        nivel = contexto["nivel_laboral_nombre"].astype("string").fillna("Sin nivel reconocido")
        mascara &= nivel.isin(niveles)

    if categorias:
        # Una oferta puede tener varias categorías: basta una coincidencia.
        ids_elegidos = set(categorias)
        mascara &= contexto["categoryIds"].map(
            lambda valores: isinstance(valores, list)
            and any(str(valor).strip() in ids_elegidos for valor in valores)
        )

    contexto = contexto.loc[mascara].copy()

    ofertas = seleccion["ofertas"].loc[
        seleccion["ofertas"]["_id"].isin(contexto["_id"])
    ].copy()

    postulaciones = seleccion["postulaciones"].loc[
        seleccion["postulaciones"]["job"].isin(contexto["_id"])
    ].copy()

    resultado["postulaciones"] = postulaciones

    resultado["ofertas"] = recalcular_postulaciones_por_oferta(
        ofertas, postulaciones
    )

    resultado["ofertas_contexto"] = (
        recalcular_postulaciones_por_oferta(
            contexto, postulaciones
        )
    )

    for nombre in [
        "ofertas_categorias",
        "ofertas_requisitos",
    ]:
        resultado[nombre] = seleccion[nombre].loc[
            seleccion[nombre]["oferta_id"].isin(ofertas["_id"])
        ].copy()

    return resultado
