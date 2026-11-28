import pandas as pd

from config import DB_NAME, MONGO_URI

from src.empresas.constructor import (
    build_all,
    validar_tablas_constructor,
)
from src.empresas.metricas import (
    calcular_metricas,
    validar_metricas,
)


print("Cargando datos de Empresas...")
tablas = build_all(DB_NAME, MONGO_URI)

print("\nVALIDACIÓN DE LA CONSTRUCTORA")
control_constructor = validar_tablas_constructor(tablas)
print(control_constructor.to_string(index=False))

print("\nCalculando métricas...")
resultados = calcular_metricas(tablas)

print("\nVALIDACIÓN DE MÉTRICAS")
control_metricas = validar_metricas(tablas, resultados)
print(control_metricas.to_string(index=False))

print("\nTablas devueltas:", len(tablas))
print("Resultados de métricas:", len(resultados))


from src.empresas.transformaciones import (
    obtener_periodo_seis_meses,
    filtrar_por_periodo,
)


inicio, fin = obtener_periodo_seis_meses()

ofertas_periodo = filtrar_por_periodo(
    tablas["ofertas"],
    "createdAt",
    inicio,
    fin,
)

postulaciones_periodo = filtrar_por_periodo(
    tablas["postulaciones"],
    "createdAt",
    inicio,
    fin,
)

print("\nSELECCIÓN DE SEIS MESES COMPLETOS")
print("Desde, incluido:", inicio.date())
print("Hasta, excluido:", fin.date())
print("Ofertas creadas en el período:", len(ofertas_periodo))
print(
    "Postulaciones creadas en el período:",
    len(postulaciones_periodo),
)


from src.empresas.transformaciones import (
    recalcular_postulaciones_por_oferta,
)


ofertas_periodo = recalcular_postulaciones_por_oferta(
    ofertas_periodo,
    postulaciones_periodo,
)

asociadas_a_ofertas_periodo = postulaciones_periodo[
    "job"
].isin(ofertas_periodo["_id"]).sum()

total_contado = ofertas_periodo[
    "cantidad_postulaciones"
].sum()

print("\nPOSTULACIONES EN OFERTAS DEL PERÍODO")
print("Ofertas conservadas:", len(ofertas_periodo))
print("Postulaciones asociadas:", total_contado)

print(
    "Ofertas con postulaciones:",
    ofertas_periodo["cantidad_postulaciones"].gt(0).sum(),
)

print(
    "Ofertas sin postulaciones:",
    ofertas_periodo["cantidad_postulaciones"].eq(0).sum(),
)

print(
    "Consistencia del conteo:",
    "OK"
    if total_contado == asociadas_a_ofertas_periodo
    else "REVISAR",
)


clasificacion = pd.Series(
    "Sin oferta coincidente",
    index=postulaciones_periodo.index,
    dtype="string",
)

oferta_en_periodo = postulaciones_periodo["job"].isin(
    ofertas_periodo["_id"]
)

oferta_existente = postulaciones_periodo[
    "vinculo_oferta"
].eq("both")

clasificacion.loc[
    oferta_existente & ~oferta_en_periodo
] = "Oferta fuera del período de creación"

clasificacion.loc[
    oferta_en_periodo
] = "Oferta creada dentro del período"

print("\nDESTINO DE LAS POSTULACIONES DEL PERÍODO")
print(clasificacion.value_counts().to_string())
print("Total:", len(clasificacion))


from src.empresas.transformaciones import preparar_datos_periodo


seleccion = preparar_datos_periodo(tablas)

print("\nSELECCIÓN CENTRALIZADA")
print("Ofertas del período:", len(seleccion["ofertas"]))
print(
    "Postulaciones del período:",
    len(seleccion["postulaciones"]),
)
print(
    "Postulaciones en ofertas del período:",
    seleccion["ofertas"]["cantidad_postulaciones"].sum(),
)
print(
    "Postulaciones en todas las ofertas existentes:",
    seleccion["ofertas_contexto"]["cantidad_postulaciones"].sum(),
)