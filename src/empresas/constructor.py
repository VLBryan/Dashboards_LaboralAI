"""Compatibilidad temporal: las consultas viven en cargar_datos.py."""
from src.empresas.cargar_datos import build_empresas
from src.empresas.transformaciones import validar_tablas_constructor


def build_all(db_name, mongo_uri):
    """Mantener operativa la comprobación anterior, sin duplicar consultas."""
    return build_empresas(db_name=db_name, mongo_uri=mongo_uri)
