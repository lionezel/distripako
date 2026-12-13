"""
Exportador a Excel (.xlsx) estilizado y archivo de borradores de correo (.txt).
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from config import RESULTADOS_DIR
from generador_correos import generar_propuesta_empresa

# Estilos visuales del Excel
FILL_HEADER = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
FILL_ALTA = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
FILL_MEDIA = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
FONT_HEADER = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
FONT_NORMAL = Font(name="Calibri", size=10, color="111111")
FONT_LINK = Font(name="Calibri", size=10, color="0563C1", underline="single")
ALIGN_WRAP = Alignment(vertical="top", wrap_text=True)
ALIGN_HEADER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _estilizar_encabezado(ws, headers: List[str], anchos: List[int]) -> None:
    ws.append(headers)
    ws.row_dimensions[1].height = 28
    for idx, ancho in enumerate(anchos, start=1):
        cell = ws.cell(row=1, column=idx)
        cell.fill = FILL_HEADER
        cell.font = FONT_HEADER
        cell.alignment = ALIGN_HEADER
        ws.column_dimensions[get_column_letter(idx)].width = ancho
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"


def _agregar_link(cell, url: str, etiqueta: str) -> None:
    if url:
        cell.value = etiqueta
        cell.hyperlink = url
        cell.font = FONT_LINK
    else:
        cell.value = ""
        cell.font = FONT_NORMAL


def exportar_reporte_completo(
    licitaciones: List[Dict[str, Any]],
    empresas: List[Dict[str, Any]],
    prefijo: str = "reporte_distripako",
) -> Dict[str, Path]:
    """
    Genera un libro Excel con:
      1. Licitaciones SECOP II
      2. Empresas Prospecto (con links a LinkedIn, Google y mailto)
      3. Correos y WhatsApp Listos
    También genera un archivo .txt con los correos listos para copiar y pegar.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_xlsx = RESULTADOS_DIR / f"{prefijo}_{timestamp}.xlsx"
    ruta_txt = RESULTADOS_DIR / f"correos_listos_{timestamp}.txt"

    wb = openpyxl.Workbook()
    # Eliminar hoja por defecto al final si creamos nuevas
    primera_hoja = wb.active

    # === HOJA 1: LICITACIONES SECOP II ===
    ws_secop = primera_hoja
    ws_secop.title = "Licitaciones SECOP II"
    headers_secop = [
        "Relevancia",
        "Fecha Publicación",
        "Entidad",
        "NIT",
        "Ciudad",
        "Departamento",
        "Estado",
        "Fase",
        "Modalidad",
        "Presupuesto Base (COP)",
        "Nombre del Proceso",
        "Descripción",
        "Enlace SECOP II",
    ]
    anchos_secop = [12, 16, 36, 15, 18, 16, 18, 22, 26, 22, 38, 50, 20]
    _estilizar_encabezado(ws_secop, headers_secop, anchos_secop)

    for row_idx, lic in enumerate(licitaciones, start=2):
        valores = [
            lic.get("relevancia", ""),
            lic.get("fecha_publicacion", ""),
            lic.get("entidad", ""),
            lic.get("nit_entidad", ""),
            lic.get("ciudad", ""),
            lic.get("departamento", ""),
            lic.get("estado", ""),
            lic.get("fase", ""),
            lic.get("modalidad", ""),
            lic.get("precio_base", 0.0),
            lic.get("nombre_proceso", ""),
            lic.get("descripcion", ""),
            "",
        ]
        ws_secop.append(valores)
        for col_idx in range(1, len(headers_secop) + 1):
            cell = ws_secop.cell(row=row_idx, column=col_idx)
            cell.font = FONT_NORMAL
            cell.alignment = ALIGN_WRAP

        # Formato de color por relevancia
        rel_cell = ws_secop.cell(row=row_idx, column=1)
        if lic.get("relevancia") == "ALTA":
            rel_cell.fill = FILL_ALTA
        elif lic.get("relevancia") == "MEDIA":
            rel_cell.fill = FILL_MEDIA

        # Formato moneda COP
        precio_cell = ws_secop.cell(row=row_idx, column=10)
        precio_cell.number_format = "$ #,##0"

        # Link clickeable a SECOP II
        _agregar_link(
            ws_secop.cell(row=row_idx, column=13),
            lic.get("url_secop", ""),
            "Abrir en SECOP II",
        )

    # === HOJA 2: EMPRESAS PROSPECTO ===
    ws_emp = wb.create_sheet(title="Empresas Prospecto")
    headers_emp = [
        "Empresa",
        "Fuente",
        "Nicho Dotación",
        "Macrosector",
        "NIT",
        "Ciudad",
        "Ingresos (Billones COP)",
        "Teléfono",
        "Correo",
        "Sitio Web",
        "Buscar Compras en LinkedIn",
        "Buscar en Google",
        "Enviar Correo (1 clic)",
        "Estado Seguimiento",
        "Notas",
    ]
    anchos_emp = [34, 28, 24, 18, 15, 16, 20, 18, 28, 24, 24, 18, 20, 18, 30]
    _estilizar_encabezado(ws_emp, headers_emp, anchos_emp)

    # === HOJA 3: CORREOS Y WHATSAPP LISTOS ===
    ws_mail = wb.create_sheet(title="Correos y WhatsApp")
    headers_mail = [
        "Empresa",
        "Correo Destino",
        "Teléfono",
        "Sector",
        "Asunto del Correo",
        "Cuerpo del Correo (Copiar y Pegar)",
        "Mensaje Corto WhatsApp / LinkedIn",
    ]
    anchos_mail = [32, 26, 18, 26, 40, 70, 55]
    _estilizar_encabezado(ws_mail, headers_mail, anchos_mail)

    bloques_txt: List[str] = []

    for row_idx, emp in enumerate(empresas, start=2):
        propuesta = generar_propuesta_empresa(emp)

        valores_emp = [
            emp.get("nombre", ""),
            emp.get("fuente", ""),
            propuesta["sector_legible"],
            emp.get("macrosector", ""),
            emp.get("nit", ""),
            emp.get("ciudad", ""),
            emp.get("ingresos_billones_cop", 0.0) or "",
            emp.get("telefono", ""),
            emp.get("correo", ""),
            "",
            "",
            "",
            "",
            "Pendiente",
            "",
        ]
        ws_emp.append(valores_emp)
        for col_idx in range(1, len(headers_emp) + 1):
            cell = ws_emp.cell(row=row_idx, column=col_idx)
            cell.font = FONT_NORMAL
            cell.alignment = ALIGN_WRAP

        if emp.get("ingresos_billones_cop"):
            ws_emp.cell(row=row_idx, column=7).number_format = "$ #,##0.00"

        web_url = emp.get("sitio_web", "")
        if web_url and not web_url.startswith(("http://", "https://")):
            web_url = "https://" + web_url
        _agregar_link(ws_emp.cell(row=row_idx, column=10), web_url, web_url)
        _agregar_link(
            ws_emp.cell(row=row_idx, column=11),
            emp.get("link_linkedin", ""),
            "Buscar en LinkedIn",
        )
        _agregar_link(
            ws_emp.cell(row=row_idx, column=12),
            emp.get("link_google", ""),
            "Buscar en Google",
        )
        _agregar_link(
            ws_emp.cell(row=row_idx, column=13),
            propuesta["mailto_link"],
            "Abrir Correo Listo" if propuesta["mailto_link"] else "",
        )

        # Fila en hoja de correos
        ws_mail.append(
            [
                emp.get("nombre", ""),
                emp.get("correo", ""),
                emp.get("telefono", ""),
                propuesta["sector_legible"],
                propuesta["asunto"],
                propuesta["cuerpo_correo"],
                propuesta["mensaje_whatsapp_linkedin"],
            ]
        )
        for col_idx in range(1, len(headers_mail) + 1):
            c = ws_mail.cell(row=row_idx, column=col_idx)
            c.font = FONT_NORMAL
            c.alignment = ALIGN_WRAP
        ws_mail.row_dimensions[row_idx].height = 140

        bloques_txt.append(
            f"{'=' * 70}\n"
            f"EMPRESA: {emp.get('nombre', '')} ({emp.get('ciudad', '')})\n"
            f"SECTOR: {propuesta['sector_legible']}\n"
            f"CORREO: {emp.get('correo') or '(Buscar en Google/LinkedIn)'}\n"
            f"TELÉFONO: {emp.get('telefono') or '(No registrado)'}\n"
            f"LINKEDIN: {emp.get('link_linkedin', '')}\n"
            f"ASUNTO: {propuesta['asunto']}\n"
            f"{'-' * 70}\n"
            f"{propuesta['cuerpo_correo']}\n"
            f"{'-' * 70}\n"
            f"MENSAJE WHATSAPP / LINKEDIN:\n{propuesta['mensaje_whatsapp_linkedin']}\n"
        )

    wb.save(ruta_xlsx)

    if bloques_txt:
        ruta_txt.write_text("\n".join(bloques_txt), encoding="utf-8")

    return {"excel": ruta_xlsx, "correos_txt": ruta_txt}
