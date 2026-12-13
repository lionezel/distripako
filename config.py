"""
Configuración general del Bot Comercial de Dotaciones (Distripako).
Edita los datos de tu empresa aquí para que todos los correos y mensajes
salgan personalizados con tu información real.
"""

from pathlib import Path

# === DATOS DE TU EMPRESA (EDITA ESTOS CAMPOS) ===
EMPRESA_CONFIG = {
    "nombre_empresa": "Distripako",
    "nombre_contacto": "Equipo Comercial Distripako",
    "cargo_contacto": "Asesoría Comercial en Dotaciones",
    "ciudad": "Medellín, Antioquia",
    "telefono_whatsapp": "+57 300 000 0000",
    "correo": "ventas@distripako.com",
    "sitio_web": "https://distripako.com",
    "catalogo_url": "https://distripako.com/catalogo",
    "tiempo_entrega_promedio": "8 a 15 días hábiles",
    "pedido_minimo": "desde 10 unidades",
}

# === CONFIGURACIÓN GEOGRÁFICA POR DEFECTO ===
DEPARTAMENTO_DEFAULT = "Antioquia"
CIUDAD_DEFAULT = "Medellín"

# === RUTAS DE SALIDA ===
BASE_DIR = Path(__file__).resolve().parent
RESULTADOS_DIR = BASE_DIR / "resultados"
RESULTADOS_DIR.mkdir(exist_ok=True)

# === ENDPOINTS OFICIALES GRATUITOS (DATOS ABIERTOS COLOMBIA) ===
SECOP_II_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"
GRANDES_EMPRESAS_URL = "https://www.datos.gov.co/resource/6cat-2gcs.json"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# === PALABRAS CLAVE PARA LICITACIONES DE DOTACIONES EN SECOP II ===
# Palabras clave principales que se consultan en la API
SECOP_KEYWORDS = [
    "DOTACION",
    "DOTACIÓN",
    "UNIFORME",
    "OVEROL",
    "CALZADO DE SEGURIDAD",
    "BOTAS DE SEGURIDAD",
    "VESTUARIO",
    "PRENDAS DE VESTIR",
    "ANTIFLUIDO",
    "CAMISA POLO",
    "DELANTAL",
]

# Palabras que confirman alta relevancia para uniformes/dotación laboral
KEYWORDS_ALTA_RELEVANCIA = [
    "uniforme",
    "vestuario",
    "dotacion de vestuario",
    "dotación de vestuario",
    "dotacion laboral",
    "dotación laboral",
    "dotacion personal",
    "dotación personal",
    "dotacion para",
    "dotación para",
    "calzado",
    "botas",
    "overol",
    "camisa",
    "pantalon",
    "pantalón",
    "chaleco",
    "antifluido",
    "delantal",
    "epp",
    "proteccion personal",
    "protección personal",
    "prendas",
    "ropa de trabajo",
    "dril",
    "jean",
]

# Términos que suelen ser falsos positivos cuando solo aparece la palabra "dotación"
KEYWORDS_EXCLUIR = [
    "dotacion tecnologica",
    "dotación tecnológica",
    "dotacion de equipos de computo",
    "dotación de equipos de cómputo",
    "dotacion mobiliario",
    "dotación mobiliario",
    "mobiliario escolar",
    "dotacion aulas",
    "dotación aulas",
    "materiales didacticos",
    "materiales didácticos",
    "equipos biomedicos",
    "equipos biomédicos",
    "dotacion hospitalaria de equipos",
    "instrumentos musicales",
    "laboratorio",
    "aire acondicionado",
    "computadores",
    "pupitres",
    "sillas universitarias",
]

# User-Agent respetuoso para peticiones HTTP
HTTP_HEADERS = {
    "User-Agent": "DistripakoBotComercial/1.0 (+https://distripako.com)",
    "Accept": "application/json",
}
