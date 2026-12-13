"""
Módulo 5: Buscador de Empresas con Alto Potencial de Dotación y Teléfono Real (Lista para Llamar).
Consulta fuentes oficiales y gratuitas de Datos Abiertos Colombia (datos.gov.co):
  1. RNT (thwd-ivmp): Hoteles, restaurantes y empresas turísticas ACTIVAS en Antioquia,
     con número real de empleados, celular, teléfono y correo.
  2. REPS / IPS (s2ru-bqt6): Clínicas, hospitales e IPS de Antioquia con nombre del
     GERENTE, teléfono, correo y capacidad instalada.

Calcula un puntaje de potencial de dotación (0-100) y genera un guión de llamada corto.
"""

from typing import Any, Dict, List
import re
import requests

from buscador_empresas import generar_link_google, generar_link_linkedin
from config import DEPARTAMENTO_DEFAULT, EMPRESA_CONFIG, HTTP_HEADERS

RNT_URL = "https://www.datos.gov.co/resource/thwd-ivmp.json"
IPS_URL = "https://www.datos.gov.co/resource/s2ru-bqt6.json"


def _limpiar_telefono(valor: Any) -> str:
    if not valor:
        return ""
    s = str(valor).strip()
    if s.lower() in ("sin dato", "no aplica", "ninguno", "0", "n/a", "null", "none"):
        return ""
    # Si hay varios teléfonos separados por -, /, ,, ; o espacios largos, tomar el primero válido
    partes = re.split(r"[,;/|]+|\s+-\s+|\s{2,}", s)
    for parte in partes:
        digitos = re.sub(r"[^0-9]", "", parte)
        if 7 <= len(digitos) <= 12:
            return digitos
    digitos = re.sub(r"[^0-9]", "", s)
    if len(digitos) < 7:
        return ""
    # Si concatenó varios números de 7 dígitos (ej. 8647181 8647191), tomar el primero
    if len(digitos) > 12:
        return digitos[:10] if digitos.startswith(("3", "60", "57")) else digitos[:7]
    return digitos


def _parse_int(valor: Any) -> int:
    try:
        return int(float(str(valor).strip()))
    except (TypeError, ValueError):
        return 0


def _generar_guion_llamada(
    nombre_empresa: str,
    nicho: str,
    gerente: str = "",
    num_empleados: int = 0,
) -> str:
    cfg = EMPRESA_CONFIG
    saludo_persona = f"con {gerente.title()} o " if gerente else ""
    if nicho == "salud":
        prendas = "uniformes antifluido, batas médicas y conjuntos quirúrgicos bordados"
    elif nicho == "restaurantes_hoteles":
        prendas = "filipinas, delantales, camisas polo y uniformes para recepción y cocina"
    else:
        prendas = "uniformes corporativos, camisas polo y dotación empresarial bordada"

    tamano = f" (vimos que manejan un equipo grande de aprox. {num_empleados} personas)" if num_empleados >= 10 else ""

    return (
        f"1. SALUDO: 'Hola, buen día. ¿Me comunico con {nombre_empresa}? "
        f"Me gustaría hablar {saludo_persona}con la persona encargada de compras o dotaciones.'\n\n"
        f"2. GANCHO (15 seg): 'Le habla {cfg['nombre_contacto']} de {cfg['nombre_empresa']} aquí en Medellín. "
        f"Nosotros confeccionamos {prendas}{tamano}.'\n\n"
        f"3. CIERRE SIN PRESIÓN: 'No le quito tiempo ahora: ¿a qué correo o WhatsApp le puedo enviar "
        f"nuestro catálogo con precios por volumen y, si les interesa, les llevamos muestras físicas de tela sin compromiso?'"
    )


def buscar_empresas_rnt_para_llamar(
    departamento: str = DEPARTAMENTO_DEFAULT,
    min_empleados: int = 8,
    limite: int = 40,
) -> List[Dict[str, Any]]:
    """
    Busca hoteles, restaurantes y empresas activas del RNT en Antioquia
    con mayor número de empleados y teléfono/celular registrado.
    """
    depto = departamento.strip().upper()
    where_parts = [
        "estado_rnt = 'ACTIVO'",
        f"upper(departamento) like '%{depto}%'",
        "((num_celular IS NOT NULL AND num_celular != 'Sin dato') OR (n_m_tel_fono IS NOT NULL AND n_m_tel_fono != 'Sin dato'))",
    ]

    params = {
        "$where": " AND ".join(where_parts),
        "$order": "ano DESC",
        "$limit": 600,
    }

    resp = requests.get(RNT_URL, params=params, headers=HTTP_HEADERS, timeout=30)
    resp.raise_for_status()
    filas = resp.json()

    empresas: Dict[str, Dict[str, Any]] = {}
    for fila in filas:
        nombre = (fila.get("razon_social_establecimiento") or "").strip()
        if not nombre:
            continue

        cel = _limpiar_telefono(fila.get("num_celular"))
        tel = _limpiar_telefono(fila.get("n_m_tel_fono"))
        telefono_principal = cel or tel
        if not telefono_principal:
            continue

        nit = str(fila.get("nit") or "").strip()
        clave = nit or nombre.upper()

        empleados = _parse_int(fila.get("num_emp1"))
        habitaciones = _parse_int(fila.get("habitaciones"))
        if empleados < min_empleados and habitaciones < 15:
            continue

        # Si ya lo vimos, quedarnos con el registro de mayor # empleados
        if clave in empresas and empresas[clave]["num_empleados"] >= empleados:
            continue

        categoria = (fila.get("categoria") or "").strip()
        subcat = (fila.get("sub_categoria") or "").strip()
        municipio = (fila.get("municipio") or "Medellín").strip().title()
        correo = (fila.get("correo_establecimiento") or fila.get("correo_prestador") or "").strip()
        if correo.lower() in ("sin dato", "no aplica"):
            correo = ""
        direccion = (fila.get("direcci_n_comercial_establecimiento") or "").strip()

        cat_upper = f"{categoria} {subcat}".upper()
        nicho = (
            "restaurantes_hoteles"
            if any(k in cat_upper for k in ("HOTEL", "ALOJAMIENTO", "GASTRON", "RESTAURAN", "BAR", "HOSPEDAJE"))
            else "corporativo"
        )

        # Puntaje de potencial de dotación (0 a 100)
        score = 45
        if empleados >= 50:
            score += 35
        elif empleados >= 20:
            score += 25
        elif empleados >= 10:
            score += 15
        else:
            score += 8
        if cel and cel.startswith("3") and len(cel) == 10:
            score += 10
        if correo:
            score += 10
        score = min(score, 100)

        empresas[clave] = {
            "fuente": f"RNT Activo ({categoria.title() or 'Turismo/Hotelería'})",
            "tipo_lead": "para_llamar",
            "nombre": nombre,
            "nit": nit,
            "ciudad": municipio,
            "departamento": departamento.title(),
            "macrosector": subcat or categoria or "Hotelería / Turismo",
            "ciiu": "",
            "nicho_dotacion": nicho,
            "num_empleados": empleados,
            "capacidad_info": f"{empleados} empleados" + (f" · {habitaciones} hab." if habitaciones > 0 else ""),
            "contacto_nombre": "",
            "telefono": telefono_principal,
            "celular": cel if (cel.startswith("3") and len(cel) == 10) else "",
            "correo": correo,
            "sitio_web": "",
            "direccion": direccion,
            "potencial_score": score,
            "potencial_nivel": "ALTO" if score >= 75 else "MEDIO",
            "guion_llamada": _generar_guion_llamada(nombre, nicho, "", empleados),
            "ingresos_billones_cop": 0.0,
            "anio_corte": str(fila.get("ano") or ""),
            "link_linkedin": generar_link_linkedin(nombre, municipio),
            "link_google": generar_link_google(nombre, municipio),
        }

    lista = sorted(
        empresas.values(),
        key=lambda x: (x["potencial_score"], x["num_empleados"]),
        reverse=True,
    )
    return lista[:limite]


def buscar_clinicas_ips_para_llamar(
    departamento: str = DEPARTAMENTO_DEFAULT,
    limite: int = 35,
) -> List[Dict[str, Any]]:
    """
    Busca clínicas, hospitales e IPS de Antioquia con teléfono, correo y nombre del gerente.
    Agrupa por sede/NIT sumando capacidad instalada (camas, consultorios, salas).
    """
    depto = departamento.strip().upper()
    params = {
        "$where": f"upper(departamento) like '%{depto}%' AND tel_fono IS NOT NULL",
        "$limit": 600,
    }

    resp = requests.get(IPS_URL, params=params, headers=HTTP_HEADERS, timeout=30)
    resp.raise_for_status()
    filas = resp.json()

    ips_map: Dict[str, Dict[str, Any]] = {}
    for fila in filas:
        nombre = (fila.get("nom_sede_ips") or fila.get("nombre_prestador") or "").strip()
        if not nombre:
            continue

        tel = _limpiar_telefono(fila.get("tel_fono"))
        if not tel:
            continue

        nit = str(fila.get("nit_ips") or "").strip()
        clave = nit or nombre.upper()
        cap = _parse_int(fila.get("num_cantidad_capacidad_instalada"))

        if clave in ips_map:
            ips_map[clave]["capacidad_total"] += cap
            continue

        gerente = (fila.get("gerente") or "").strip()
        municipio = (fila.get("municipio") or "Medellín").strip().title()
        correo = (fila.get("email") or "").strip()
        direccion = (fila.get("direcci_n") or "").strip()
        naturaleza = (fila.get("naturaleza") or "Privada").strip()

        ips_map[clave] = {
            "fuente": f"IPS / Clínica ({naturaleza})",
            "tipo_lead": "para_llamar",
            "nombre": nombre,
            "nit": nit,
            "ciudad": municipio,
            "departamento": departamento.title(),
            "macrosector": f"Salud / IPS ({naturaleza})",
            "ciiu": "",
            "nicho_dotacion": "salud",
            "num_empleados": 0,
            "capacidad_total": cap,
            "contacto_nombre": gerente.title() if gerente else "",
            "telefono": tel,
            "celular": tel if (tel.startswith("3") and len(tel) == 10) else "",
            "correo": correo,
            "sitio_web": "",
            "direccion": direccion,
            "ingresos_billones_cop": 0.0,
            "anio_corte": "REPS",
            "link_linkedin": generar_link_linkedin(nombre, municipio),
            "link_google": generar_link_google(nombre, municipio),
        }

    resultados = []
    for item in ips_map.values():
        cap_total = item.pop("capacidad_total", 0)
        score = 50
        if cap_total >= 30:
            score += 30
        elif cap_total >= 10:
            score += 20
        elif cap_total >= 4:
            score += 12
        if item["contacto_nombre"]:
            score += 10
        if item["correo"]:
            score += 10
        score = min(score, 100)

        item["capacidad_info"] = f"{cap_total} camas/salas/consultorios" if cap_total > 0 else "IPS Habilitada"
        item["potencial_score"] = score
        item["potencial_nivel"] = "ALTO" if score >= 75 else "MEDIO"
        item["guion_llamada"] = _generar_guion_llamada(
            item["nombre"], "salud", item["contacto_nombre"], 0
        )
        resultados.append(item)

    resultados.sort(key=lambda x: x["potencial_score"], reverse=True)
    return resultados[:limite]


def buscar_lista_para_llamar(
    departamento: str = DEPARTAMENTO_DEFAULT,
    limite_rnt: int = 35,
    limite_ips: int = 35,
) -> List[Dict[str, Any]]:
    """Combina empresas de alto potencial con teléfono real listas para llamar."""
    combinadas: List[Dict[str, Any]] = []
    try:
        combinadas.extend(buscar_empresas_rnt_para_llamar(departamento=departamento, limite=limite_rnt))
    except Exception as e:
        print(f"      [!] Error RNT: {e}")

    try:
        combinadas.extend(buscar_clinicas_ips_para_llamar(departamento=departamento, limite=limite_ips))
    except Exception as e:
        print(f"      [!] Error IPS: {e}")

    combinadas.sort(key=lambda x: (x["potencial_score"], x["num_empleados"]), reverse=True)
    return combinadas


if __name__ == "__main__":
    print("Probando buscador de empresas con alto potencial para llamar...")
    lista = buscar_lista_para_llamar("Antioquia", limite_rnt=5, limite_ips=5)
    print(f"Encontradas: {len(lista)}")
    for e in lista[:6]:
        print(
            f"  [{e['potencial_nivel']} {e['potencial_score']}pts] {e['nombre']} | "
            f"{e['ciudad']} | Tel: {e['telefono']} | {e['capacidad_info']} | Gerente: {e['contacto_nombre']}"
        )
