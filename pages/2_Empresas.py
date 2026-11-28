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

seleccion = preparar_datos_periodo(tablas)
disponibles = (seleccion["ofertas"].loc[
    seleccion["ofertas"]["vinculo_empresa"].eq("both"),
    ["empresa_id", "empresa_nombre"]
].drop_duplicates("empresa_id").sort_values("empresa_nombre"))
nombres = disponibles.set_index("empresa_id")["empresa_nombre"].to_dict()
empresa = st.sidebar.selectbox(
    "Empresa registrada", [None] + disponibles["empresa_id"].tolist(),
    format_func=lambda x: "Todas las empresas y empleadores" if x is None else nombres[x],
    key="empresas_filtro_empresa",
)
st.sidebar.caption("El selector muestra empresas registradas con publicaciones en el período. La vista general incluye empleadores externos.")
seleccion = filtrar_seleccion_por_empresa(seleccion, empresa)
inicio, fin = seleccion["inicio"], seleccion["fin_exclusivo"]
ultimo = fin - pd.Timedelta(days=1)
ofertas, postulaciones = seleccion["ofertas"], seleccion["postulaciones"]
meses = pd.period_range(start=inicio.date(), periods=6, freq="M").astype(str)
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

with st.container(key="empresas_dashboard"):
    nombre = "Panorama de empresas" if empresa is None else nombres[empresa]
    st.markdown(
        '<div class="empresa-hero"><div class="empresa-eyebrow">LABORAL.AI · INTELIGENCIA EMPRESARIAL</div>'
        f'<h1>{escape(nombre)}</h1><p>{inicio:%d/%m/%Y} — {ultimo:%d/%m/%Y} · Seis meses completos</p></div>',
        unsafe_allow_html=True,
    )
    a,b,c,d = st.columns(4)
    with a: tarjeta("Ofertas publicadas", numero(len(ofertas)), "Creadas en el período", "#087CFA")
    with b: tarjeta("Postulaciones", numero(len(postulaciones)), "Registradas en el período", "#008F97")
    with c: tarjeta("Ofertas con postulaciones", numero(cobertura["ofertas_con_postulaciones"]), "Oferta y postulación del período", "#7856D8")
    with d: tarjeta("Ofertas abiertas", numero(ofertas["status"].eq("OPEN").sum()), "Estado de la lectura disponible", "#C47B0A")

    seccion("01", "Panorama de publicaciones", "Volumen de ofertas y modalidades de trabajo")
    a,b = st.columns(2)
    with a:
        fig=graficos.ofertas_por_mes(mensual(metricas.ofertas_por_mes(ofertas),meses))
        mostrar(fig,"empresas_ofertas_mes",margen=65)
    with b: mostrar(graficos.ofertas_por_modalidad(metricas.ofertas_por_modalidad(ofertas)),"empresas_modalidad",margen=100)
    with st.expander("Ver estados y origen de las ofertas"):
        a,b=st.columns(2)
        with a: mostrar(graficos.ofertas_por_estado(metricas.ofertas_por_estado(ofertas)),"empresas_estado",margen=65)
        with b: mostrar(graficos.ofertas_por_origen(metricas.ofertas_por_origen(ofertas)),"empresas_origen",margen=125)

    seccion("02", "Respuesta a las ofertas", "Postulaciones registradas y publicaciones que atraen más candidaturas")
    a,b=st.columns(2)
    with a:
        fig=graficos.postulaciones_por_mes(mensual(metricas.postulaciones_por_mes(postulaciones),meses))
        fig.update_traces(line_color="#008F97",marker_color="#14B8A6",fillcolor="rgba(20,184,166,0.10)")
        mostrar(fig,"empresas_post_mes",margen=65)
    with b: mostrar(graficos.postulaciones_por_estado(metricas.postulaciones_por_estado(postulaciones)),"empresas_post_estado",color="#008F97",margen=135)
    contexto=seleccion["ofertas_contexto"]
    ranking=metricas.ranking_ofertas_postulaciones(contexto.loc[contexto["cantidad_postulaciones"].gt(0)])
    if not ranking.empty: mostrar(graficos.ranking_ofertas_postulaciones(ranking),"empresas_post_ranking",alto=430,color="#008F97",margen=300)
    else: st.caption("No hay ofertas con postulaciones asociadas en esta selección.")

    seccion("03", "Mercado y perfiles", "Dónde se publican las oportunidades y qué niveles se solicitan")
    a,b=st.columns(2)
    region=metricas.ofertas_por_region(ofertas)
    with a:
        mostrar(graficos.ofertas_por_region(region.head(8)),"empresas_region",alto=390,color="#087CFA",margen=145)
        st.caption("Hasta ocho regiones con más ofertas. El detalle completo está disponible debajo.")
    with b: mostrar(graficos.ofertas_por_nivel(metricas.ofertas_por_nivel(ofertas)),"empresas_nivel",alto=390,color="#7856D8",margen=150)
    with st.expander("Ver distribución regional completa"):
        st.dataframe(region.rename(columns={"region":"Región","cantidad_ofertas":"Ofertas","porcentaje":"Porcentaje"}),hide_index=True,use_container_width=True)

    seccion("04", "Demanda profesional", "Categorías y requisitos informados en las publicaciones")
    pc=seleccion["ofertas_categorias"];pr=seleccion["ofertas_requisitos"]
    cat=metricas.ofertas_por_categoria(pc)
    req=metricas.ranking_requisitos(pr,top=10)
    a,b=st.columns(2)
    with a:
        if not cat.empty: mostrar(graficos.ofertas_por_categoria(cat.head(8)),"empresas_cat",alto=430,color="#7856D8",margen=220)
        else: st.info("Sin categorías vinculadas para esta selección.")
        n=pc.loc[pc["vinculo_categoria"].eq("both"),"oferta_id"].nunique()
        st.caption(f"{numero(n)} de {numero(len(ofertas))} ofertas con categoría válida. Una oferta puede tener varias. Se muestran hasta ocho categorías.")
    with b:
        if not req.empty: mostrar(graficos.ranking_requisitos(req),"empresas_req",alto=430,color="#C47B0A",margen=175)
        else: st.info("Sin requisitos vinculados para esta selección.")
        cobertura_req=metricas.cobertura_requisitos(ofertas,pr)
        porcentaje=cobertura_req["porcentaje_con_requisitos_vinculados"]
        st.caption("Sin ofertas para calcular cobertura." if porcentaje is None else f"Requisitos vinculados en el {porcentaje:.1f}% de las ofertas. Se muestran hasta diez requisitos; no representan solo habilidades.")
    with st.expander("Explorar categorías y modalidades en detalle"):
        if not cat.empty:
            mostrar(graficos.categorias_por_modalidad(metricas.categorias_por_modalidad(ofertas,pc)),"empresas_calor",alto=max(420,len(cat)*27+140),margen=320)
        st.dataframe(cat,hide_index=True,use_container_width=True)

    seccion("05", "Empresas y publicaciones", "Empresas registradas con ofertas vinculadas en el período")
    ranking_emp=metricas.ranking_empresas_por_ofertas(ofertas)
    if not ranking_emp.empty: mostrar(graficos.ranking_empresas_por_ofertas(ranking_emp),"empresas_ranking",alto=420,color="#087CFA",margen=310)
    else: st.caption("Sin ofertas vinculadas a empresas registradas en esta selección.")
    st.caption("Los empleadores externos identificados solo por nombre no se incluyen en este ranking.")
    with st.expander("Consultar ofertas de la selección"):
        detalle=ofertas[["title","empleador_mostrado","origen_oferta","geographicDepartment","nivel_laboral_nombre","status","createdAt","cantidad_postulaciones"]].copy()
        detalle["createdAt"]=detalle["createdAt"].dt.tz_convert("America/Lima").dt.strftime("%d/%m/%Y %H:%M")
        detalle=detalle.rename(columns={"title":"Oferta","empleador_mostrado":"Empleador","origen_oferta":"Origen","geographicDepartment":"Región","nivel_laboral_nombre":"Nivel","status":"Estado actual","createdAt":"Creación · Lima","cantidad_postulaciones":"Postulaciones del período"})
        st.dataframe(detalle,hide_index=True,use_container_width=True)
    with st.expander("Cómo interpretar los indicadores"):
        st.markdown("""- Se utilizan los seis meses calendario completos anteriores al mes de consulta.
- Ofertas y postulaciones se seleccionan por sus respectivas fechas de creación.
- Las postulaciones pueden corresponder a ofertas publicadas antes del período; el ranking de candidaturas conserva esas ofertas como contexto.
- La tarjeta de ofertas con postulaciones exige que ambas se hayan creado en el período.
- Los estados son los de la lectura disponible, no un historial al cierre del período.
- Las candidaturas recibidas en sitios externos pueden no estar registradas aquí.
- La carga se conserva en memoria hasta actualizarla o vencer su duración configurada.
""")
