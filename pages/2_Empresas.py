from src.empresas import visualizaciones_extra as extra
"""Vista unificada de Empresas: presentación compacta."""
from html import escape
import pandas as pd
import streamlit as st
from src.empresas import cargar_empresas, actualizar_cache_empresas, metricas, graficos
from src.empresas.transformaciones import preparar_datos_periodo, filtrar_seleccion_por_empresa


def numero(valor):
    return f"{int(valor):,}".replace(",", ".")


def tarjeta(etiqueta, valor, nota, color):
    st.markdown(
        f'<div class="empresa-kpi" style="--acento:{color}">'
        f'<div class="empresa-kpi-label">{escape(etiqueta)}</div>'
        f'<div class="empresa-kpi-value">{escape(str(valor))}</div>'
        f'<div class="empresa-kpi-note">{escape(nota)}</div></div>',
        unsafe_allow_html=True,
    )


def seccion(numero_seccion, titulo, descripcion):
    st.markdown(
        f'<div class="empresa-section"><span>{escape(numero_seccion)}</span>'
        f'<div><h2>{escape(titulo)}</h2><p>{escape(descripcion)}</p></div></div>',
        unsafe_allow_html=True,
    )


def mostrar(figura, clave, alto=350, color=None, margen=130):
    figura.update_layout(
        height=alto,
        title=dict(font=dict(size=17, color="#152B50")),
        font=dict(family="Arial, sans-serif", size=11, color="#526483"),
        margin=dict(t=65, b=55, l=margen, r=45),
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
    )
    if color:
        figura.update_traces(marker_color=color)
        # Mantener la categoría de datos ausentes en gris.
        for traza in figura.data:
            if traza.type == "bar" and traza.y is not None:
                etiquetas = [str(x).casefold() for x in traza.y]
                if any(x.startswith("sin ") for x in etiquetas):
                    traza.marker.color = ["#94A3B8" if x.startswith("sin ") else color for x in etiquetas]
    st.plotly_chart(figura, use_container_width=True, theme=None, key=clave,
                    config={"displaylogo": False, "displayModeBar": "hover"})


def mensual(datos, meses):
    return datos.set_index("mes").reindex(meses, fill_value=0).rename_axis("mes").reset_index()


st.sidebar.subheader("Explorar empresas")
if st.sidebar.button("Actualizar datos", key="empresas_actualizar_datos"):
    actualizar_cache_empresas()
    st.rerun()

try:
    tablas = cargar_empresas()
except Exception:
    st.error("No se pudieron cargar los datos. Revisa la conexión local.")
    st.stop()

modo_periodo = st.sidebar.selectbox(
    "Período de análisis",
    ["Todo el historial", "Últimos 6 meses completos"],
    key="empresas_periodo_analisis",
)
seleccion = preparar_datos_periodo(
    tablas,
    modo="todo" if modo_periodo == "Todo el historial" else "seis_meses",
)
disponibles = tablas["empresas"][["_id", "empresa_nombre"]].rename(
    columns={"_id": "empresa_id"}
).dropna(subset=["empresa_id"]).drop_duplicates("empresa_id").sort_values("empresa_nombre")
nombres = disponibles.set_index("empresa_id")["empresa_nombre"].to_dict()
empresa = st.sidebar.selectbox(
    "Empresa registrada", [None] + disponibles["empresa_id"].tolist(),
    format_func=lambda x: "Todas las empresas y empleadores" if x is None else nombres[x],
    key="empresas_filtro_empresa",
)
st.sidebar.caption("Selecciona una empresa registrada o explora todos los empleadores, incluidos los externos.")
seleccion = filtrar_seleccion_por_empresa(seleccion, empresa)

from src.empresas.transformaciones import (
    normalizar_modalidad_oferta, normalizar_region_oferta,
    filtrar_seleccion_por_caracteristicas,
)
contexto_filtros = seleccion["ofertas_contexto"]
modalidades_opciones = sorted(normalizar_modalidad_oferta(contexto_filtros["modality"]).unique().tolist())
regiones_opciones = sorted(normalizar_region_oferta(contexto_filtros["geographicDepartment"]).unique().tolist())
niveles_opciones = sorted(contexto_filtros["nivel_laboral_nombre"].astype("string").fillna("Sin nivel reconocido").unique().tolist())
ids_categoria = {str(valor).strip() for valores in contexto_filtros["categoryIds"] if isinstance(valores, list) for valor in valores}
catalogo_categoria = tablas["categorias"].loc[tablas["categorias"]["_id"].isin(ids_categoria)]
nombres_categoria = catalogo_categoria.set_index("_id")["name"].fillna("Sin nombre").to_dict()
categorias_opciones = sorted(nombres_categoria, key=lambda clave: str(nombres_categoria[clave]))

for clave, opciones in [
    ("empresas_filtro_modalidades", modalidades_opciones),
    ("empresas_filtro_regiones", regiones_opciones),
    ("empresas_filtro_niveles", niveles_opciones),
    ("empresas_filtro_categorias", categorias_opciones),
]:
    if clave in st.session_state:
        st.session_state[clave] = [valor for valor in st.session_state[clave] if valor in opciones]

modalidades_elegidas = st.sidebar.multiselect("Modalidad de la oferta", modalidades_opciones, key="empresas_filtro_modalidades", placeholder="Todas")
regiones_elegidas = st.sidebar.multiselect("Región de la oferta", regiones_opciones, key="empresas_filtro_regiones", placeholder="Todas")
niveles_elegidos = st.sidebar.multiselect("Nivel laboral", niveles_opciones, key="empresas_filtro_niveles", placeholder="Todos")
categorias_elegidas = st.sidebar.multiselect("Categoría profesional", categorias_opciones, format_func=lambda x: nombres_categoria[x], key="empresas_filtro_categorias", placeholder="Todas")

def limpiar_filtros_empresas():
    st.session_state["empresas_filtro_empresa"] = None
    for clave in ["empresas_filtro_modalidades", "empresas_filtro_regiones", "empresas_filtro_niveles", "empresas_filtro_categorias"]:
        st.session_state[clave] = []

st.sidebar.button("Limpiar filtros", on_click=limpiar_filtros_empresas, key="empresas_limpiar_filtros")
st.sidebar.caption("Sin opciones seleccionadas se incluyen todos los valores. Las categorías seleccionadas se combinan entre sí con O; los distintos filtros se combinan con Y.")
seleccion = filtrar_seleccion_por_caracteristicas(
    seleccion, modalidades_elegidas, regiones_elegidas,
    niveles_elegidos, categorias_elegidas,
)

inicio, fin = seleccion["inicio"], seleccion["fin_exclusivo"]
ultimo = fin - pd.Timedelta(days=1)
ofertas, postulaciones = seleccion["ofertas"], seleccion["postulaciones"]
meses = pd.period_range(start=inicio.date(), end=ultimo.date(), freq="M").astype(str)
cobertura = metricas.cobertura_postulaciones(ofertas)

# Los selectores CSS se limitan al contenedor de Empresas.
st.markdown("""
<style>
.st-key-empresas_dashboard {background:#F2F6FF;border-radius:22px;padding:24px;}
.st-key-empresas_dashboard .empresa-hero {background:linear-gradient(115deg,#0047C7,#087CFA 65%,#19B9EC);padding:25px 28px;border-radius:18px;color:white;margin-bottom:20px;}
.st-key-empresas_dashboard .empresa-hero h1 {color:white;font-size:30px;font-weight:800;margin:5px 0 12px;padding:0;letter-spacing:-.6px;}
.st-key-empresas_dashboard .empresa-hero p {color:#EAF4FF;margin:0;font-size:14px;}
.st-key-empresas_dashboard .empresa-eyebrow {font-size:11px;letter-spacing:2px;font-weight:700;}
.st-key-empresas_dashboard .empresa-kpi {background:white;border:1px solid #DFE8F5;border-top:4px solid var(--acento);border-radius:16px;padding:20px 10px;text-align:center;min-height:155px;box-shadow:0 5px 16px #123b6410;}
.st-key-empresas_dashboard .empresa-kpi-label {color:#526483;font-size:13px;font-weight:700;}
.st-key-empresas_dashboard .empresa-kpi-value {color:var(--acento);font-size:38px;font-weight:800;line-height:1.5;}
.st-key-empresas_dashboard .empresa-kpi-note {color:#64748B;font-size:11px;}
.st-key-empresas_dashboard .empresa-section {display:flex;align-items:center;gap:13px;margin:30px 0 15px;}
.st-key-empresas_dashboard .empresa-section>span {background:#DCEAFF;color:#0047C7;border-radius:12px;padding:10px;font-weight:800;}
.st-key-empresas_dashboard .empresa-section h2 {color:#152B50;font-size:22px;font-weight:800;margin:0;padding:0;}
.st-key-empresas_dashboard .empresa-section p {font-size:13px;color:#526483;margin:3px 0 0;}
.st-key-empresas_dashboard [data-testid="stPlotlyChart"] {background:white;border:1px solid #E0E9F5;border-radius:16px;overflow:hidden;padding:5px;box-shadow:0 3px 10px #123b6408;}
.st-key-empresas_dashboard [data-testid="stCaptionContainer"] {color:#526483;}
@media(max-width:700px){.st-key-empresas_dashboard{padding:10px}.st-key-empresas_dashboard .empresa-hero h1{font-size:24px}}
</style>
""", unsafe_allow_html=True)

vista_empresas = st.radio(
    "Sección de Empresas",
    ["Ofertas", "Programas"],
    horizontal=True,
    key="empresas_seccion",
)

if vista_empresas == "Programas":
    with st.container(key="empresas_dashboard"):
        st.markdown(
            '<div class="empresa-hero">'
            '<div class="empresa-eyebrow">LABORAL.AI · EMPRESAS Y TALENTO</div>'
            '<h1>Seguimiento de programas</h1>'
            '<p>Participación, desarrollo y uso de Laboral.AI</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "El seguimiento muestra toda la evidencia disponible del programa. "
            "Los filtros de empresa y ofertas de la barra lateral no modifican esta cohorte."
        )
        seccion(
            "01",
            "Seguimiento de programas",
            "Actividad, perfil profesional y avance de los participantes",
        )
        from src.empresas.programas import mostrar_seguimiento_programas

        mostrar_seguimiento_programas(mostrar, tarjeta, numero)
    st.stop()

with st.container(key="empresas_dashboard"):
    nombre = "Panorama de empresas" if empresa is None else nombres[empresa]
    st.markdown('<div class="empresa-hero"><div class="empresa-eyebrow">LABORAL.AI · EMPRESAS Y TALENTO</div>'
        f'<h1>{escape(nombre)}</h1><p>{escape(modo_periodo)} · {inicio:%d/%m/%Y} — {ultimo:%d/%m/%Y}</p></div>',unsafe_allow_html=True)
    if modo_periodo == "Todo el historial":
        st.caption("Se muestran todos los registros con fecha disponible. Las ofertas y postulaciones se filtran cada una por su propia fecha de creación.")
    etiquetas=[]
    for etiqueta,valores in [("Modalidad",modalidades_elegidas),("Región",regiones_elegidas),("Nivel",niveles_elegidos)]:
        if valores: etiquetas.append(etiqueta+": "+", ".join(valores))
    if categorias_elegidas: etiquetas.append("Área: "+", ".join(str(nombres_categoria[x]) for x in categorias_elegidas))
    if etiquetas: st.caption(" · ".join(etiquetas))

    # El catálogo de empresas es una referencia completa, no una cohorte de seis meses.
    total_empresas=tablas["empresas"]["_id"].dropna().nunique()
    abiertas = ofertas.loc[ofertas["status"].eq("OPEN")].copy()
    resumen_internas = metricas.resumen_vacantes(
        abiertas.loc[abiertas["origen_oferta"].eq("Interna")]
    )
    resumen_externas = metricas.resumen_vacantes(
        abiertas.loc[abiertas["origen_oferta"].eq("Externa")]
    )
    valor_internas = resumen_internas["vacantes_declaradas"]
    valor_externas = resumen_externas["vacantes_declaradas"]
    tarjetas=[
        ("Empresas registradas",numero(total_empresas),"Catálogo completo · no cambia con filtros","#0047C7"),
        ("Ofertas creadas",numero(len(ofertas)),"Período y filtros seleccionados","#087CFA"),
        ("Postulaciones",numero(len(postulaciones)),"Creadas en el período seleccionado","#008F97"),
        ("Ofertas abiertas",numero(len(abiertas)),"Creadas en el período · estado actual","#087CFA"),
        ("Vacantes internas",numero(valor_internas) if valor_internas is not None else "Sin dato","Declaradas en ofertas abiertas","#008F97"),
        ("Vacantes externas",numero(valor_externas) if valor_externas is not None else "Sin dato","Declaradas en ofertas abiertas","#19B9EC"),
    ]
    for inicio_tarjetas in (0, 3):
        for columna,(titulo,valor,nota,color) in zip(
            st.columns(3), tarjetas[inicio_tarjetas:inicio_tarjetas + 3]
        ):
            with columna:
                tarjeta(titulo,valor,nota,color)
    st.caption(
        "Las vacantes se suman solo en ofertas abiertas con cantidad válida declarada. "
        "Las ofertas sin origen especificado no se asignan al grupo interno ni al externo."
    )
    if ofertas.empty and postulaciones.empty:
        st.info("No hay publicaciones ni postulaciones para esta combinación. Cambia la selección o pulsa Limpiar filtros.")

    seccion("01","Evolución de la actividad","Ofertas y postulaciones creadas durante el período seleccionado")
    a,b=st.columns(2)
    with a:
        fig=graficos.ofertas_por_mes(mensual(metricas.ofertas_por_mes(ofertas),meses))
        mostrar(fig,"empresas_ofertas_mes",margen=65)
    with b:
        fig=graficos.postulaciones_por_mes(mensual(metricas.postulaciones_por_mes(postulaciones),meses))
        fig.update_traces(line_color="#008F97",marker_color="#14B8A6",fillcolor="rgba(20,184,166,0.10)")
        mostrar(fig,"empresas_post_mes",margen=65)

    seccion("02","Perfiles que buscan las empresas","Área profesional y nivel del puesto")
    pc=seleccion['ofertas_categorias']
    cat=metricas.ofertas_por_categoria(pc)
    a,b=st.columns(2)
    with a:
        if not cat.empty:
            fig=graficos.ofertas_por_categoria(cat.head(10))
            fig.update_layout(title_text="Ofertas por área profesional")
            mostrar(fig,"empresas_area",alto=420,color="#087CFA",margen=225)
        else: st.info("Sin áreas profesionales vinculadas en esta selección.")
        n=pc.loc[pc['vinculo_categoria'].eq('both'),'oferta_id'].nunique()
        st.caption(f"{numero(n)} de {numero(len(ofertas))} ofertas con área válida. Una oferta puede pertenecer a varias áreas. Se muestran las diez principales.")
    with b:
        if not ofertas.empty:
            fig=graficos.ofertas_por_nivel(metricas.ofertas_por_nivel(ofertas))
            fig.update_layout(title_text="Ofertas por nivel del puesto")
            mostrar(fig,"empresas_nivel",alto=420,color="#008F97",margen=150)
        else: st.info("Sin ofertas para comparar niveles.")
        st.caption("Clasificación unificada del nivel laboral. Los códigos originales se conservan en el detalle; no se repite su gráfico.")

    seccion("03","Modalidad, origen y ubicación","Cómo se publican las ofertas y dónde se encuentran")
    a,b,c=st.columns(3)
    region=metricas.ofertas_por_region(ofertas)
    origen=metricas.ofertas_por_origen(ofertas)
    with a:
        if not ofertas.empty: mostrar(graficos.ofertas_por_modalidad(metricas.ofertas_por_modalidad(ofertas)),"empresas_modalidad",alto=390,margen=110)
        else: st.info("Sin ofertas para comparar modalidades.")
    with b:
        if not origen.empty: mostrar(graficos.ofertas_por_origen(origen),"empresas_origen",alto=390,margen=125)
        else: st.info("Sin ofertas para comparar su origen.")
    with c:
        if not region.empty: mostrar(graficos.ofertas_por_region(region.head(10)),"empresas_region",alto=390,color="#087CFA",margen=150)
        else: st.info("Sin ofertas para comparar regiones.")
    with st.expander("Ver todas las regiones y áreas profesionales"):
        st.dataframe(region.rename(columns={'region':'Región','cantidad_ofertas':'Ofertas','porcentaje':'Porcentaje'}),hide_index=True,use_container_width=True)
        st.dataframe(cat.drop(columns=['categoria_id'],errors='ignore').rename(columns={'categoria_nombre':'Área profesional','cantidad_ofertas':'Ofertas'}),hide_index=True,use_container_width=True)

    seccion("04","Empresas que publican y herramientas solicitadas","Publicaciones por empleador y conocimientos técnicos demandados")
    a,b=st.columns(2)
    with a:
        if not ofertas.empty:
            empleadores=extra.distribucion(ofertas,'empleador_mostrado','Empleador')
            mostrar(extra.barras(empleadores,'Empleador','Empresas con más ofertas creadas','#087CFA'),"empresas_ranking_unico",alto=420,margen=225)
        else: st.info("Sin publicaciones para construir el ranking.")
        st.caption("Incluye empleadores externos. Se agrupan por nombre mostrado; nombres iguales no garantizan una misma identidad legal.")
    with b:
        herramientas=extra.ranking_herramientas(ofertas)
        if not herramientas.empty: mostrar(extra.barras(herramientas,'Herramienta','Herramientas y programas solicitados','#008F97'),"empresas_herramientas",alto=420,margen=145)
        else: st.info("Sin herramientas reconocidas en los textos de esta selección.")
        st.caption("Una oferta cuenta una vez por herramienta. Detección por palabras clave en skills o, si falta, requirements. Se muestran las diez principales.")

    seccion("05","Respuesta de los postulantes","Estado actual de las postulaciones y ofertas que reciben más candidaturas")
    a,b=st.columns(2)
    with a:
        if not postulaciones.empty:
            fig=graficos.postulaciones_por_estado(metricas.postulaciones_por_estado(postulaciones))
            fig.update_layout(title_text="Estado actual de las postulaciones")
            mostrar(fig,"empresas_post_estado",alto=420,color="#008F97",margen=145)
        else: st.info("Sin postulaciones para esta selección.")
        st.caption("Es el estado de cada postulación, no una característica permanente de la persona.")
    with b:
        contexto=seleccion['ofertas_contexto']
        ranking=metricas.ranking_ofertas_postulaciones(contexto.loc[contexto['cantidad_postulaciones'].gt(0)])
        if not ranking.empty: mostrar(graficos.ranking_ofertas_postulaciones(ranking),"empresas_ranking_post",alto=420,color="#087CFA",margen=220)
        else: st.info("No hay ofertas con postulaciones registradas en la selección.")
        st.caption("Este ranking conserva ofertas anteriores al período si recibieron postulaciones durante los seis meses.")

    with st.expander("Consultar detalle de ofertas"):
        campos=['title','empleador_mostrado','origen_oferta','geographicDepartment','nivel_laboral_nombre','jobType','status','createdAt','vacancies','cantidad_postulaciones']
        detalle=ofertas.reindex(columns=campos).copy()
        detalle['createdAt']=pd.to_datetime(detalle['createdAt'],utc=True,errors='coerce').dt.tz_convert('America/Lima').dt.strftime('%d/%m/%Y %H:%M')
        detalle=detalle.rename(columns={'title':'Oferta','empleador_mostrado':'Empleador','origen_oferta':'Origen','geographicDepartment':'Región','nivel_laboral_nombre':'Nivel del puesto','jobType':'Código original del puesto','status':'Estado actual','createdAt':'Creación · Lima','vacancies':'Vacantes declaradas','cantidad_postulaciones':'Postulaciones del período'})
        st.dataframe(detalle,hide_index=True,use_container_width=True)
    with st.expander("Cómo interpretar los indicadores"):
        st.markdown("""- El período permite elegir todo el historial disponible o los seis meses calendario completos anteriores al mes actual.
- Ofertas y postulaciones se seleccionan por sus respectivas fechas de creación.
- El total de empresas corresponde al catálogo completo y no cambia con los filtros laborales.
- Los estados corresponden a la última lectura disponible; no representan el cierre histórico del período.
- Las vacantes disponibles suman valores declarados válidos en ofertas abiertas de la selección. Un dato ausente no equivale a cero.
- Los programas tendrán su propio período completo y requieren relaciones verificadas.
- Las candidaturas realizadas fuera de la plataforma pueden no estar registradas aquí.""")
