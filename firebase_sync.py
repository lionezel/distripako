"""
Motor de sincronización con Firebase Firestore (proyecto 'distripako').
Soporta:
  - Variable de entorno FIREBASE_SERVICE_ACCOUNT_JSON (ideal para GitHub Actions 24/7)
  - Archivo local firebase-service-account.json (para pruebas locales)

Nunca duplica clientes y respeta el estado/notas que tú actualices en la App.
"""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

import firebase_admin
from firebase_admin import credentials, firestore

from config import BASE_DIR
from generador_correos import generar_propuesta_empresa


def inicializar_firestore():
    """Inicializa Firebase Admin SDK y retorna el cliente de Firestore."""
    if not firebase_admin._apps:
        env_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
        local_path = BASE_DIR / "firebase-service-account.json"

        if env_json:
            cred_dict = json.loads(env_json)
            cred = credentials.Certificate(cred_dict)
        elif local_path.exists():
            cred = credentials.Certificate(str(local_path))
        else:
            raise FileNotFoundError(
                "No se encontraron credenciales de Firebase.\n"
                "Coloca 'firebase-service-account.json' en la raíz del proyecto "
                "o configura el secreto FIREBASE_SERVICE_ACCOUNT_JSON en GitHub."
            )

        firebase_admin.initialize_app(cred)

    return firestore.client()


def _generar_doc_id(prefijo: str, clave_unica: str) -> str:
    digest = hashlib.sha256(f"{prefijo}:{clave_unica.strip().lower()}".encode("utf-8")).hexdigest()[:20]
    return f"{prefijo}_{digest}"


def _normalizar_licitacion_a_lead(lic: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    clave = lic.get("referencia") or lic.get("url_secop") or f"{lic.get('entidad')}_{lic.get('nombre_proceso')}"
    doc_id = _generar_doc_id("secop", clave)

    entidad = lic.get("entidad", "Entidad Pública")
    ciudad = lic.get("ciudad") or lic.get("departamento") or "Antioquia"
    precio = float(lic.get("precio_base") or 0.0)
    proceso = lic.get("nombre_proceso") or lic.get("descripcion") or "Proceso de Dotación"

    asunto = f"Participación / Cotización de dotaciones - {entidad}"
    mensaje_wa = (
        f"Licitación SECOP II ({lic.get('relevancia', 'ALTA')}): {entidad} ({ciudad}) | "
        f"Presupuesto: ${precio:,.0f} COP | {proceso[:120]}"
    )

    data = {
        "tipo": "secop",
        "fuente": "SECOP II (Licitación Pública)",
        "relevancia": lic.get("relevancia", "ALTA"),
        "nombre": entidad,
        "subtitulo": proceso[:180],
        "descripcion": (lic.get("descripcion") or "")[:800],
        "nit": lic.get("nit_entidad", ""),
        "ciudad": ciudad,
        "departamento": lic.get("departamento", "Antioquia"),
        "sector": f"Sector Público ({lic.get('modalidad', '')})",
        "nicho_dotacion": "licitacion_publica",
        "presupuesto_cop": precio,
        "ingresos_billones_cop": 0.0,
        "estado_secop": lic.get("estado", ""),
        "fase_secop": lic.get("fase", ""),
        "fecha_publicacion": lic.get("fecha_publicacion", ""),
        "telefono": "",
        "correo": "",
        "sitio_web": lic.get("url_secop", ""),
        "url_externa": lic.get("url_secop", ""),
        "link_linkedin": "",
        "link_google": "",
        "asunto_correo": asunto,
        "cuerpo_correo": (
            f"Proceso SECOP II: {proceso}\n"
            f"Entidad: {entidad} (NIT: {lic.get('nit_entidad', '')})\n"
            f"Presupuesto base: ${precio:,.0f} COP\n"
            f"Estado / Fase: {lic.get('estado', '')} - {lic.get('fase', '')}\n"
            f"Enlace directo: {lic.get('url_secop', '')}"
        ),
        "mensaje_whatsapp": mensaje_wa,
        "mailto_link": "",
    }
    return doc_id, data


def _normalizar_empresa_a_lead(emp: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    tipo = emp.get("tipo_lead")
    if not tipo:
        fuente = (emp.get("fuente") or "").lower()
        if "supersociedades" in fuente:
            tipo = "gran_empresa"
        elif "noticias" in fuente:
            tipo = "noticia_expansion"
        else:
            tipo = "negocio_local"

    clave = emp.get("nit") or f"{emp.get('nombre', '')}_{emp.get('ciudad', '')}"
    doc_id = _generar_doc_id(tipo, clave)

    propuesta = generar_propuesta_empresa(emp)

    data = {
        "tipo": tipo,
        "fuente": emp.get("fuente", "Prospección"),
        "relevancia": emp.get("potencial_nivel") or ("ALTA" if (emp.get("correo") or emp.get("ingresos_billones_cop", 0) >= 0.05) else "MEDIA"),
        "nombre": emp.get("nombre", ""),
        "subtitulo": f"{propuesta['sector_legible']} · {emp.get('ciudad', 'Medellín')}",
        "descripcion": emp.get("direccion") or f"Macrosector: {emp.get('macrosector', '')}",
        "nit": emp.get("nit", ""),
        "ciudad": emp.get("ciudad", "Medellín"),
        "departamento": emp.get("departamento", "Antioquia"),
        "sector": propuesta["sector_legible"],
        "nicho_dotacion": emp.get("nicho_dotacion", "corporativo"),
        "presupuesto_cop": 0.0,
        "ingresos_billones_cop": float(emp.get("ingresos_billones_cop") or 0.0),
        "num_empleados": int(emp.get("num_empleados") or 0),
        "capacidad_info": emp.get("capacidad_info", ""),
        "contacto_nombre": emp.get("contacto_nombre", ""),
        "potencial_score": int(emp.get("potencial_score") or 50),
        "potencial_nivel": emp.get("potencial_nivel", "MEDIO"),
        "guion_llamada": emp.get("guion_llamada", ""),
        "estado_secop": "",
        "fase_secop": "",
        "fecha_publicacion": emp.get("fecha_publicacion") or emp.get("anio_corte") or "",
        "telefono": emp.get("telefono", ""),
        "celular": emp.get("celular", ""),
        "correo": emp.get("correo", ""),
        "sitio_web": emp.get("sitio_web", ""),
        "url_externa": emp.get("sitio_web", ""),
        "link_linkedin": emp.get("link_linkedin", ""),
        "link_google": emp.get("link_google", ""),
        "asunto_correo": propuesta["asunto"],
        "cuerpo_correo": propuesta["cuerpo_correo"],
        "mensaje_whatsapp": propuesta["mensaje_whatsapp_linkedin"],
        "mailto_link": propuesta["mailto_link"],
    }
    return doc_id, data


def sincronizar_leads_firestore(
    licitaciones: List[Dict[str, Any]],
    empresas: List[Dict[str, Any]],
) -> Dict[str, int]:
    """
    Sube los leads a Firestore sin duplicarlos y preservando el estado CRM del usuario.
    """
    db = inicializar_firestore()
    leads_ref = db.collection("leads")

    ahora_iso = datetime.now(timezone.utc).isoformat()
    items_a_procesar: List[Tuple[str, Dict[str, Any]]] = []

    for lic in licitaciones:
        items_a_procesar.append(_normalizar_licitacion_a_lead(lic))
    for emp in empresas:
        items_a_procesar.append(_normalizar_empresa_a_lead(emp))

    nuevos = 0
    actualizados = 0

    for doc_id, payload in items_a_procesar:
        doc_ref = leads_ref.document(doc_id)
        snap = doc_ref.get()

        if not snap.exists:
            payload["estado"] = "Nuevo"
            payload["resultado_llamada"] = "Pendiente"
            payload["notas"] = ""
            payload["creado_en"] = firestore.SERVER_TIMESTAMP
            payload["creado_en_iso"] = ahora_iso
            payload["ultima_vez_visto"] = ahora_iso
            doc_ref.set(payload)
            nuevos += 1
        else:
            # No sobrescribir estado ni notas del usuario
            update_data = {
                "ultima_vez_visto": ahora_iso,
                "estado_secop": payload.get("estado_secop", ""),
                "fase_secop": payload.get("fase_secop", ""),
            }
            if payload.get("correo") and not snap.to_dict().get("correo"):
                update_data["correo"] = payload["correo"]
                update_data["mailto_link"] = payload["mailto_link"]
            if payload.get("telefono") and not snap.to_dict().get("telefono"):
                update_data["telefono"] = payload["telefono"]
            doc_ref.update(update_data)
            actualizados += 1

    # Registrar auditoría de la corrida del bot 24/7
    db.collection("corridas_bot").add(
        {
            "fecha": firestore.SERVER_TIMESTAMP,
            "fecha_iso": ahora_iso,
            "total_revisados": len(items_a_procesar),
            "nuevos_guardados": nuevos,
            "actualizados": actualizados,
            "licitaciones_encontradas": len(licitaciones),
            "empresas_encontradas": len(empresas),
        }
    )

    return {
        "total_revisados": len(items_a_procesar),
        "nuevos": nuevos,
        "actualizados": actualizados,
    }
