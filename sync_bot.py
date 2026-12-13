"""
Script 24/7 para ejecutar desde GitHub Actions (o localmente) y alimentar Firebase Firestore.
Combina todas las fuentes gratuitas:
  1. SECOP II (Antioquia + Colombia)
  2. SuperSociedades (Grandes Empresas de Antioquia)
  3. OpenStreetMap Valle de Aburrá (Negocios locales con correo/teléfono)
  4. Radar de Noticias y Expansión (Google News RSS)
"""

import argparse
from typing import Any, Dict, List

from buscador_empresas import buscar_grandes_empresas, buscar_negocios_locales_medellin
from firebase_sync import sincronizar_leads_firestore
from fuente_noticias import buscar_senales_expansion
from secop_monitor import buscar_licitaciones_secop


def ejecutar_bot_24_7(
    departamento: str = "Antioquia",
    limite_secop: int = 40,
    limite_grandes: int = 35,
    limite_locales: int = 35,
    limite_noticias: int = 6,
    solo_probar: bool = False,
) -> None:
    licitaciones: List[Dict[str, Any]] = []
    empresas: List[Dict[str, Any]] = []

    print(f"[1/4] Buscando licitaciones SECOP II ({departamento})...")
    try:
        licitaciones = buscar_licitaciones_secop(
            departamento=departamento,
            dias_atras=120,
            limite=limite_secop,
        )
        print(f"      -> {len(licitaciones)} licitaciones encontradas.")
    except Exception as e:
        print(f"      [!] Error SECOP II: {e}")

    print(f"[2/4] Buscando grandes empresas SuperSociedades ({departamento})...")
    try:
        grandes = buscar_grandes_empresas(
            departamento=departamento,
            limite=limite_grandes,
        )
        empresas.extend(grandes)
        print(f"      -> {len(grandes)} grandes empresas encontradas.")
    except Exception as e:
        print(f"      [!] Error SuperSociedades: {e}")

    print("[3/4] Buscando negocios locales Medellín / Valle de Aburrá...")
    try:
        locales = buscar_negocios_locales_medellin(
            limite=limite_locales,
            enriquecer_web=True,
        )
        empresas.extend(locales)
        print(f"      -> {len(locales)} negocios locales encontrados.")
    except Exception as e:
        print(f"      [!] Error OpenStreetMap: {e}")

    print("[4/4] Buscando señales de expansión y nuevas aperturas (Noticias Colombia)...")
    try:
        senales = buscar_senales_expansion(limite_por_consulta=limite_noticias)
        empresas.extend(senales)
        print(f"      -> {len(senales)} señales de expansión encontradas.")
    except Exception as e:
        print(f"      [!] Error Radar Noticias: {e}")

    if solo_probar:
        print(
            f"\n[MODO PRUEBA] Total recolectado: {len(licitaciones)} licitaciones + "
            f"{len(empresas)} empresas/señales. (No se subió a Firebase)"
        )
        return

    print("\nSincronizando con Firebase Firestore (proyecto 'distripako')...")
    resumen = sincronizar_leads_firestore(licitaciones=licitaciones, empresas=empresas)
    print(
        f"¡Sincronización completa! Revisados: {resumen['total_revisados']} | "
        f"Nuevos: {resumen['nuevos']} | Actualizados: {resumen['actualizados']}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bot 24/7 Distripako -> Firebase Firestore")
    parser.add_argument("--depto", default="Antioquia", help="Departamento (Antioquia o TODOS)")
    parser.add_argument("--dry-run", action="store_true", help="Solo prueba las fuentes sin subir a Firebase")
    args = parser.parse_args()

    ejecutar_bot_24_7(departamento=args.depto, solo_probar=args.dry_run)
