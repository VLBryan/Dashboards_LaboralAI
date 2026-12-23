"""Transformaciones, enriquecimiento de perfil y tablas desagregadas para Postulantes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict

import pandas as pd


def _a_str_limpio(serie: pd.Series) -> pd.Series:
    return serie.fillna("").astype(str).str.strip()


def _clasificar_codigo_invitacion(codigo: object) -> str:
    if pd.isna(codigo) or str(codigo).strip() == "":
        return "Sin código / Orgánico"
    val = str(codigo).strip().upper()
    if "HERO" in val:
        return "Laboral Heroes"
    if "CORE" in val:
        return "Core Team"
    return "Aliados"


def _inferir_area_profesional(row: pd.Series) -> str:
    for col in ("professionalArea", "area"):
        if col in row.index and pd.notna(row[col]) and str(row[col]).strip() not in ("", "None", "nan"):
            return str(row[col]).strip()

    carrera = str(row.get("carrera", "")).lower()
    if any(k in carrera for k in ("sistemas", "software", "informática", "informatica", "computación", "datos", "ti")):
        return "Tecnología y Sistemas"
    if any(k in carrera for k in ("ingenier", "industrial", "civil", "mecánic", "mecanic", "electr", "ambiental", "minas")):
        return "Ingeniería"
    if any(k in carrera for k in ("admin", "negocios", "gestión", "gestion", "comercio", "recursos humanos", "rrhh")):
        return "Administración y Negocios"
    if any(k in carrera for k in ("econom", "finanz", "contab", "banca")):
        return "Economía y Finanzas"
    if any(k in carrera for k in ("marketing", "publicidad", "comunicaci", "diseño", "diseno", "arquitect")):
        return "Marketing, Diseño y Comunicación"
    if any(k in carrera for k in ("derecho", "abog", "leyes", "jurídic")):
        return "Derecho"
    if any(k in carrera for k in ("psicolog", "medicin", "enfermer", "salud", "nutrici", "farmac", "odont")):
        return "Salud y Psicología"
    if any(k in carrera for k in ("educaci", "docen", "pedagog")):
        return "Educación"
    return "Otras Áreas"


def _normalizar_ubicacion(val: object) -> str:
    if pd.isna(val) or str(val).strip() in ("", "None", "nan"):
        return "Sin dato"
    texto = str(val).strip()
    lower = texto.lower()
    if lower in ("lima", "lima, lima", "perú, lima", "peru, lima"):
        return "Lima"
    if lower in ("perú", "peru"):
        return "Perú"
    return texto


def _extraer_texto_lista(val: object) -> str:
    if isinstance(val, list):
        limpios = [str(x).strip() for x in val if str(x).strip()]
        return limpios[0] if limpios else "Sin dato"
    if pd.isna(val) or str(val).strip() in ("", "None", "nan"):
        return "Sin dato"
    return str(val).strip()


def _clasificar_rango_conteo(n: int, etiquetas: tuple[str, str, str, str]) -> str:
    if n <= 0:
        return etiquetas[0]
    if n == 1:
        return etiquetas[1]
    if n <= 3:
        return etiquetas[2]
    return etiquetas[3]


def preparar_postulantes(datos: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Limpia, cruza las colecciones y construye la tabla maestra de Postulantes."""
    base = datos.get("usuarios_base", pd.DataFrame()).copy()
    if base.empty:
        return base

    base["user_id"] = _a_str_limpio(base["_id"])
    base["cv_id"] = _a_str_limpio(base["_id_dup"]) if "_id_dup" in base.columns else ""

    if "createdAt" in base.columns:
        base["createdAt"] = pd.to_datetime(base["createdAt"], errors="coerce", utc=True)
        base["anio_registro"] = base["createdAt"].dt.year.fillna(0).astype(int).astype(str).replace("0", "Sin fecha")
        base["mes_registro"] = base["createdAt"].dt.strftime("%Y-%m").fillna("Sin fecha")
        base["fecha_registro_str"] = base["createdAt"].dt.strftime("%d/%m/%Y").fillna("Sin fecha")
    else:
        base["anio_registro"] = "Sin fecha"
        base["mes_registro"] = "Sin fecha"
        base["fecha_registro_str"] = "Sin fecha"

    if "updatedAt" in base.columns:
        base["updatedAt"] = pd.to_datetime(base["updatedAt"], errors="coerce", utc=True)

    nombre = base.get("firstName", pd.Series("", index=base.index)).fillna("").astype(str).str.strip()
    apellido = base.get("lastName", pd.Series("", index=base.index)).fillna("").astype(str).str.strip()
    base["nombre_completo"] = (nombre + " " + apellido).str.strip().replace("", "Sin nombre")

    base["cuenta_activa"] = base.get("isActive", pd.Series(True, index=base.index)).fillna(True).astype(bool)
    base["tiene_cv"] = base["cv_id"] != ""
    base["resumen_cv"] = base.get("summary", pd.Series("", index=base.index)).fillna("").astype(str).str.strip()
    base["carrera"] = (
        base.get("profession", pd.Series("No especificada", index=base.index))
        .fillna("No especificada")
        .astype(str)
        .str.strip()
        .replace("", "No especificada")
    )
    base["area_profesional"] = base.apply(_inferir_area_profesional, axis=1)
    base["tipo_postulante"] = base.get("invitationCode", pd.Series(None, index=base.index)).apply(
        _clasificar_codigo_invitacion
    )
    base["tiene_codigo_invitacion"] = base["tipo_postulante"] != "Sin código / Orgánico"

    # Cruce con candidate_profiles (Talent)
    profiles = datos.get("candidate_profiles", pd.DataFrame()).copy()
    if not profiles.empty and "cvId" in profiles.columns:
        profiles["cv_key"] = _a_str_limpio(profiles["cvId"])
        profiles = profiles[profiles["cv_key"] != ""].drop_duplicates(subset=["cv_key"])
        cols_prof = ["cv_key"] + [
            c for c in ["modalidad", "disponibilidad", "location", "rubros", "modality", "availability"]
            if c in profiles.columns
        ]
        base = base.merge(profiles[cols_prof], left_on="cv_id", right_on="cv_key", how="left", suffixes=("", "_prof"))
        base = base.drop(columns=["cv_key"])

    col_mod = next((c for c in ["modalidad_prof", "modality", "modalidad"] if c in base.columns), None)
    base["modalidad_trabajo"] = (
        base[col_mod].fillna("Sin dato").astype(str).str.strip().replace({"": "Sin dato", "None": "Sin dato"})
        if col_mod
        else "Sin dato"
    )

    col_disp = next((c for c in ["disponibilidad_prof", "availability", "disponibilidad"] if c in base.columns), None)
    base["disponibilidad"] = (
        base[col_disp].fillna("Sin dato").astype(str).str.strip().replace({"": "Sin dato", "None": "Sin dato"})
        if col_disp
        else "Sin dato"
    )

    col_loc = next((c for c in ["location_prof", "location"] if c in base.columns), None)
    base["ubicacion"] = base[col_loc].apply(_normalizar_ubicacion) if col_loc else "Sin dato"

    col_rub = next((c for c in ["rubros_prof", "rubros"] if c in base.columns), None)
    base["rubro_principal"] = base[col_rub].apply(_extraer_texto_lista) if col_rub else "Sin dato"

    # Experiencias laborales vs Prácticas
    work_exp = datos.get("workexperiences", pd.DataFrame()).copy()
    if not work_exp.empty and "cv" in work_exp.columns:
        work_exp["cv_key"] = _a_str_limpio(work_exp["cv"])
        work_exp = work_exp[work_exp["cv_key"] != ""]
        texto_puesto = (
            work_exp.get("position", pd.Series("", index=work_exp.index)).fillna("").astype(str)
            + " "
            + work_exp.get("type", pd.Series("", index=work_exp.index)).fillna("").astype(str)
        ).str.lower()
        work_exp["es_practica"] = texto_puesto.str.contains("práctic|practic|intern|trainee|pasante", regex=True)

        tot_exp = work_exp.groupby("cv_key").size().reset_index(name="total_experiencias")
        tot_prac = work_exp[work_exp["es_practica"]].groupby("cv_key").size().reset_index(name="total_practicas")

        base = base.merge(tot_exp, left_on="cv_id", right_on="cv_key", how="left").drop(columns=["cv_key"])
        base = base.merge(tot_prac, left_on="cv_id", right_on="cv_key", how="left").drop(columns=["cv_key"])
    else:
        base["total_experiencias"] = 0
        base["total_practicas"] = 0

    base["total_experiencias"] = base["total_experiencias"].fillna(0).astype(int)
    base["total_practicas"] = base["total_practicas"].fillna(0).astype(int)
    base["rango_experiencia"] = base["total_experiencias"].apply(
        lambda x: _clasificar_rango_conteo(x, ("Sin experiencia", "1 experiencia", "2 a 3 experiencias", "4+ experiencias"))
    )
    base["rango_practicas"] = base["total_practicas"].apply(
        lambda x: _clasificar_rango_conteo(x, ("Sin prácticas", "1 práctica", "2 a 3 prácticas", "4+ prácticas"))
    )

    # Educaciones y grado académico principal
    edu = datos.get("educations", pd.DataFrame()).copy()
    if not edu.empty and "cv" in edu.columns:
        edu["cv_key"] = _a_str_limpio(edu["cv"])
        edu = edu[edu["cv_key"] != ""]
        c_edu = edu.groupby("cv_key").size().reset_index(name="total_educaciones")
        base = base.merge(c_edu, left_on="cv_id", right_on="cv_key", how="left").drop(columns=["cv_key"])

        col_grado = next((c for c in ["degree", "level", "educationLevel", "title"] if c in edu.columns), None)
        if col_grado:
            g_edu = (
                edu.dropna(subset=[col_grado])
                .assign(grado_limpio=lambda d: d[col_grado].astype(str).str.strip())
                .query("grado_limpio != '' and grado_limpio != 'None'")
                .drop_duplicates(subset=["cv_key"])[["cv_key", "grado_limpio"]]
                .rename(columns={"grado_limpio": "nivel_educativo"})
            )
            base = base.merge(g_edu, left_on="cv_id", right_on="cv_key", how="left").drop(columns=["cv_key"])
        else:
            base["nivel_educativo"] = "Sin dato"
    else:
        base["total_educaciones"] = 0
        base["nivel_educativo"] = "Sin dato"
    base["total_educaciones"] = base["total_educaciones"].fillna(0).astype(int)
    base["nivel_educativo"] = base["nivel_educativo"].fillna("Sin dato")

    # Skills (conteo + lista)
    skills = datos.get("skills", pd.DataFrame()).copy()
    if not skills.empty and "cv" in skills.columns:
        skills["cv_key"] = _a_str_limpio(skills["cv"])
        skills = skills[skills["cv_key"] != ""]
        c_sk = skills.groupby("cv_key").size().reset_index(name="total_skills")
        base = base.merge(c_sk, left_on="cv_id", right_on="cv_key", how="left").drop(columns=["cv_key"])

        col_nom_sk = next((c for c in ["name", "skill", "title"] if c in skills.columns), None)
        if col_nom_sk:
            l_sk = (
                skills.groupby("cv_key")[col_nom_sk]
                .apply(lambda s: ", ".join(s.dropna().astype(str).str.strip().unique()[:15]))
                .reset_index(name="lista_skills")
            )
            base = base.merge(l_sk, left_on="cv_id", right_on="cv_key", how="left").drop(columns=["cv_key"])
        else:
            base["lista_skills"] = ""
    else:
        base["total_skills"] = 0
        base["lista_skills"] = ""
    base["total_skills"] = base["total_skills"].fillna(0).astype(int)
    base["lista_skills"] = base["lista_skills"].fillna("")

    # Idiomas (conteo + lista + idioma principal)
    langs = datos.get("languages", pd.DataFrame()).copy()
    if not langs.empty and "user" in langs.columns:
        langs["u_key"] = _a_str_limpio(langs["user"])
        langs = langs[langs["u_key"] != ""]
        c_lg = langs.groupby("u_key").size().reset_index(name="total_idiomas")
        base = base.merge(c_lg, left_on="user_id", right_on="u_key", how="left").drop(columns=["u_key"])

        col_nom_lg = next((c for c in ["name", "language"] if c in langs.columns), None)
        if col_nom_lg:
            l_lg = (
                langs.groupby("u_key")[col_nom_lg]
                .apply(lambda s: ", ".join(s.dropna().astype(str).str.strip().unique()[:10]))
                .reset_index(name="lista_idiomas")
            )
            base = base.merge(l_lg, left_on="user_id", right_on="u_key", how="left").drop(columns=["u_key"])
        else:
            base["lista_idiomas"] = ""
    else:
        base["total_idiomas"] = 0
        base["lista_idiomas"] = ""
    base["total_idiomas"] = base["total_idiomas"].fillna(0).astype(int)
    base["lista_idiomas"] = base["lista_idiomas"].fillna("")

    # Colecciones 1:N por usuario
    for nombre_tabla, col_fk, col_salida in [
        ("user_events", "userId", "total_eventos_plataforma"),
        ("courseenrollments", "user", "total_cursos"),
        ("quizresults", "user", "total_quizzes"),
        ("aiconversations", "user", "total_chats_ia"),
        ("employabilities", "user", "total_analisis_empleabilidad"),
        ("applications", "applicant", "total_postulaciones"),
        ("payments", "userId", "total_pagos"),
    ]:
        df_sub = datos.get(nombre_tabla, pd.DataFrame())
        if not df_sub.empty and col_fk in df_sub.columns:
            conteo = (
                df_sub.assign(u_key=_a_str_limpio(df_sub[col_fk]))
                .query("u_key != ''")
                .groupby("u_key")
                .size()
                .reset_index(name=col_salida)
            )
            base = base.merge(conteo, left_on="user_id", right_on="u_key", how="left").drop(columns=["u_key"])
        else:
            base[col_salida] = 0
        base[col_salida] = base[col_salida].fillna(0).astype(int)

    # Créditos disponibles
    creds = datos.get("usercredits", pd.DataFrame()).copy()
    col_user_cred = next((c for c in ["userId", "user"] if c in creds.columns), None)
    if not creds.empty and col_user_cred:
        creds["u_key"] = _a_str_limpio(creds[col_user_cred])
        col_val_cred = next(
            (c for c in ["creditsAmount", "credits", "balance", "amount", "availableCredits"] if c in creds.columns),
            None,
        )
        if col_val_cred:
            creds["creditos_disponibles"] = pd.to_numeric(creds[col_val_cred], errors="coerce").fillna(0).astype(int)
            c_cr = creds.groupby("u_key", as_index=False)["creditos_disponibles"].sum()
            base = base.merge(c_cr, left_on="user_id", right_on="u_key", how="left").drop(columns=["u_key"])
        else:
            base["creditos_disponibles"] = 0
    else:
        base["creditos_disponibles"] = 0
    base["creditos_disponibles"] = base["creditos_disponibles"].fillna(0).astype(int)


    base["es_pagador"] = base["total_pagos"] > 0
    base["estado_empleabilidad"] = base["total_analisis_empleabilidad"].apply(
        lambda x: "Evaluado" if x > 0 else "No evaluado"
    )

    puntos = (
        base["tiene_cv"].astype(int) * 25
        + (base["carrera"] != "No especificada").astype(int) * 15
        + (base["total_experiencias"] > 0).astype(int) * 20
        + (base["total_educaciones"] > 0).astype(int) * 15
        + (base["total_skills"] > 0).astype(int) * 15
        + (base["total_idiomas"] > 0).astype(int) * 10
    )
    base["pct_perfil_completado"] = puntos.clip(0, 100)


    # --- CICLO DEL POSTULANTE (Reconstrucción multi-colección validada) ---
    fuentes_actividad = [
        ("user_events", "userId"),
        ("applications", "applicant"),
        ("aimessages", "user"),
        ("creditoperations", "userId"),
        ("courseenrollments", "user"),
        ("savedjobs", "user"),
    ]

    eventos_unificados = []
    for tabla_act, col_fk_act in fuentes_actividad:
        df_act = datos.get(tabla_act, pd.DataFrame())
        if not df_act.empty and col_fk_act in df_act.columns and "createdAt" in df_act.columns:
            tmp = pd.DataFrame({
                "u_key": _a_str_limpio(df_act[col_fk_act]),
                "fecha": pd.to_datetime(df_act["createdAt"], errors="coerce", utc=True),
            })
            # Limpieza técnica: filtrar registros sin user_id válido ni fecha válida
            tmp = tmp[(tmp["u_key"] != "") & (tmp["u_key"] != "None") & (tmp["u_key"] != "nan") & tmp["fecha"].notna()]
            if not tmp.empty:
                eventos_unificados.append(tmp)

    if eventos_unificados:
        df_eventos_all = pd.concat(eventos_unificados, ignore_index=True)
        df_eventos_all["dia_str"] = df_eventos_all["fecha"].dt.strftime("%Y-%m-%d")

        resumen_ciclo = (
            df_eventos_all.groupby("u_key", as_index=False)
            .agg(
                ultima_actividad=("fecha", "max"),
                dias_distintos_actividad=("dia_str", "nunique"),
                total_acciones_ciclo=("fecha", "count"),
            )
        )
        base = base.merge(resumen_ciclo, left_on="user_id", right_on="u_key", how="left").drop(columns=["u_key"])
    else:
        base["ultima_actividad"] = pd.NaT
        base["dias_distintos_actividad"] = 0
        base["total_acciones_ciclo"] = 0

    base["dias_distintos_actividad"] = base["dias_distintos_actividad"].fillna(0).astype(int)
    base["total_acciones_ciclo"] = base["total_acciones_ciclo"].fillna(0).astype(int)

    ahora_utc = datetime.now(timezone.utc)
    hace_30_dias = ahora_utc - timedelta(days=30)
    hace_7_dias = ahora_utc - timedelta(days=7)

    base["activo_7d"] = base["ultima_actividad"].notna() & (base["ultima_actividad"] >= hace_7_dias)
    base["activo_30d"] = base["ultima_actividad"].notna() & (base["ultima_actividad"] >= hace_30_dias)
    base["es_frecuente_30d"] = base["activo_30d"] & (base["dias_distintos_actividad"] >= 3)

    def _clasificar_etapa_ciclo(row: pd.Series) -> str:
        if row["total_acciones_ciclo"] == 0 or pd.isna(row["ultima_actividad"]):
            return "1. Desconocido / Sin acción"
        if row["ultima_actividad"] < hace_30_dias:
            return "2. Inactivo / Dormido (>30d)"
        if row["dias_distintos_actividad"] >= 3:
            return "4. Usuario Frecuente (<=30d y >=3d)"
        return "3. Usuario Activo (<=30d y 1-2d)"

    base["etapa_ciclo"] = base.apply(_clasificar_etapa_ciclo, axis=1)

    return base


def extraer_top_coleccion_filtrada(
    datos: Dict[str, pd.DataFrame],
    df_filtrado: pd.DataFrame,
    nombre_coleccion: str,
    col_llave_sub: str,
    col_llave_base: str,
    columnas_candidatas_etiqueta: list[str],
    top_n: int = 10,
) -> pd.DataFrame:
    """Extrae el Top N de una colección 1:N (skills, idiomas, eventos) acotado a los usuarios filtrados."""
    sub = datos.get(nombre_coleccion, pd.DataFrame()).copy()
    if sub.empty or df_filtrado.empty or col_llave_sub not in sub.columns or col_llave_base not in df_filtrado.columns:
        return pd.DataFrame(columns=["etiqueta", "cantidad"])

    col_etiqueta = next((c for c in columnas_candidatas_etiqueta if c in sub.columns), None)
    if not col_etiqueta:
        return pd.DataFrame(columns=["etiqueta", "cantidad"])

    llaves_validas = set(_a_str_limpio(df_filtrado[col_llave_base])) - {""}
    sub["k"] = _a_str_limpio(sub[col_llave_sub])
    sub = sub[sub["k"].isin(llaves_validas)]
    if sub.empty:
        return pd.DataFrame(columns=["etiqueta", "cantidad"])

    sub["etiqueta"] = sub[col_etiqueta].fillna("").astype(str).str.strip()
    sub = sub[(sub["etiqueta"] != "") & (sub["etiqueta"] != "None")]
    if sub.empty:
        return pd.DataFrame(columns=["etiqueta", "cantidad"])

    return (
        sub.groupby("etiqueta", as_index=False)
        .size()
        .rename(columns={"size": "cantidad"})
        .sort_values("cantidad", ascending=False)
        .head(top_n)
    )