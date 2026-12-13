"""
Bot Comercial de Dotaciones - Distripako (Colombia / Antioquia).
Punto de entrada principal con menú interactivo y soporte por línea de comandos.
"""

import argparse
import sys
from typing import Any, Dict, List

from buscador_empresas import buscar_grandes_empresas, buscar_negocios_locales_medellin
from config import DEPARTAMENTO_DEFAULT
from exportador import exportar_reporte_completo
from secop_monitor import buscar_licitaciones_secop


def ejecutar_busqueda(
    incluir_secop: bool = True,
    incluir_grandes: bool = True,
    incluir_locales: bool = True,
    departamento: str = DEPARTAMENTO_DEFAULT,
    dias_secop: int = 120,
    limite_secop: int = 50,
    limite_grandes: int = 30,
    limite_locales: int = 30,
    enriquecer_web: bool = True,
) -> None:
    licitaciones: List[Dict[str, Any]] = []
    empresas: List[Dict[str, Any]] = []

    if incluir_secop:
        print(f"\n[1/3] Buscando licitaciones de dotación en SECOP II ({departamento})...")
        try:
            licitaciones = buscar_licitaciones_secop(
                departamento=departamento,
                dias_atras=dias_secop,
                limite=limite_secop,
            )
            print(f"      -> {len(licitaciones)} licitaciones relevantes encontradas.")
        except Exception as e:
            print(f"      [!] Error consultando SECOP II: {e}")

    if incluir_grandes:
        print(f"\n[2/3] Buscando grandes empresas en SuperSociedades ({departamento})...")
        try:
            grandes = buscar_grandes_empresas(
                departamento=departamento,
                limite=limite_grandes,
            )
            empresas.extend(grandes)
            print(f"      -> {len(grandes)} grandes empresas encontradas.")
        except Exception as e:
            print(f"      [!] Error consultando SuperSociedades: {e}")

    if incluir_locales:
        print("\n[3/3] Buscando negocios locales en Medellín / Valle de Aburrá (OpenStreetMap)...")
        try:
            locales = buscar_negocios_locales_medellin(
                limite=limite_locales,
                enriquecer_web=enriquecer_web,
            )
            con_correo = sum(1 for x in locales if x.get("correo"))
            empresas.extend(locales)
            print(f"      -> {len(locales)} negocios encontrados ({con_correo} con correo público).")
        except Exception as e:
            print(f"      [!] Error consultando OpenStreetMap: {e}")

    if not licitaciones and not empresas:
        print("\nNo se encontraron resultados con los filtros actuales.")
        return

    print("\nGenerando reporte Excel y correos personalizados...")
    archivos = exportar_reporte_completo(licitaciones=licitaciones, empresas=empresas)

    print("\n" + "=" * 65)
    print("  ¡REPORTE GENERADO CON ÉXITO!")
    print("=" * 65)
    print(f"  Excel completo:  {archivos['excel']}")
    if empresas:
        print(f"  Correos (.txt):  {archivos['correos_txt']}")
    print("=" * 65)


def menu_interactivo() -> None:
    print("\n" + "=" * 65)
    print("  BOT COMERCIAL DE DOTACIONES - DISTRIPAKO (COLOMBIA)")
    print("=" * 65)
    print("  1. Ejecutar TODO (SECOP II Antioquia + Grandes Empresas + Locales)")
    print("  2. Solo monitor de licitaciones SECOP II (Antioquia)")
    print("  3. Solo monitor de licitaciones SECOP II (TODA Colombia)")
    print("  4. Solo buscador de Grandes Empresas en Antioquia")
    print("  5. Solo negocios locales Medellín / Valle de Aburrá (con correo/tel)")
    print("  0. Salir")
    print("-" * 65)

    opcion = input("Elige una opción (1-5): ").strip()
    if opcion == "1":
        ejecutar_busqueda(
            incluir_secop=True,
            incluir_grandes=True,
            incluir_locales=True,
            departamento="Antioquia",
        )
    elif opcion == "2":
        ejecutar_busqueda(
            incluir_secop=True,
            incluir_grandes=False,
            incluir_locales=False,
            departamento="Antioquia",
        )
    elif opcion == "3":
        ejecutar_busqueda(
            incluir_secop=True,
            incluir_grandes=False,
            incluir_locales=False,
            departamento="TODOS",
            limite_secop=80,
        )
    elif opcion == "4":
        ejecutar_busqueda(
            incluir_secop=False,
            incluir_grandes=True,
            incluir_locales=False,
            departamento="Antioquia",
            limite_grandes=60,
        )
    elif opcion == "5":
        ejecutar_busqueda(
            incluir_secop=False,
            incluir_grandes=False,
            incluir_locales=True,
            limite_locales=40,
        )
    elif opcion == "0":
        print("Hasta pronto.")
    else:
        print("Opción no válida.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bot comercial gratuito de licitaciones SECOP II y prospección de empresas en Colombia."
    )
    parser.add_argument("--todo", action="store_true", help="Ejecuta SECOP II + Grandes Empresas + Locales")
    parser.add_argument("--secop", action="store_true", help="Busca licitaciones en SECOP II")
    parser.add_argument("--grandes", action="store_true", help="Busca grandes empresas en SuperSociedades")
    parser.add_argument("--locales", action="store_true", help="Busca negocios locales en Valle de Aburrá")
    parser.add_argument("--depto", default=DEPARTAMENTO_DEFAULT, help="Departamento (ej. Antioquia o TODOS)")
    parser.add_argument("--dias", type=int, default=120, help="Días atrás en SECOP II")
    parser.add_argument("--limite", type=int, default=30, help="Límite de resultados por fuente")
    parser.add_argument("--sin-web", action="store_true", help="No visitar sitios web para extraer correos")

    args = parser.parse_args()

    if any([args.todo, args.secop, args.grandes, args.locales]):
        ejecutar_busqueda(
            incluir_secop=args.todo or args.secop,
            incluir_grandes=args.todo or args.grandes,
            incluir_locales=args.todo or args.locales,
            departamento=args.depto,
            dias_secop=args.dias,
            limite_secop=args.limite,
            limite_grandes=args.limite,
            limite_locales=args.limite,
            enriquecer_web=not args.sin_web,
        )
    else:
        menu_interactivo()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelado por el usuario.")
        sys.exit(0)
