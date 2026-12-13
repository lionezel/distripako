"""
Módulo 2: Monitor automático de licitaciones de dotaciones en SECOP II.
Consulta la API oficial y gratuita de Datos Abiertos Colombia (datos.gov.co).
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import unicodedata
import requests

from config import (
    DEPARTAMENTO_DEFAULT,
    HTTP_HEADERS,
    KEYWORDS_ALTA_RELEVANCIA,
    KEYWORDS_EXCLUIR,
    SECOP_II_URL,
    SECOP_KEYWORDS,
)


def _normalizar(texto: str) -> str:
    """Convierte a minúsculas y elimina tildes para comparar texto."""
    if not texto:
        return ""
    nfkd = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _evaluar_relevancia(nombre: str, descripcion: str) -> Optional[str]:
    """
    Evalúa si el proceso realmente corresponde a uniformes/dotación laboral.
    Retorna 'ALTA', 'MEDIA' o None si es un falso positivo.
    """
    texto_norm = _normalizar(f"{nombre} {descripcion}")

    # Si tiene términos claros de alta relevancia (uniformes, calzado, vestuario, etc.)
    tiene_alta = any(_normalizar(k) in texto_norm for k in KEYWORDS_ALTA_RELEVANCIA)
    tiene_exclusion = any(_normalizar(k) in texto_norm for k in KEYWORDS_EXCLUIR)

    if tiene_exclusion and not tiene_alta:
        return None
    if tiene_alta:
        return "ALTA"
    if "dotacion" in texto_norm:
        return "MEDIA"
    return None


def _extraer_url(url_campo: Any) -> str:
    if isinstance(url_campo, dict):
        return url_campo.get("url", "") or ""
    if isinstance(url_campo, str):
        return url_campo
    return ""


def _parse_float(valor: Any) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def _formatear_fecha(fecha_iso: Optional[str]) -> str:
    if not fecha_iso:
        return ""
    return str(fecha_iso)[:10]


def buscar_licitaciones_secop(
    departamento: Optional[str] = DEPARTAMENTO_DEFAULT,
    dias_atras: int = 90,
    solo_abiertos: bool = False,
    precio_minimo: float = 0,
    limite: int = 100,
) -> List[Dict[str, Any]]:
    """
    Busca procesos de contratación en SECOP II relacionados con dotaciones y uniformes.

    Args:
        departamento: Nombre del departamento (ej. 'Antioquia') o None / 'TODOS' para toda Colombia.
        dias_atras: Cuántos días hacia atrás buscar por fecha de publicación.
        solo_abiertos: Si True, prioriza únicamente procesos en estados abiertos/publicados.
        precio_minimo: Presupuesto base mínimo en COP.
        limite: Cantidad máxima de resultados a devolver tras filtrar.
    """
    fecha_desde = (datetime.now() - timedelta(days=dias_atras)).strftime("%Y-%m-%dT00:00:00")

    # Construir condición OR de palabras clave sobre nombre y descripción
    kw_condiciones = []
    for kw in SECOP_KEYWORDS:
        kw_limpia = kw.replace("'", "''").upper()
        kw_condiciones.append(f"upper(descripci_n_del_procedimiento) like '%{kw_limpia}%'")
        kw_condiciones.append(f"upper(nombre_del_procedimiento) like '%{kw_limpia}%'")

    where_parts = [
        "fecha_de_publicacion_del IS NOT NULL",
        f"fecha_de_publicacion_del >= '{fecha_desde}'",
        f"({' OR '.join(kw_condiciones)})",
        "estado_del_procedimiento != 'Borrador'",
        "estado_del_procedimiento != 'Cancelado'",
        "estado_del_procedimiento != 'Descartado'",
    ]

    if departamento and departamento.strip().upper() not in ("TODOS", "TODA COLOMBIA", "COLOMBIA"):
        depto_limpio = departamento.strip().replace("'", "''").upper()
        where_parts.append(f"upper(departamento_entidad) like '%{depto_limpio}%'")

    if solo_abiertos:
        where_parts.append(
            "(estado_resumen = 'Presentación de oferta' "
            "OR estado_del_procedimiento = 'Publicado' "
            "OR estado_del_procedimiento = 'Abierto' "
            "OR estado_de_apertura_del_proceso = 'Abierto')"
        )

    if precio_minimo and precio_minimo > 0:
        where_parts.append(f"precio_base >= {int(precio_minimo)}")

    params = {
        "$where": " AND ".join(where_parts),
        "$order": "fecha_de_publicacion_del DESC",
        "$limit": min(max(limite * 3, 150), 1000),
    }

    resp = requests.get(SECOP_II_URL, params=params, headers=HTTP_HEADERS, timeout=30)
    resp.raise_for_status()
    filas = resp.json()

    # Si no hubo resultados en el rango de fechas (por retraso de actualización del portal),
    # consulta los procesos publicados más recientes sin límite de fecha.
    if not filas and dias_atras:
        where_sin_fecha = [w for w in where_parts if "fecha_de_publicacion_del >=" not in w]
        params["$where"] = " AND ".join(where_sin_fecha)
        resp = requests.get(SECOP_II_URL, params=params, headers=HTTP_HEADERS, timeout=30)
        resp.raise_for_status()
        filas = resp.json()

    resultados: List[Dict[str, Any]] = []
    vistos = set()

    for fila in filas:
        id_proceso = fila.get("id_del_proceso") or fila.get("referencia_del_proceso") or ""
        if id_proceso and id_proceso in vistos:
            continue

        nombre = (fila.get("nombre_del_procedimiento") or "").strip()
        descripcion = (fila.get("descripci_n_del_procedimiento") or "").strip()

        relevancia = _evaluar_relevancia(nombre, descripcion)
        if not relevancia:
            continue

        vistos.add(id_proceso)
        precio = _parse_float(fila.get("precio_base"))
        url_proceso = _extraer_url(fila.get("urlproceso"))

        resultados.append(
            {
                "relevancia": relevancia,
                "entidad": (fila.get("entidad") or "").strip(),
                "nit_entidad": (fila.get("nit_entidad") or "").strip(),
                "departamento": (fila.get("departamento_entidad") or "").strip(),
                "ciudad": (fila.get("ciudad_entidad") or "").strip(),
                "estado": (fila.get("estado_del_procedimiento") or "").strip(),
                "fase": (fila.get("fase") or fila.get("estado_resumen") or "").strip(),
                "modalidad": (fila.get("modalidad_de_contratacion") or "").strip(),
                "referencia": (fila.get("referencia_del_proceso") or id_proceso).strip(),
                "nombre_proceso": nombre,
                "descripcion": descripcion,
                "precio_base": precio,
                "fecha_publicacion": _formatear_fecha(fila.get("fecha_de_publicacion_del")),
                "fecha_ultima_actualizacion": _formatear_fecha(fila.get("fecha_de_ultima_publicaci")),
                "url_secop": url_proceso,
            }
        )

        if len(resultados) >= limite:
            break

    # Ordenar primero por relevancia (ALTA antes que MEDIA) y luego por fecha reciente
    resultados.sort(
        key=lambda x: (0 if x["relevancia"] == "ALTA" else 1, x["fecha_publicacion"]),
        reverse=False,
    )
    # Mantener fecha más reciente primero dentro de cada grupo de relevancia
    alta = sorted(
        [r for r in resultados if r["relevancia"] == "ALTA"],
        key=lambda x: (x["fecha_publicacion"], x["precio_base"]),
        reverse=True,
    )
    media = sorted(
        [r for r in resultados if r["relevancia"] == "MEDIA"],
        key=lambda x: (x["fecha_publicacion"], x["precio_base"]),
        reverse=True,
    )
    return alta + media


if __name__ == "__main__":
    print("Probando monitor SECOP II para Antioquia...")
    items = buscar_licitaciones_secop(departamento="Antioquia", dias_atras=180, limite=10)
    print(f"Encontradas: {len(items)}")
    for it in items[:5]:
        print(
            f"[{it['relevancia']}] {it['fecha_publicacion']} | {it['entidad']} | "
            f"${it['precio_base']:,.0f} | {it['nombre_proceso'][:70]}"
        )
