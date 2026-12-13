"""
Módulo 1: Buscador gratuito de empresas en Medellín / Antioquia (y Colombia).
Combina dos fuentes 100% gratuitas y legales:
1. SuperSociedades (Datos Abiertos Colombia - 10.000 Empresas más Grandes del País):
   Ideal para encontrar empresas medianas y grandes con alta necesidad de dotación.
2. OpenStreetMap (Overpass API):
   Ideal para encontrar negocios locales en Medellín y Valle de Aburrá (restaurantes,
   hoteles, clínicas, industrias, talleres) con teléfono y sitio web público.
3. Enriquecedor web opcional:
   Visita el sitio web público de cada negocio para extraer correos de contacto
   (compras@, contacto@, info@, ventas@) y teléfonos.
"""

from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus, urljoin
import re
import requests
from bs4 import BeautifulSoup

from config import (
    DEPARTAMENTO_DEFAULT,
    GRANDES_EMPRESAS_URL,
    HTTP_HEADERS,
    OVERPASS_URL,
)

# Patrón de correos electrónicos públicos
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# Correos basura o técnicos que no sirven para prospección
EMAILS_IGNORAR = (
    "example.com",
    "sentry.io",
    "wixpress.com",
    "wordpress.com",
    "googleapis.com",
    "w3.org",
    "schema.org",
    ".png",
    ".jpg",
    ".jpeg",
    ".svg",
    ".webp",
    "noreply@",
    "no-reply@",
)

# Área de cobertura (Bounding Box) del Valle de Aburrá (Medellín, Envigado, Itagüí, Sabaneta, Bello)
VALLE_ABURRA_BBOX = (6.110, -75.670, 6.380, -75.470)

# Mapeo de sectores locales en OpenStreetMap (filtrando directo por contacto en servidor para rapidez)
SECTORES_OSM = {
    "restaurantes_hoteles": [
        'nwr["amenity"="restaurant"]["name"]["website"]',
        'nwr["amenity"="restaurant"]["name"]["phone"]',
        'nwr["tourism"="hotel"]["name"]["website"]',
        'nwr["tourism"="hotel"]["name"]["phone"]',
    ],
    "salud": [
        'nwr["amenity"="clinic"]["name"]["phone"]',
        'nwr["amenity"="clinic"]["name"]["website"]',
        'nwr["amenity"="hospital"]["name"]["phone"]',
        'nwr["amenity"="hospital"]["name"]["website"]',
    ],
    "industrial": [
        'nwr["man_made"="works"]["name"]',
        'nwr["shop"="car_repair"]["name"]["phone"]',
        'nwr["craft"]["name"]["phone"]',
    ],
    "corporativo": [
        'nwr["office"="company"]["name"]["website"]',
        'nwr["office"="company"]["name"]["phone"]',
    ],
}

OVERPASS_MIRRORS = [
    OVERPASS_URL,
    "https://overpass.kumi.systems/api/interpreter",
]


def generar_link_linkedin(nombre_empresa: str, ciudad: str = "Medellín") -> str:
    """Genera un enlace directo de búsqueda en LinkedIn para encontrar al Jefe de Compras o RRHH."""
    query = f'"{nombre_empresa}" ("Compras" OR "Recursos Humanos" OR "Gestión Humana" OR "SST") {ciudad}'
    return f"https://www.linkedin.com/search/results/people/?keywords={quote_plus(query)}"


def generar_link_google(nombre_empresa: str, ciudad: str = "Medellín") -> str:
    """Genera un enlace directo en Google para ubicar sitio web, teléfono o correo de la empresa."""
    query = f'"{nombre_empresa}" {ciudad} contacto OR telefono OR compras'
    return f"https://www.google.com/search?q={quote_plus(query)}"


def _limpiar_nit(nit: Any) -> str:
    if not nit:
        return ""
    return str(nit).replace(".00", "").strip()


def _limpiar_ingresos(valor: Any) -> float:
    """Convierte cadenas como '$ 1.25' o '$ 0.09' (en billones COP) a número flotante."""
    if not valor:
        return 0.0
    limpio = re.sub(r"[^0-9.,]", "", str(valor)).replace(",", ".")
    try:
        return float(limpio)
    except ValueError:
        return 0.0


def _clasificar_sector_empresa(macrosector: str, ciiu: str, nombre: str) -> str:
    """Clasifica una empresa en un nicho de dotación para personalizar el correo."""
    texto = f"{macrosector} {nombre}".upper()
    ciiu_str = str(ciiu or "").strip()

    if any(k in texto for k in ("HOSPITAL", "CLINIC", "CLÍNIC", "SALUD", "MEDIC", "MÉDIC", "IPS", "EPS", "LABORATORIO", "ODONT", "ESTETIC")):
        return "salud"
    if ciiu_str.startswith(("86", "87", "88")):
        return "salud"

    if any(k in texto for k in ("RESTAURAN", "HOTEL", "ALIMENT", "GASTRON", "CAFE", "CAFÉ", "PANADER", "CATERING", "COMIDA")):
        return "restaurantes_hoteles"
    if ciiu_str.startswith(("55", "56")):
        return "restaurantes_hoteles"

    if any(k in texto for k in ("CONSTRU", "INGENIER", "OBRA", "MINER", "METAL", "ACERO", "INDUSTR", "MANUFACT", "PLASTIC", "QUIMIC", "TALLER", "AGRO", "TEXTIL", "CONCRETO")):
        return "industrial"
    if macrosector.upper() in ("MANUFACTURA", "CONSTRUCCIÓN", "CONSTRUCCION", "MINERO", "AGROPECUARIO"):
        return "industrial"
    if ciiu_str.startswith(("10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "41", "42", "43")):
        return "industrial"

    if any(k in texto for k in ("LOGIST", "TRANSPORT", "CARGA", "SEGURIDAD", "VIGILAN", "ASEO", "LIMPIEZA", "DISTRIBU", "SUPERMERC")):
        return "logistica_aseo"
    if ciiu_str.startswith(("49", "50", "51", "52", "53", "80", "81")):
        return "logistica_aseo"

    return "corporativo"


def buscar_grandes_empresas(
    departamento: Optional[str] = DEPARTAMENTO_DEFAULT,
    ciudad: Optional[str] = None,
    macrosector: Optional[str] = None,
    limite: int = 50,
) -> List[Dict[str, Any]]:
    """
    Consulta el dataset oficial de SuperSociedades (10.000 Empresas más Grandes de Colombia)
    en datos.gov.co y devuelve empresas filtradas por ubicación y sector.
    """
    where_parts = []
    if departamento and departamento.strip().upper() not in ("TODOS", "TODA COLOMBIA", "COLOMBIA"):
        depto = departamento.strip().replace("'", "''").upper()
        where_parts.append(f"upper(departamento_domicilio) like '%{depto}%'")

    if ciudad and ciudad.strip():
        ciu = ciudad.strip().replace("'", "''").upper()
        where_parts.append(f"upper(ciudad_domicilio) like '%{ciu}%'")

    if macrosector and macrosector.strip().upper() != "TODOS":
        mac = macrosector.strip().replace("'", "''").upper()
        where_parts.append(f"upper(macrosector) like '%{mac}%'")

    params: Dict[str, Any] = {
        "$order": "a_o_de_corte DESC",
        "$limit": min(max(limite * 4, 200), 1000),
    }
    if where_parts:
        params["$where"] = " AND ".join(where_parts)

    resp = requests.get(GRANDES_EMPRESAS_URL, params=params, headers=HTTP_HEADERS, timeout=30)
    resp.raise_for_status()
    filas = resp.json()

    empresas_por_nit: Dict[str, Dict[str, Any]] = {}
    for fila in filas:
        nit = _limpiar_nit(fila.get("nit"))
        razon = (fila.get("raz_n_social") or "").strip()
        if not razon:
            continue
        clave = nit or razon.upper()
        if clave in empresas_por_nit:
            # Ya tenemos el año de corte más reciente por el orden DESC
            continue

        ciudad_dom = (fila.get("ciudad_domicilio") or "").strip().title()
        depto_dom = (fila.get("departamento_domicilio") or "").strip().title()
        macro = (fila.get("macrosector") or "").strip()
        ciiu = str(fila.get("ciiu") or "").strip()
        ingresos_billones = _limpiar_ingresos(fila.get("ingresos_operacionales"))
        nicho = _clasificar_sector_empresa(macro, ciiu, razon)

        empresas_por_nit[clave] = {
            "fuente": "SuperSociedades (Grandes Empresas)",
            "nombre": razon,
            "nit": nit,
            "ciudad": ciudad_dom,
            "departamento": depto_dom,
            "macrosector": macro,
            "ciiu": ciiu,
            "nicho_dotacion": nicho,
            "ingresos_billones_cop": ingresos_billones,
            "anio_corte": _limpiar_nit(fila.get("a_o_de_corte")),
            "telefono": "",
            "correo": "",
            "sitio_web": "",
            "direccion": "",
            "link_linkedin": generar_link_linkedin(razon, ciudad_dom or "Medellín"),
            "link_google": generar_link_google(razon, ciudad_dom or "Medellín"),
        }

    # Ordenar por ingresos operacionales (más grandes primero) y cortar al límite
    lista = sorted(
        empresas_por_nit.values(),
        key=lambda x: x["ingresos_billones_cop"],
        reverse=True,
    )
    return lista[:limite]


def _extraer_contacto_web(url: str, timeout: int = 8) -> Dict[str, str]:
    """
    Visita de forma respetuosa la página principal (y opcionalmente /contacto) de una empresa
    para extraer correos públicos de contacto.
    """
    resultado = {"correo": "", "telefono": ""}
    if not url:
        return resultado
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    correos_encontrados: List[str] = []
    urls_a_revisar = [url]

    try:
        r = requests.get(url, headers={"User-Agent": HTTP_HEADERS["User-Agent"]}, timeout=timeout)
        if r.status_code != 200 or "text/html" not in r.headers.get("Content-Type", ""):
            return resultado

        html = r.text
        correos_encontrados.extend(EMAIL_REGEX.findall(html))

        # Si no encontró correo en home, buscar link a página de contacto
        if not correos_encontrados:
            soup = BeautifulSoup(html, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                if href.startswith("mailto:"):
                    correos_encontrados.append(href.replace("mailto:", "").split("?")[0])
                elif any(w in href.lower() for w in ("contacto", "contact", "nosotros")):
                    contacto_url = urljoin(url, href)
                    if contacto_url not in urls_a_revisar:
                        urls_a_revisar.append(contacto_url)
                        break

            if len(urls_a_revisar) > 1 and not correos_encontrados:
                try:
                    r2 = requests.get(
                        urls_a_revisar[1],
                        headers={"User-Agent": HTTP_HEADERS["User-Agent"]},
                        timeout=timeout,
                    )
                    if r2.status_code == 200:
                        correos_encontrados.extend(EMAIL_REGEX.findall(r2.text))
                except requests.RequestException:
                    pass
    except requests.RequestException:
        return resultado

    # Filtrar correos basura y priorizar compras/ventas/contacto/info
    limpios = []
    for c in correos_encontrados:
        c_low = c.strip().lower()
        if any(ign in c_low for ign in EMAILS_IGNORAR):
            continue
        if c_low not in limpios:
            limpios.append(c_low)

    if limpios:
        prioritarios = ("compras@", "abastecimiento@", "ventas@", "comercial@", "contacto@", "info@", "gerencia@", "administracion@")
        limpios.sort(key=lambda e: 0 if any(e.startswith(p) for p in prioritarios) else 1)
        resultado["correo"] = limpios[0]

    return resultado


def buscar_negocios_locales_medellin(
    sectores: Optional[List[str]] = None,
    limite: int = 40,
    enriquecer_web: bool = True,
) -> List[Dict[str, Any]]:
    """
    Busca negocios locales en Medellín y Valle de Aburrá usando OpenStreetMap (Overpass API),
    priorizando los que tienen teléfono, correo o sitio web registrado.
    """
    if not sectores:
        sectores = ["restaurantes_hoteles", "salud", "industrial", "corporativo"]

    s, w, n, e = VALLE_ABURRA_BBOX
    bbox_str = f"{s},{w},{n},{e}"

    bloques = []
    for sec in sectores:
        for filtro in SECTORES_OSM.get(sec, []):
            bloques.append(f"  {filtro}({bbox_str});")

    query = f"""
    [out:json][timeout:20];
    (
    {chr(10).join(bloques)}
    );
    out tags 150;
    """

    datos_json = None
    ultimo_error = None
    for endpoint in OVERPASS_MIRRORS:
        try:
            r = requests.post(
                endpoint,
                data={"data": query},
                headers={"User-Agent": HTTP_HEADERS["User-Agent"]},
                timeout=25,
            )
            r.raise_for_status()
            datos_json = r.json()
            break
        except (requests.RequestException, ValueError) as exc:
            ultimo_error = exc
            continue

    if datos_json is None:
        raise RuntimeError(f"No se pudo conectar a Overpass API: {ultimo_error}")

    elementos = datos_json.get("elements", [])

    candidatos: List[Dict[str, Any]] = []
    vistos = set()

    for el in elementos:
        tags = el.get("tags") or {}
        nombre = (tags.get("name") or "").strip()
        if not nombre or nombre.upper() in vistos:
            continue

        telefono = (
            tags.get("phone")
            or tags.get("contact:phone")
            or tags.get("contact:whatsapp")
            or ""
        ).strip()
        correo = (tags.get("email") or tags.get("contact:email") or "").strip()
        web = (tags.get("website") or tags.get("contact:website") or "").strip()

        # Priorizar negocios que al menos tengan web, teléfono o correo
        if not (telefono or correo or web):
            continue

        vistos.add(nombre.upper())
        ciudad = (tags.get("addr:city") or "Medellín").strip()
        calle = (tags.get("addr:street") or "").strip()
        num = (tags.get("addr:housenumber") or "").strip()
        direccion = f"{calle} {num}".strip()

        tipo_osm = (
            tags.get("amenity")
            or tags.get("tourism")
            or tags.get("office")
            or tags.get("craft")
            or tags.get("man_made")
            or tags.get("shop")
            or "empresa"
        )
        nicho = _clasificar_sector_empresa(tipo_osm, "", nombre)

        candidatos.append(
            {
                "fuente": "OpenStreetMap (Valle de Aburrá)",
                "nombre": nombre,
                "nit": "",
                "ciudad": ciudad,
                "departamento": "Antioquia",
                "macrosector": tipo_osm.upper(),
                "ciiu": "",
                "nicho_dotacion": nicho,
                "ingresos_billones_cop": 0.0,
                "anio_corte": "",
                "telefono": telefono,
                "correo": correo,
                "sitio_web": web,
                "direccion": direccion,
                "link_linkedin": generar_link_linkedin(nombre, ciudad),
                "link_google": generar_link_google(nombre, ciudad),
            }
        )

    # Priorizar los que ya tienen correo o sitio web
    candidatos.sort(
        key=lambda x: (
            0 if x["correo"] else 1,
            0 if x["sitio_web"] else 1,
            0 if x["telefono"] else 1,
        )
    )
    seleccionados = candidatos[:limite]

    # Enriquecer correos visitando la web pública (solo para los que tienen web y no correo)
    if enriquecer_web:
        revisados = 0
        for emp in seleccionados:
            if not emp["correo"] and emp["sitio_web"] and revisados < 20:
                revisados += 1
                extra = _extraer_contacto_web(emp["sitio_web"], timeout=6)
                if extra["correo"]:
                    emp["correo"] = extra["correo"]

    return seleccionados


if __name__ == "__main__":
    print("Probando buscador de grandes empresas en Antioquia...")
    grandes = buscar_grandes_empresas(departamento="Antioquia", limite=5)
    for g in grandes:
        print(f"  {g['nombre']} | {g['ciudad']} | {g['macrosector']} -> {g['nicho_dotacion']} | ${g['ingresos_billones_cop']}B")
