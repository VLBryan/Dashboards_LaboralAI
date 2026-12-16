"""Extracción histórica completa desde MongoDB y caché en memoria para Postulantes."""

from __future__ import annotations

from typing import Dict, Optional

import pandas as pd
import streamlit as st

from cache import invalidar_cache_modulo, registrar_actualizacion_memoria
from config import CACHE_TTL_SECONDS, DB_NAME
from mongodb import get_collection_df, get_mongo_client, safe_merge

MODULO_KEY = "postulantes"


def build_postulantes(
    db_name: str = DB_NAME,
    mongo_uri: Optional[str] = None,
) -> Dict[str, pd.DataFrame]:
    """Consulta MongoDB (histórico completo) y retorna los DataFrames del módulo Postulantes."""
    with get_mongo_client(mongo_uri) as client:
        # 1. Usuarios base (histórico completo)
        usuarios = get_collection_df(
            client,
            db_name=db_name,
            coll_name="users",
            query={},
            projection={
                "firstName": 1,
                "lastName": 1,
                "email": 1,
                "isActive": 1,
                "invitationCode": 1,
                "role": 1,
                "createdAt": 1,
                "updatedAt": 1,
            },
        )

        # 2. CVs (relación 1 a 1 con usuario)
        cvs = get_collection_df(
            client,
            db_name=db_name,
            coll_name="cvs",
            projection={
                "user": 1,
                "profession": 1,
                "professionalArea": 1,
                "area": 1,
                "summary": 1,
                "modalidad": 1,
                "disponibilidad": 1,
                "location": 1,
                "rubros": 1,
            },
        )
        if not cvs.empty and "user" in cvs.columns:
            cvs = cvs.drop_duplicates(subset=["user"])

        usuarios_base = safe_merge(usuarios, cvs, left_on="_id", right_on="user", how="left")

        # 3. Colecciones de perfil, actividad, métricas, ficha individual y Desafío 1
        work_exp = get_collection_df(client, db_name=db_name, coll_name="workexperiences")
        educations = get_collection_df(client, db_name=db_name, coll_name="educations")
        skills = get_collection_df(client, db_name=db_name, coll_name="skills")
        languages = get_collection_df(client, db_name=db_name, coll_name="languages")
        events = get_collection_df(client, db_name=db_name, coll_name="user_events")
        courses = get_collection_df(client, db_name=db_name, coll_name="courseenrollments")
        quizzes = get_collection_df(client, db_name=db_name, coll_name="quizresults")
        ai_chats = get_collection_df(client, db_name=db_name, coll_name="aiconversations")
        employabilities = get_collection_df(client, db_name=db_name, coll_name="employabilities")
        credits_df = get_collection_df(client, db_name=db_name, coll_name="usercredits")
        applications = get_collection_df(client, db_name=db_name, coll_name="applications")
        payments = get_collection_df(client, db_name=db_name, coll_name="payments")
        profiles = get_collection_df(client, db_name=db_name, coll_name="candidate_profiles")
        saved_jobs = get_collection_df(client, db_name=db_name, coll_name="savedjobs")
        credit_ops = get_collection_df(client, db_name=db_name, coll_name="creditoperations")
        ai_messages = get_collection_df(client, db_name=db_name, coll_name="aimessages")

        # Colecciones para Desafío 1 (Demanda de mercado vs. prioridad de cursos)
        jobs_df = get_collection_df(
            client,
            db_name=db_name,
            coll_name="jobs",
            projection={"title": 1, "department": 1, "modality": 1, "status": 1, "createdAt": 1},
        )
        jobs_puente = get_collection_df(client, db_name=db_name, coll_name="jobs_puestos_requisitos")
        jobs_reqs = get_collection_df(client, db_name=db_name, coll_name="jobs_requisitos")

    return {
        "usuarios_base": usuarios_base,
        "workexperiences": work_exp,
        "educations": educations,
        "skills": skills,
        "languages": languages,
        "user_events": events,
        "courseenrollments": courses,
        "quizresults": quizzes,
        "aiconversations": ai_chats,
        "employabilities": employabilities,
        "usercredits": credits_df,
        "applications": applications,
        "payments": payments,
        "candidate_profiles": profiles,
        "savedjobs": saved_jobs,
        "creditoperations": credit_ops,
        "aimessages": ai_messages,
        "jobs": jobs_df,
        "jobs_puestos_requisitos": jobs_puente,
        "jobs_requisitos": jobs_reqs,
    }


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner="Cargando histórico completo de Postulantes...")
def cargar_postulantes(db_name: str = DB_NAME) -> Dict[str, pd.DataFrame]:
    """Obtiene Postulantes desde MongoDB y los mantiene cacheados en memoria."""
    df = build_postulantes(db_name=db_name)
    registrar_actualizacion_memoria(MODULO_KEY)
    return df


def actualizar_cache_postulantes() -> None:
    """Limpia la caché en memoria de Postulantes para forzar relectura desde MongoDB."""
    invalidar_cache_modulo(cargar_postulantes, modulo=MODULO_KEY)