"""Seguimiento agregado y anónimo de programas. No realiza consultas ni escribe datos."""
import ast
import hashlib
import re
import unicodedata

import pandas as pd
import plotly.express as px
import streamlit as st

AZUL = '#087CFA'
TURQUESA = '#008F97'


def _texto(valor):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(valor).casefold())
                   if not unicodedata.combining(c)).strip()


def _ids(serie):
    return serie.astype('string').str.strip().replace('', pd.NA)


def _evidencia(serie):
    numerico = pd.to_numeric(serie, errors='coerce').gt(0).fillna(False)
    return numerico | serie.astype('string').str.casefold().isin(['true', 'si', 'sí'])


def _elementos(valor):
    if isinstance(valor, list):
        return [str(x).strip() for x in valor if str(x).strip()]
    if not isinstance(valor, str) or not valor.strip():
        return []
    if valor.strip().startswith('['):
        try:
            resultado = ast.literal_eval(valor)
            if isinstance(resultado, list):
                return _elementos(resultado)
        except (ValueError, SyntaxError):
            pass
    return [valor.strip()]


def preparar_programa(tablas, participante=None):
    """Contar personas únicas. El denominador conserva integrantes sin actividad."""
    maestro = tablas['Participantes'].copy()
    maestro['user_id'] = _ids(maestro['user_id'])
    if maestro['user_id'].isna().any() or maestro['user_id'].duplicated().any():
        raise ValueError('El maestro requiere identificadores de participante completos y únicos.')
    if participante is not None:
        maestro = maestro.loc[maestro['user_id'].eq(participante)].copy()
    ids = set(maestro['user_id'])
    actividad = tablas['Actividad'].copy()
    actividad['user_id'] = _ids(actividad['user_id'])
    actividad['fecha'] = pd.to_datetime(actividad['fecha'], errors='coerce')
    actividad = actividad.loc[actividad['user_id'].isin(ids)].copy()
    actividad_fechada = actividad.dropna(subset=['fecha']).copy()
    if actividad_fechada.empty:
        semanal = pd.DataFrame(columns=['Semana', 'Participantes'])
    else:
        actividad_fechada['Semana'] = actividad_fechada['fecha'].dt.to_period('W-SUN').dt.start_time
        serie = actividad_fechada.groupby('Semana')['user_id'].nunique()
        semanas = pd.date_range(serie.index.min(), serie.index.max(), freq='W-MON')
        semanal = serie.reindex(semanas, fill_value=0).rename_axis('Semana').reset_index(name='Participantes')

    nombres = {'ikigai': 'Autoconocimiento', 'ikigai_resultado': 'Resultado de autoconocimiento',
               'eventos': 'Eventos de plataforma', 'evaluaciones': 'Evaluaciones',
               'chatbot_mensajes': 'Asistente IA', 'chatbot_conversaciones': 'Asistente IA',
               'compatibilidad': 'Compatibilidad', 'cursos': 'Cursos', 'alertas': 'Alertas de empleo'}
    actividad['Funcionalidad'] = actividad['funcionalidad'].map(nombres).fillna(actividad['funcionalidad'])
    usos = actividad.dropna(subset=['Funcionalidad']).groupby('Funcionalidad')['user_id'].nunique().reset_index(name='Participantes')

    componentes = [('CV', 'tiene_cv'), ('Educación', 'educaciones'), ('Experiencia', 'experiencias'),
                   ('Habilidades técnicas', 'hard_skills'), ('Habilidades personales', 'soft_skills')]
    perfil = pd.DataFrame([(nombre, int(_evidencia(maestro[campo]).sum())) for nombre, campo in componentes], columns=['Componente', 'Participantes'])
    ikigai = pd.DataFrame([(nombre, int(_evidencia(maestro[campo]).sum())) for nombre, campo in
                          [('Iniciado', 'ikigai_iniciado'), ('Completado', 'ikigai_completado'), ('Con resultado', 'ikigai_resultado')]], columns=['Evidencia', 'Participantes'])

    skills = tablas['Skills'].copy()
    skills['user_id'] = _ids(skills['user_id'])
    skills = skills.loc[skills['user_id'].isin(ids)].copy()
    skills['name'] = skills['name'].astype('string').str.strip().replace('', pd.NA)
    skills = skills.dropna(subset=['name'])
    skills['clave'] = skills['name'].map(_texto).str.replace(r'\s+', ' ', regex=True)
    # Canonizar variantes frecuentes sin agrupar habilidades distintas por semejanza.
    alias = {'microsoft excel': 'excel', 'ms excel': 'excel', 'powerbi': 'power bi', 'microsoft power bi': 'power bi',
             'comunicacion efectiva': 'comunicacion', 'trabajo colaborativo': 'trabajo en equipo'}
    skills['clave'] = skills['clave'].replace(alias)
    skills['tipo_normalizado'] = skills['tipo_normalizado'].map(_texto)
    etiquetas = skills.groupby('clave')['name'].first().to_dict()
    etiquetas.update({'excel': 'Excel', 'power bi': 'Power BI', 'comunicacion': 'Comunicación', 'trabajo en equipo': 'Trabajo en equipo'})
    habilidades = skills.groupby(['tipo_normalizado', 'clave'])['user_id'].nunique().reset_index(name='Participantes')
    habilidades['Habilidad'] = habilidades['clave'].map(etiquetas)

    areas = tablas['Ikigai_Perfil'].copy()
    areas['user_id'] = _ids(areas['user_id'])
    areas = areas.loc[areas['user_id'].isin(ids)]
    pares = [(uid, valor) for _, fila in areas.iterrows() for uid in [fila['user_id']]
             for valor in _elementos(fila['areas_trabajo_sugeridas'])]
    afinidad = pd.DataFrame(pares, columns=['user_id', 'Área sugerida'])
    if not afinidad.empty:
        afinidad['clave'] = afinidad['Área sugerida'].map(_texto)
        etiquetas_area = afinidad.groupby('clave')['Área sugerida'].first()
        afinidad = afinidad.groupby('clave')['user_id'].nunique().reset_index(name='Participantes')
        afinidad['Área sugerida'] = afinidad['clave'].map(etiquetas_area)
    else:
        afinidad = pd.DataFrame(columns=['Área sugerida', 'Participantes'])

    compat = tablas['Compatibilidad'].copy()
    compat['userId'] = _ids(compat['userId'])
    compat = compat.loc[compat['userId'].isin(ids)].drop_duplicates('_id')
    compat['Porcentaje'] = pd.to_numeric(compat['compatibilityPercentage'], errors='coerce')
    porcentajes = compat.loc[compat['Porcentaje'].between(0, 100)].copy()
    evaluaciones = _evidencia(maestro['evaluaciones_resultados']) | _evidencia(maestro['evaluaciones_registros'])
    return dict(maestro=maestro, actividad=actividad, semanal=semanal, usos=usos, perfil=perfil,
                ikigai=ikigai, habilidades=habilidades, afinidad=afinidad, compat=compat,
                porcentajes=porcentajes, total=len(maestro), activos=actividad['user_id'].nunique(),
                cv=int(_evidencia(maestro['tiene_cv']).sum()), evaluados=int(evaluaciones.sum()),
                completaron=int(_evidencia(maestro['ikigai_completado']).sum()))


def _barras(tabla, etiqueta, titulo, color=AZUL, top=10):
    tabla = tabla.sort_values(['Participantes', etiqueta], ascending=[False, True]).head(top).iloc[::-1]
    fig = px.bar(tabla, x='Participantes', y=etiqueta, orientation='h', text='Participantes', title=titulo)
    fig.update_traces(marker_color=color, textposition='outside', cliponaxis=False)
    fig.update_xaxes(dtick=1 if tabla['Participantes'].max() < 10 else None, rangemode='tozero')
    return fig


def mostrar_seguimiento_programas(mostrar, tarjeta, numero):
    from src.empresas.cargar_datos import cargar_programa_bcp
    st.selectbox('Programa', ['BCP · participantes del programa original'], key='programas_selector')
    st.caption('El programa tiene su propio universo: los filtros de ofertas de arriba no recortan a sus participantes. Fuente: corte publicado por el dashboard BCP original; no es una lectura en vivo de MongoDB.')
    if st.button('Volver a consultar la fuente del programa', key='programas_refrescar'):
        cargar_programa_bcp.clear()
    try:
        tablas = cargar_programa_bcp()
        completo = preparar_programa(tablas)
    except Exception:
        st.error('No se pudo cargar o validar la fuente BCP. No se muestran ceros como sustituto. Comprueba Internet y que openpyxl esté instalado.')
        return
    fechas = pd.to_datetime(tablas['Actividad']['fecha'], errors='coerce').dropna()
    if not fechas.empty:
        st.caption(f"Seguimiento disponible: {fechas.min():%d/%m/%Y} — {fechas.max():%d/%m/%Y}. Se incluye toda la evidencia del archivo. La última fecha de actividad no acredita el cierre del programa.")
    maestro = completo['maestro']
    codigos = {uid: 'Participante ' + hashlib.sha256(str(uid).encode()).hexdigest()[:10].upper() for uid in maestro['user_id']}
    elegido = st.selectbox('Detalle del participante', [None] + sorted(codigos, key=codigos.get),
                          format_func=lambda x: 'Todo el grupo' if x is None else codigos[x], key='programas_participante')
    r = completo if elegido is None else preparar_programa(tablas, elegido)
    tarjetas = [('Participantes', r['total'], 'Integrantes de la selección'),
                ('Con actividad registrada', r['activos'], 'Personas únicas con evidencia de uso'),
                ('Con CV', r['cv'], 'Evidencia consolidada del archivo'),
                ('Autoconocimiento completado', r['completaron'], 'Personas únicas'),
                ('Con evaluaciones', r['evaluados'], 'Personas únicas con registros o resultados')]
    for columna, (titulo, valor, nota) in zip(st.columns(5), tarjetas):
        with columna: tarjeta(titulo, numero(valor), nota, TURQUESA)

    a,b = st.columns(2)
    with a:
        if r['semanal'].empty:
            st.info('Sin actividad fechada para construir la evolución semanal.')
        else:
            fig = px.line(r['semanal'], x='Semana', y='Participantes', markers=True, text='Participantes', title='Participación por semana')
            fig.update_traces(line_color=AZUL, textposition='top center')
            fig.update_yaxes(dtick=1 if r['semanal']['Participantes'].max() < 10 else None, rangemode='tozero')
            mostrar(fig, 'programas_semanal', alto=350, margen=65)
        st.caption('Personas únicas por semana; una persona puede aparecer en varias semanas. Las semanas sin registros intermedias se muestran con cero.')
    with b:
        if r['usos'].empty: st.info('Sin evidencia de uso de funcionalidades en esta selección.')
        else: mostrar(_barras(r['usos'], 'Funcionalidad', 'Uso de funcionalidades', TURQUESA), 'programas_usos', alto=350, margen=185)
        st.caption('Personas únicas por funcionalidad, no cantidad de clics. Mensajes y conversaciones del asistente se cuentan juntos sin duplicar participantes.')
    a,b = st.columns(2)
    with a:
        mostrar(_barras(r['perfil'], 'Componente', 'Desarrollo del perfil profesional'), 'programas_perfil', alto=350, margen=160)
        st.caption('Cada componente cuenta evidencia disponible en el corte. Una persona puede tener varios componentes; no son etapas de un embudo.')
    with b:
        mostrar(_barras(r['ikigai'], 'Evidencia', 'Avance en autoconocimiento', TURQUESA), 'programas_ikigai', alto=350, margen=145)
        st.caption('Iniciar, completar y tener resultado son evidencias diferentes y pueden corresponder a una misma persona.')
    a,b = st.columns(2)
    for columna,tipo,titulo,clave,color in [(a,'hard','Habilidades técnicas del grupo','programas_hard',AZUL), (b,'soft','Habilidades personales del grupo','programas_soft',TURQUESA)]:
        with columna:
            datos = r['habilidades'].loc[r['habilidades']['tipo_normalizado'].eq(tipo)]
            if datos.empty: st.info('Sin habilidades registradas de este tipo en la selección.')
            else: mostrar(_barras(datos, 'Habilidad', titulo, color), clave, alto=410, margen=190)
            st.caption('Hasta diez habilidades; personas únicas por habilidad. Se agrupan equivalencias explícitas, mayúsculas y tildes.')
    a,b = st.columns(2)
    with a:
        if r['afinidad'].empty: st.info('Sin áreas sugeridas de autoconocimiento para esta selección.')
        else: mostrar(_barras(r['afinidad'], 'Área sugerida', 'Áreas de afinidad profesional'), 'programas_afinidad', alto=360, margen=180)
        st.caption('Áreas sugeridas por el proceso de autoconocimiento. No representan contrataciones ni postulaciones.')
    with b:
        if r['porcentajes'].empty: st.info('No hay porcentajes válidos de compatibilidad registrados para esta selección.')
        else:
            fig = px.histogram(r['porcentajes'], x='Porcentaje', nbins=10, title='Compatibilidad registrada con ofertas', color_discrete_sequence=[TURQUESA])
            fig.update_xaxes(range=[0,100], title='Compatibilidad (%)')
            fig.update_yaxes(title='Análisis registrados', dtick=1)
            mostrar(fig, 'programas_compatibilidad', alto=360, margen=65)
        st.caption(f"{len(r['compat'])} análisis registrados; {len(r['porcentajes'])} con porcentaje válido. Cada análisis puede corresponder a una oferta distinta; no mide probabilidad de contratación.")
    with st.expander('Consultar avance por participante'):
        detalle = r['maestro'][['user_id', 'tiene_cv', 'ikigai_completado', 'evaluaciones_registros', 'hard_skills', 'soft_skills']].copy()
        detalle['user_id'] = detalle['user_id'].map(codigos)
        detalle = detalle.rename(columns={'user_id':'Participante','tiene_cv':'Con CV','ikigai_completado':'Autoconocimiento completado','evaluaciones_registros':'Registros de evaluación','hard_skills':'Habilidades técnicas registradas','soft_skills':'Habilidades personales registradas'})
        st.dataframe(detalle, hide_index=True, use_container_width=True)
        st.caption('Códigos anónimos para explorar el avance sin mostrar nombres, correos, teléfonos ni documentos personales.')
    st.caption('Fuente: archivos del programa original BCP. Esta cohorte todavía no está asociada automáticamente a una empresa del catálogo; no se infiere esa relación por el nombre.')
