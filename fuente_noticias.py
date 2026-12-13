"""
Módulo 4: Radar de Señales de Compra y Expansión (Google News RSS - 100% gratuito).
Detecta noticias recientes en Antioquia y Colombia donde empresas:
- Abren nuevas plantas, sedes, hoteles, restaurantes o clínicas
- Ganan contratos de construcción u obras civiles
- Anuncian contratación masiva de personal operativo

Estas empresas suelen necesitar dotaciones y uniformes de inmediato.
"""

from datetime import datetime
from typing import Any, Dict, List
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET
import requests

from buscador_empresas import generar_link_google, generar_link_linkedin
from config import HTTP_HEADERS

CONSULTAS_SENALES = [
    {
        "query": 'Medellín OR Antioquia ("nueva planta" OR "inaugura planta" OR "ampliación planta")',
        "nicho": "industrial",
        "etiqueta": "Expansión Industrial",
    },
    {
        "query": 'Medellín OR Antioquia ("proyecto de construcción" OR "obra civil" OR "constructora") inicia',
        "nicho": "industrial",
        "etiqueta": "Nueva Obra / Construcción",
    },
    {
        "query": 'Medellín OR Antioquia ("nuevo restaurante" OR "inaugura hotel" OR "abre sede" restaurante)',
        "nicho": "restaurantes_hoteles",
        "etiqueta": "Apertura Restaurante / Hotel",
    },
    {
        "query": 'Medellín OR Antioquia ("nueva clínica" OR "inaugura sede" salud OR hospital)',
        "nicho": "salud",
        "etiqueta": "Expansión Salud / Clínica",
    },
    {
        "query": 'Medellín OR Antioquia ("generará empleos" OR "contratará" operarios OR vacantes empresa)',
        "nicho": "corporativo",
        "etiqueta": "Contratación Masiva",
    },
]


def buscar_senales_expansion(limite_por_consulta: int = 6) -> List[Dict[str, Any]]:
    """
    Consulta Google News RSS (Colombia / Español) para detectar oportunidades
    comerciales frescas basadas en expansión empresarial.
    """
    resultados: List[Dict[str, Any]] = []
    vistos = set()

    for item_q in CONSULTAS_SENALES:
        url = (
            "https://news.google.com/rss/search"
            f"?q={quote_plus(item_q['query'])}&hl=es-419&gl=CO&ceid=CO:es-419"
        )
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": HTTP_HEADERS["User-Agent"]},
                timeout=15,
            )
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
        except Exception:
            continue

        count = 0
        for item in root.findall(".//item"):
            titulo = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            source_el = item.find("source")
            medio = (source_el.text or "").strip() if source_el is not None else ""

            if not titulo or titulo.lower() in vistos:
                continue
            vistos.add(titulo.lower())

            # Limpiar el sufijo " - NombreDelMedio" del título
            titulo_limpio = titulo.rsplit(" - ", 1)[0].strip() if " - " in titulo else titulo

            fecha_iso = ""
            if pub_date:
                try:
                    dt = datetime.strptime(pub_date, "%a, %d %b %Y %H:%M:%S %Z")
                    fecha_iso = dt.strftime("%Y-%m-%d")
                except ValueError:
                    fecha_iso = pub_date[:16]

            resultados.append(
                {
                    "fuente": f"Radar Noticias ({item_q['etiqueta']})",
                    "tipo_lead": "noticia_expansion",
                    "nombre": titulo_limpio[:110],
                    "nit": "",
                    "ciudad": "Medellín / Antioquia",
                    "departamento": "Antioquia",
                    "macrosector": item_q["etiqueta"],
                    "ciiu": "",
                    "nicho_dotacion": item_q["nicho"],
                    "ingresos_billones_cop": 0.0,
                    "anio_corte": fecha_iso,
                    "telefono": "",
                    "correo": "",
                    "sitio_web": link,
                    "direccion": f"Publicado por {medio}" if medio else "",
                    "fecha_publicacion": fecha_iso,
                    "link_linkedin": generar_link_linkedin(titulo_limpio[:60], "Medellín"),
                    "link_google": generar_link_google(titulo_limpio[:60], "Medellín"),
                }
            )
            count += 1
            if count >= limite_por_consulta:
                break

    return resultados


if __name__ == "__main__":
    print("Probando Radar de Señales de Expansión...")
    senales = buscar_senales_expansion(limite_por_consulta=3)
    print(f"Encontradas: {len(senales)}")
    for s in senales[:5]:
        print(f"  [{s['macrosector']}] {s['fecha_publicacion']} | {s['nombre']}")
