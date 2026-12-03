"""Consultas MongoDB y caché exclusivamente en memoria para Empresas.
Las transformaciones no consultan MongoDB. Devuelve un diccionario de tablas.
"""
from __future__ import annotations
from typing import Optional
import pandas as pd
import streamlit as st
from cache import invalidar_cache_modulo, registrar_actualizacion_memoria
from config import DB_NAME, CACHE_TTL_SECONDS
from mongodb import get_mongo_client
from src.empresas.transformaciones import (
    limpiar_empresas,
    limpiar_organizaciones,
    cruzar_usuarios_organizaciones,
    cruzar_miembros_organizaciones,
    cruzar_talentos_organizaciones,
    cruzar_creditos_organizaciones,
    cruzar_transacciones_organizaciones,
    cruzar_transacciones_talentos,
    cruzar_auditoria_organizaciones,
    limpiar_ofertas,
    cruzar_ofertas_empresas,
    limpiar_postulaciones,
    cruzar_postulaciones_ofertas,
    agregar_conteo_postulaciones,
    limpiar_solicitantes,
    cruzar_postulaciones_solicitantes,
    cruzar_ofertas_requisitos,
    cruzar_ofertas_categorias,
    cruzar_membresias_empresas,
    cruzar_retos_empresas,
    cruzar_preguntas_empresas,
    cruzar_invitaciones_seleccion,
    preparar_niveles_laborales,
    comparar_niveles_ofertas,
    unificar_nivel_ofertas,
    validar_tablas_constructor,
    obtener_periodo_seis_meses,
    filtrar_por_periodo,
    recalcular_postulaciones_por_oferta,
    preparar_datos_periodo,
    preparar_requisitos,
    preparar_puestos_requisitos,
    preparar_categorias,
    preparar_catalogo_empresas,
    preparar_usuarios_empresas,
    preparar_retos,
    preparar_preguntas_seleccion,
    preparar_invitaciones_seleccion,
    preparar_taxonomias,
)

MODULO_KEY = "empresas"

def _leer_empresas(mongo_uri, db_name):
    """Leer los campos analíticos de las empresas registradas."""
    campos = ['_id', 'businessName', 'name', 'country', 'region', 'city', 'industry', 'employeeCount', 'companyType', 'isActive', 'verificationStatus', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['companies'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_organizaciones(mongo_uri, db_name):
    """Leer los campos analíticos de las organizaciones."""
    campos = ['_id', 'businessName', 'name', 'cohortName', 'country', 'region', 'city', 'industry', 'sector', 'employeeCount', 'type', 'status', 'verificationStatus', 'creditsAvailablePool', 'creditsContracted', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['organizations'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_usuarios_organizaciones(mongo_uri, db_name):
    """Leer usuarios administrativos sin contraseñas ni contactos."""
    campos = ['_id', 'organizationId', 'role', 'status', 'emailVerified', 'createdAt', 'updatedAt', 'lastAccessAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['organization_users'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_miembros_organizaciones(mongo_uri, db_name):
    """Leer membresías sin correos ni tokens de invitación."""
    campos = ['_id', 'organizationId', 'userId', 'role', 'status', 'type', 'createdAt', 'updatedAt', 'lastAccessAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['organization_members'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_talentos_organizaciones(mongo_uri, db_name):
    """Leer participantes sin nombres ni correos personales."""
    campos = ['_id', 'organizationId', 'userId', 'program', 'status', 'creditsAssigned', 'creditsUsed', 'lastUsedAt', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['organization_talents'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_creditos_organizaciones(mongo_uri, db_name):
    """Leer los registros de créditos de organizaciones."""
    campos = ['_id', 'organizationId', 'assignedCredits', 'availableCredits', 'totalCredits', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['organization_credits'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_transacciones_organizaciones(mongo_uri, db_name):
    """Leer movimientos de créditos sin nombres de participantes."""
    campos = ['_id', 'organizationId', 'talentId', 'operationId', 'credits', 'tool', 'type', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['organization_credit_transactions'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_auditoria_organizaciones(mongo_uri, db_name):
    """Leer acciones de auditoría sin descargar metadata."""
    campos = ['_id', 'organizationId', 'actorId', 'targetUserId', 'action', 'createdAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['organization_audit_logs'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_ofertas(mongo_uri, db_name):
    """Leer los campos analíticos de las ofertas laborales."""
    campos = ['_id', 'companyId', 'companyName', 'externalCompanyName', 'normalizedCompanyName', 'isExternalOffer', 'title', 'categoryIds', 'allCategories', 'department', 'geographicDepartment', 'country', 'province', 'district', 'location', 'modality', 'jobType', 'jobLevel', 'status', 'salaryMin', 'salaryMax', 'currency', 'isSalaryVisible', 'requirements', 'createdAt', 'updatedAt', 'publishUntil', 'vacancies', 'skills', 'professionalArea']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['jobs'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_postulaciones(mongo_uri, db_name):
    """Leer postulaciones sin nombres, teléfonos ni archivos de CV."""
    campos = ['_id', 'job', 'applicant', 'user', 'applicationStatus', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['applications'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_solicitantes(mongo_uri, db_name):
    """Leer identificadores y fechas de applicants, sin correos."""
    campos = ['_id', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['applicants'].find({}, proyeccion))
    return pd.DataFrame(documentos).reindex(columns=campos)

def cargar_requisitos(mongo_uri, db_name):
    """Leer el catálogo de requisitos."""
    campos = ['_id', 'req_id', 'text', 'type', 'categoria_detectada', 'nivel_conocimiento']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['jobs_requisitos'].find({}, proyeccion))
    return preparar_requisitos(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_puestos_requisitos(mongo_uri, db_name):
    """Leer los vínculos entre ofertas y requisitos."""
    campos = ['_id', 'puesto_id', 'req_id']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['jobs_puestos_requisitos'].find({}, proyeccion))
    return preparar_puestos_requisitos(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_categorias(mongo_uri, db_name):
    """Leer y preparar el catálogo de categorías laborales."""
    campos = ['_id', 'name', 'normalizedName', 'shortName', 'slug', 'isActive', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['job_categories'].find({}, proyeccion))
    return preparar_categorias(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_catalogo_empresas(mongo_uri, db_name):
    """Leer el catálogo de empleadores y sus alias."""
    campos = ['_id', 'name', 'normalizedName', 'aliases', 'normalizedAliases', 'isActive', 'validationStatus', 'usageCount', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['company_catalog'].find({}, proyeccion))
    return preparar_catalogo_empresas(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_usuarios_empresas(mongo_uri, db_name):
    """Leer usuarios de empresa sin nombres, correos ni contraseñas."""
    campos = ['_id', 'memberships', 'verificationStatus', 'isEmailVerified', 'termsAccepted', 'createdAt', 'updatedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['company_users'].find({}, proyeccion))
    return preparar_usuarios_empresas(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_retos(mongo_uri, db_name):
    """Leer los campos analíticos de los retos empresariales."""
    campos = ['_id', 'companyId', 'title', 'status', 'publisherType', 'contextEvent', 'isDeleted', 'createdAt', 'updatedAt', 'publishedAt', 'closedAt', 'deadline']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['challenges'].find({}, proyeccion))
    return preparar_retos(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_preguntas_seleccion(mongo_uri, db_name):
    """Leer los campos analíticos de las preguntas de selección."""
    campos = ['_id', 'companyId', 'type', 'required', 'tags', 'createdAt', 'updatedAt', 'deletedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['killerquestions'].find({}, proyeccion))
    return preparar_preguntas_seleccion(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_invitaciones_seleccion(mongo_uri, db_name):
    """Leer invitaciones sin tokens ni correos de destinatarios."""
    campos = ['_id', 'application', 'job', 'used', 'createdAt', 'updatedAt', 'expiryDate', 'respondedAt']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['killerquestioninvitations'].find({}, proyeccion))
    return preparar_invitaciones_seleccion(pd.DataFrame(documentos).reindex(columns=campos))

def cargar_taxonomias(mongo_uri, db_name):
    """Leer las taxonomías conservando su estructura original."""
    campos = ['_id', 'key', 'levels']
    proyeccion = {campo: 1 for campo in campos}
    with get_mongo_client(mongo_uri) as client:
        documentos = list(client[db_name]['job_taxonomies'].find({}, proyeccion))
    return preparar_taxonomias(pd.DataFrame(documentos).reindex(columns=campos))

def revisar_colecciones_pendientes(mongo_uri, db_name):
    """Registrar colecciones cuyo esquema aún no está validado."""
    nombres = ['organization_credit_operations', 'organization_member_credits', 'organization_legal_change_requests', 'jobplatformschemaclasses', 'challenge_interactions', 'companyreports']
    tablas = {}
    controles = []
    with get_mongo_client(mongo_uri) as client:
        db = client[db_name]
        disponibles = set(db.list_collection_names())
        for nombre in nombres:
            if nombre not in disponibles:
                tablas[nombre] = pd.DataFrame(columns=['_id'])
                controles.append({'coleccion': nombre, 'documentos': pd.NA, 'estado': 'Colección ausente'})
                continue
            documentos = list(db[nombre].find({}, {'_id': 1}))
            tabla = pd.DataFrame(documentos, columns=['_id'])
            tabla['_id'] = tabla['_id'].astype('string')
            tablas[nombre] = tabla
            estado = 'Vacía; esquema pendiente' if tabla.empty else 'Con datos; revisar esquema antes de integrar'
            controles.append({'coleccion': nombre, 'documentos': len(tabla), 'estado': estado})
    return (tablas, pd.DataFrame(controles))

def build_empresas(db_name=DB_NAME, mongo_uri=None):
    """Cargar, limpiar y cruzar los datos del área de Empresas."""
    empresas = limpiar_empresas(_leer_empresas(mongo_uri, db_name))
    catalogo_empresas = cargar_catalogo_empresas(mongo_uri, db_name)
    usuarios_empresas = cargar_usuarios_empresas(mongo_uri, db_name)
    membresias_empresas = cruzar_membresias_empresas(usuarios_empresas, empresas)
    organizaciones = limpiar_organizaciones(cargar_organizaciones(mongo_uri, db_name))
    usuarios_organizaciones = cruzar_usuarios_organizaciones(cargar_usuarios_organizaciones(mongo_uri, db_name), organizaciones)
    miembros_organizaciones = cruzar_miembros_organizaciones(cargar_miembros_organizaciones(mongo_uri, db_name), organizaciones)
    talentos_organizaciones = cruzar_talentos_organizaciones(cargar_talentos_organizaciones(mongo_uri, db_name), organizaciones)
    creditos_organizaciones = cruzar_creditos_organizaciones(cargar_creditos_organizaciones(mongo_uri, db_name), organizaciones)
    transacciones_organizaciones = cruzar_transacciones_organizaciones(cargar_transacciones_organizaciones(mongo_uri, db_name), organizaciones)
    transacciones_organizaciones = cruzar_transacciones_talentos(transacciones_organizaciones, talentos_organizaciones)
    auditoria_organizaciones = cruzar_auditoria_organizaciones(cargar_auditoria_organizaciones(mongo_uri, db_name), organizaciones)
    categorias = cargar_categorias(mongo_uri, db_name)
    taxonomias = cargar_taxonomias(mongo_uri, db_name)
    niveles_laborales = preparar_niveles_laborales(taxonomias)
    ofertas = limpiar_ofertas(cargar_ofertas(mongo_uri, db_name))
    ofertas = unificar_nivel_ofertas(ofertas, niveles_laborales)
    ofertas = cruzar_ofertas_empresas(ofertas, empresas)
    ofertas_categorias = cruzar_ofertas_categorias(ofertas, categorias)
    postulaciones = limpiar_postulaciones(cargar_postulaciones(mongo_uri, db_name))
    solicitantes = limpiar_solicitantes(cargar_solicitantes(mongo_uri, db_name))
    postulaciones = cruzar_postulaciones_solicitantes(postulaciones, solicitantes)
    postulaciones = cruzar_postulaciones_ofertas(postulaciones, ofertas)
    ofertas = agregar_conteo_postulaciones(ofertas, postulaciones)
    requisitos = cargar_requisitos(mongo_uri, db_name)
    relaciones_requisitos = cargar_puestos_requisitos(mongo_uri, db_name)
    ofertas_requisitos = cruzar_ofertas_requisitos(relaciones_requisitos, requisitos, ofertas)
    retos = cruzar_retos_empresas(cargar_retos(mongo_uri, db_name), empresas)
    preguntas_seleccion = cruzar_preguntas_empresas(cargar_preguntas_seleccion(mongo_uri, db_name), empresas)
    invitaciones_seleccion = cruzar_invitaciones_seleccion(cargar_invitaciones_seleccion(mongo_uri, db_name), postulaciones, ofertas)
    tablas_pendientes, control_pendientes = revisar_colecciones_pendientes(mongo_uri, db_name)
    tablas = {'empresas': empresas, 'catalogo_empresas': catalogo_empresas, 'usuarios_empresas': usuarios_empresas, 'membresias_empresas': membresias_empresas, 'organizaciones': organizaciones, 'usuarios_organizaciones': usuarios_organizaciones, 'miembros_organizaciones': miembros_organizaciones, 'talentos_organizaciones': talentos_organizaciones, 'creditos_organizaciones': creditos_organizaciones, 'transacciones_organizaciones': transacciones_organizaciones, 'auditoria_organizaciones': auditoria_organizaciones, 'categorias': categorias, 'taxonomias': taxonomias, 'niveles_laborales': niveles_laborales, 'ofertas': ofertas, 'ofertas_categorias': ofertas_categorias, 'postulaciones': postulaciones, 'solicitantes': solicitantes, 'requisitos': requisitos, 'relaciones_requisitos': relaciones_requisitos, 'ofertas_requisitos': ofertas_requisitos, 'retos': retos, 'preguntas_seleccion': preguntas_seleccion, 'invitaciones_seleccion': invitaciones_seleccion, 'control_pendientes': control_pendientes}
    tablas.update(tablas_pendientes)
    return tablas

@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner="Cargando datos de Empresas...")
def cargar_empresas(db_name: str = DB_NAME) -> dict[str, pd.DataFrame]:
    """Mantener las tablas en RAM hasta vencer TTL o invalidar caché."""
    tablas = build_empresas(db_name=db_name)
    registrar_actualizacion_memoria(MODULO_KEY)
    return tablas


def actualizar_cache_empresas() -> None:
    """Forzar una lectura nueva en la próxima llamada al cargador."""
    invalidar_cache_modulo(cargar_empresas, modulo=MODULO_KEY)


# Fuente del programa BCP: versión fija de los mismos archivos del tablero original.
# Se descargan y procesan exclusivamente en RAM; no se exportan datos personales.
BCP_FUENTE_COMMIT = "e3d996cf1fc14ea76cd874cfb51b24680532049b"
BCP_FUENTE_URL = ("https://raw.githubusercontent.com/karensoplopuco/"
                  "Dashboard-de-postulantes/" + BCP_FUENTE_COMMIT + "/data/indicadores_bcp.xlsx")

def leer_fuente_programa_bcp(contenido):
    """Conservar únicamente campos analíticos; descartar nombres, contactos y CV completos."""
    from io import BytesIO
    campos = {
        "Participantes": ["user_id", "tiene_cv", "educaciones", "experiencias", "hard_skills", "soft_skills", "ikigai_iniciado", "ikigai_completado", "ikigai_resultado", "cursos_inscritos", "evaluaciones_resultados", "evaluaciones_registros", "chatbot_conversaciones", "chatbot_mensajes", "alertas_empleo", "analisis_compatibilidad", "eventos_registrados"],
        "Actividad": ["user_id", "fecha", "funcionalidad"],
        "Skills": ["user_id", "name", "tipo_normalizado"],
        "Ikigai_Perfil": ["user_id", "areas_trabajo_sugeridas"],
        "Compatibilidad": ["_id", "userId", "createdAt", "status", "compatibilityPercentage"],
    }
    with pd.ExcelFile(BytesIO(contenido), engine="openpyxl") as libro:
        if 'Participantes' not in libro.sheet_names:
            raise ValueError('La fuente no contiene un maestro de participantes.')
        tablas={}
        for hoja,columnas in campos.items():
            if hoja in libro.sheet_names:
                tabla=pd.read_excel(libro,sheet_name=hoja,usecols=lambda c:c in columnas).reindex(columns=columnas)
            else: tabla=pd.DataFrame(columns=columnas)
            tablas[hoja]=tabla
    return tablas

@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner="Cargando seguimiento del programa BCP...")
def cargar_programa_bcp():
    """Leer el corte publicado del programa original; caché RAM, sin consultar otro MongoDB."""
    import requests
    respuesta=requests.get(BCP_FUENTE_URL,timeout=(10,45))
    respuesta.raise_for_status()
    return leer_fuente_programa_bcp(respuesta.content)
