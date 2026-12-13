"""
Módulo 3: Generador de correos B2B personalizados y mensajes para WhatsApp / LinkedIn.
Adapta automáticamente la propuesta según el sector de cada empresa.
"""

from typing import Dict
from urllib.parse import quote

from config import EMPRESA_CONFIG

PERFILES_NICHO = {
    "industrial": {
        "nombre_sector": "Industrial / Construcción / Manufactura",
        "prendas": "overoles, camisas y pantalones en dril, prendas con cintas reflectivas, chalecos y calzado/botas de seguridad con bordado institucional",
        "beneficio": "telas de alta resistencia para trabajo pesado, cumplimiento de normativa SST y excelente relación costo-durabilidad",
    },
    "restaurantes_hoteles": {
        "nombre_sector": "Restaurantes / Hotelería / Gastronomía",
        "prendas": "filipinas de chef, delantales, camisas tipo polo, pantalones antifluido y gorros/cofias bordados con su logo",
        "beneficio": "telas frescas, fáciles de lavar, resistentes a manchas y con una presentación impecable frente a sus clientes",
    },
    "salud": {
        "nombre_sector": "Salud / Clínicas / Estética",
        "prendas": "uniformes antifluido, batas médicas, conjuntos quirúrgicos y calzado sanitario personalizado con el logo de su institución",
        "beneficio": "telas antifluido certificadas, comodidad para turnos largos y confección con acabados de alta calidad",
    },
    "logistica_aseo": {
        "nombre_sector": "Logística / Transporte / Aseo / Seguridad",
        "prendas": "camisas polo, pantalones cargo/dril, chaquetas impermeables, chalecos reflectivos y calzado de dotación",
        "beneficio": "prendas resistentes al uso diario intenso, disponibilidad de reposición rápida y precios competitivos por volumen",
    },
    "corporativo": {
        "nombre_sector": "Corporativo / Administrativo / Comercial",
        "prendas": "camisas ejecutivas en oxford/popelina, camisetas tipo polo, chalecos, chaquetas y blusas con bordado de alta definición",
        "beneficio": "excelente imagen corporativa para su equipo, asesoría en tallaje y entregas puntuales en toda el área metropolitana",
    },
}


def generar_propuesta_empresa(empresa: Dict) -> Dict[str, str]:
    """
    Genera asunto, cuerpo de correo personalizado, mensaje de WhatsApp/LinkedIn
    y enlace mailto: listo para abrir en Gmail/Outlook.
    """
    cfg = EMPRESA_CONFIG
    nicho_key = empresa.get("nicho_dotacion") or "corporativo"
    perfil = PERFILES_NICHO.get(nicho_key, PERFILES_NICHO["corporativo"])

    nombre_emp = empresa.get("nombre", "su empresa").strip()
    ciudad_emp = empresa.get("ciudad") or "Medellín"
    correo_destino = empresa.get("correo", "").strip()

    asunto = f"Propuesta de dotación y uniformes para {nombre_emp} | {cfg['nombre_empresa']}"

    cuerpo = (
        f"Hola equipo de Compras / Gestión Humana de {nombre_emp},\n\n"
        f"Espero que se encuentren muy bien. Mi nombre es {cfg['nombre_contacto']} "
        f"de {cfg['nombre_empresa']}, empresa ubicada en {cfg['ciudad']} especializada en "
        f"confección y suministro de dotaciones empresariales.\n\n"
        f"Vimos la trayectoria de {nombre_emp} en {ciudad_emp} y nos gustaría presentarles "
        f"nuestro portafolio diseñado para el sector {perfil['nombre_sector']}, incluyendo "
        f"{perfil['prendas']}.\n\n"
        f"Con nosotros pueden contar con:\n"
        f"- {perfil['beneficio'].capitalize()}.\n"
        f"- Personalización con bordado o estampado de alta durabilidad.\n"
        f"- Pedidos {cfg['pedido_minimo']} y tiempos de entrega de {cfg['tiempo_entrega_promedio']}.\n"
        f"- Visita con muestras físicas de telas y prendas en {ciudad_emp} sin compromiso.\n\n"
        f"¿Me podrían indicar quién lidera las compras de dotación en {nombre_emp} o si podemos "
        f"enviarles una cotización comparativa para su próxima entrega?\n\n"
        f"Quedo atento(a) a su respuesta.\n\n"
        f"Un saludo cordial,\n"
        f"{cfg['nombre_contacto']}\n"
        f"{cfg['cargo_contacto']} | {cfg['nombre_empresa']}\n"
        f"WhatsApp: {cfg['telefono_whatsapp']}\n"
        f"Correo: {cfg['correo']}\n"
        f"Catálogo: {cfg['catalogo_url']}"
    )

    mensaje_corto = (
        f"Hola, buen día. Les saluda {cfg['nombre_contacto']} de {cfg['nombre_empresa']} "
        f"({cfg['ciudad']}). Trabajamos dotaciones y uniformes para el sector {perfil['nombre_sector']} "
        f"({perfil['prendas']}). ¿Con quién podríamos compartir nuestro catálogo y llevar muestras "
        f"físicas sin compromiso para la próxima dotación de {nombre_emp}? Quedo atento(a), gracias."
    )

    mailto = ""
    if correo_destino:
        mailto = (
            f"mailto:{correo_destino}"
            f"?subject={quote(asunto)}"
            f"&body={quote(cuerpo)}"
        )

    return {
        "sector_legible": perfil["nombre_sector"],
        "asunto": asunto,
        "cuerpo_correo": cuerpo,
        "mensaje_whatsapp_linkedin": mensaje_corto,
        "mailto_link": mailto,
    }
