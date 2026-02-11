#!/usr/bin/env python
"""
Script para crear/migrar empresas en deployment multi-tenant

MODOS DE OPERACIÓN:
1. --demo: Crea empresa DEMO con datos de ejemplo (para nuevas instalaciones)
2. --migrate: Migra empresa existente a multi-tenant
3. --nueva: Crea una nueva empresa (elimina DEMO si existe)

Uso:
    # En producción - migrar empresa existente
    python setup_empresa.py --migrate --production

    # En producción - crear empresa demo (nuevas instalaciones)
    python setup_empresa.py --demo --production

    # Crear nueva empresa real (elimina demo automáticamente)
    python setup_empresa.py --nueva --production

    # En desarrollo (testing)
    python setup_empresa.py --demo
"""
import os
import sys
import django
import argparse

# Colores para output
GREEN = '\033[0;32m'
YELLOW = '\033[1;33m'
RED = '\033[0;31m'
BLUE = '\033[0;34m'
CYAN = '\033[0;36m'
NC = '\033[0m'  # No Color


def print_header(text):
    print(f"\n{BLUE}{'=' * 70}{NC}")
    print(f"{BLUE}  {text}{NC}")
    print(f"{BLUE}{'=' * 70}{NC}\n")


def print_success(text):
    print(f"{GREEN}✓ {text}{NC}")


def print_warning(text):
    print(f"{YELLOW}⚠ {text}{NC}")


def print_error(text):
    print(f"{RED}✗ {text}{NC}")


def print_info(text):
    print(f"{CYAN}ℹ {text}{NC}")


def setup_django(is_production):
    """Configurar Django con el settings correcto"""
    if is_production:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'minerp.settings.production')
        print_success("Usando configuración de PRODUCCIÓN")
    else:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'minerp.settings.development')
        print_success("Usando configuración de DESARROLLO")

    django.setup()


def aplicar_migraciones_core(is_production):
    """Aplicar migraciones de core automáticamente"""
    import subprocess

    print_info("Aplicando migraciones de core...")

    settings = 'minerp.settings.production' if is_production else 'minerp.settings.development'

    try:
        result = subprocess.run(
            ['python', 'manage.py', 'migrate', 'core', f'--settings={settings}', '--noinput'],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print_success("Migraciones de core aplicadas exitosamente")
            return True
        else:
            print_error(f"Error al aplicar migraciones: {result.stderr}")
            return False
    except Exception as e:
        print_error(f"Error ejecutando migrate: {str(e)}")
        return False


def verificar_tabla_empresa():
    """Verificar que la tabla core_empresa existe"""
    from django.db import connection

    try:
        with connection.cursor() as cursor:
            # Intentar una query simple
            cursor.execute("SELECT COUNT(*) FROM core_empresa")
            cursor.fetchone()
        print_success("Tabla core_empresa existe")
        return True
    except Exception:
        return False


def crear_empresa_demo():
    """Crear empresa DEMO con datos de ejemplo"""
    from apps.core.models import Empresa

    print_info("Creando empresa DEMO para pruebas...")

    empresa, created = Empresa.objects.get_or_create(
        ruc='00000000001',  # RUC especial que identifica empresa DEMO
        defaults={
            'nombre_comercial': 'MinERP Demo',
            'razon_social': 'Empresa de Demostración MinERP S.A.C.',
            'color_principal': '#6366f1',  # Azul indigo
            'activa': True,
            'es_demo': True  # Flag especial (agregar al modelo si no existe)
        }
    )

    if created:
        print_success(f"✨ Empresa DEMO creada: {empresa.nombre_comercial} (ID: {empresa.id})")
        print_info("  Esta empresa contiene datos de ejemplo para explorar el sistema")
        print_info("  Se eliminará automáticamente al crear la primera empresa real")
    else:
        print_warning(f"Empresa DEMO ya existía: {empresa.nombre_comercial} (ID: {empresa.id})")

    return empresa


def migrar_empresa_existente():
    """Migrar la empresa existente a multi-tenant"""
    from apps.core.models import Empresa

    print_info("Migrando empresa existente...")

    # Buscar si ya existe una empresa (la primera creada)
    empresa = Empresa.objects.first()
    if empresa:
        print_success(f"Empresa encontrada: {empresa.nombre_comercial} (ID: {empresa.id})")
        return empresa

    # Pedir datos
    print(f"\n{YELLOW}Ingresa los datos de la empresa:{NC}")
    nombre_comercial = input("  Nombre comercial: ").strip()
    razon_social = input("  Razón social: ").strip() or nombre_comercial
    ruc = input("  RUC: ").strip() or "20000000001"
    color = input("  Color principal [#a855f7]: ").strip() or "#a855f7"

    print()

    # Crear empresa
    empresa = Empresa.objects.create(
        nombre_comercial=nombre_comercial,
        razon_social=razon_social,
        ruc=ruc,
        color_principal=color,
        activa=True,
        es_demo=False
    )

    print_success(f"Empresa migrada: {empresa.nombre_comercial} (ID: {empresa.id})")
    return empresa


def crear_empresa_nueva():
    """Crear una nueva empresa (elimina DEMO si existe)"""
    from apps.core.models import Empresa

    print_header("CREAR NUEVA EMPRESA")

    # Verificar y eliminar empresa DEMO
    demo = Empresa.objects.filter(ruc='00000000001').first()
    if demo:
        print_warning(f"Se encontró empresa DEMO: {demo.nombre_comercial}")
        confirmar = input(f"{YELLOW}¿Eliminar empresa DEMO y todos sus datos? (s/N): {NC}").strip().lower()

        if confirmar == 's':
            # Eliminar empresa demo (CASCADE eliminará todos los datos relacionados)
            nombre_demo = demo.nombre_comercial
            demo.delete()
            print_success(f"Empresa DEMO '{nombre_demo}' eliminada con todos sus datos")
        else:
            print_info("Empresa DEMO se mantendrá")

    # Pedir datos de nueva empresa
    print(f"\n{YELLOW}Ingresa los datos de tu empresa:{NC}")
    nombre_comercial = input("  Nombre comercial: ").strip()
    if not nombre_comercial:
        print_error("Nombre comercial es obligatorio")
        sys.exit(1)

    razon_social = input("  Razón social: ").strip() or nombre_comercial
    ruc = input("  RUC: ").strip()
    color = input("  Color principal (hex) [#a855f7]: ").strip() or "#a855f7"

    print()

    # Validar RUC no sea de demo
    if ruc == '00000000001':
        print_error("No puedes usar el RUC reservado para DEMO")
        sys.exit(1)

    # Crear empresa
    empresa = Empresa.objects.create(
        nombre_comercial=nombre_comercial,
        razon_social=razon_social,
        ruc=ruc,
        color_principal=color,
        activa=True,
        es_demo=False
    )

    print_success(f"✨ Nueva empresa creada: {empresa.nombre_comercial} (ID: {empresa.id})")
    return empresa


def asignar_accesos_superadmin(empresa):
    """Asignar AccesoEmpresa a todos los superadmins"""
    from django.contrib.auth.models import User
    from apps.core.models import AccesoEmpresa

    superadmins = User.objects.filter(is_superuser=True, is_active=True)

    if not superadmins.exists():
        print_error("No se encontraron superadmins activos")
        return False

    print(f"\n{YELLOW}Asignando accesos a superadmins:{NC}")

    accesos_creados = 0
    accesos_existentes = 0

    for superadmin in superadmins:
        acceso, created = AccesoEmpresa.objects.get_or_create(
            usuario=superadmin,
            empresa=empresa,
            defaults={'activo': True}
        )

        if created:
            print_success(f"  Acceso creado: {superadmin.username}")
            accesos_creados += 1
        else:
            if not acceso.activo:
                acceso.activo = True
                acceso.save()
                print_success(f"  Acceso reactivado: {superadmin.username}")
            else:
                print_info(f"  Acceso ya existía: {superadmin.username}")
            accesos_existentes += 1

    print()
    print_success(f"Total superadmins con acceso: {accesos_creados + accesos_existentes}")

    return True


def mostrar_resumen():
    """Mostrar resumen de empresas y accesos"""
    from apps.core.models import Empresa, AccesoEmpresa

    print_header("RESUMEN FINAL")

    # Empresas
    empresas = Empresa.objects.filter(activa=True)
    print(f"{YELLOW}Empresas activas: {empresas.count()}{NC}")

    for e in empresas:
        tipo = "DEMO" if e.ruc == '00000000001' else "REAL"
        print(f"  - ID {e.id}: {e.nombre_comercial} ({tipo})")
        print(f"    RUC: {e.ruc} | Color: {e.color_principal}")

    # Accesos
    print(f"\n{YELLOW}Accesos configurados:{NC}")
    accesos = AccesoEmpresa.objects.filter(activo=True).select_related('usuario', 'empresa')

    for acceso in accesos:
        tipo_empresa = "DEMO" if acceso.empresa.ruc == '00000000001' else "REAL"
        print(f"  - {acceso.usuario.username} → {acceso.empresa.nombre_comercial} ({tipo_empresa})")

    if not accesos.exists():
        print_warning("  No hay accesos configurados")


def main():
    parser = argparse.ArgumentParser(description='Setup de empresa para deployment multi-tenant')
    parser.add_argument('--production', action='store_true', help='Usar configuración de producción')

    # Modos de operación (exclusivos)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--demo', action='store_true', help='Crear empresa DEMO con datos de ejemplo')
    group.add_argument('--migrate', action='store_true', help='Migrar empresa existente a multi-tenant')
    group.add_argument('--nueva', action='store_true', help='Crear nueva empresa (elimina DEMO)')

    args = parser.parse_args()

    print_header("SETUP EMPRESA - FASE 1 DEPLOYMENT MULTI-TENANT")

    # 1. Configurar Django
    setup_django(args.production)

    # 2. Verificar tabla existe, si no, aplicar migraciones automáticamente
    print_header("PASO 1: Verificar/Aplicar Migraciones de Core")
    if not verificar_tabla_empresa():
        print_warning("Tabla core_empresa NO existe. Aplicando migraciones automáticamente...")

        if not aplicar_migraciones_core(args.production):
            print_error("\nNo se pudieron aplicar migraciones de core")
            print_warning("Intenta manualmente: python manage.py migrate core")
            sys.exit(1)

        # Verificar nuevamente después de aplicar
        if not verificar_tabla_empresa():
            print_error("\nTabla core_empresa sigue sin existir después de migración")
            sys.exit(1)

    # 3. Crear/Migrar empresa según modo
    print_header("PASO 2: Configurar Empresa")

    if args.demo:
        empresa = crear_empresa_demo()
    elif args.migrate:
        empresa = migrar_empresa_existente()
    elif args.nueva:
        empresa = crear_empresa_nueva()

    # 4. Asignar accesos
    print_header("PASO 3: Asignar Accesos a Superadmins")
    if not asignar_accesos_superadmin(empresa):
        print_error("\nNo se pudieron asignar accesos")
        sys.exit(1)

    # 5. Mostrar resumen
    mostrar_resumen()

    # 6. Próximos pasos
    print_header("PRÓXIMOS PASOS")
    print(f"{GREEN}✓ FASE 1 completada exitosamente{NC}\n")

    if args.demo:
        print_info("Empresa DEMO creada - Los usuarios pueden explorar el sistema")
        print_info("Al crear la primera empresa real, la DEMO se eliminará automáticamente\n")

    print("Ahora puedes ejecutar FASE 2 (deployment):")
    print(f"  {BLUE}bash deploy.sh{NC}\n")
    print("Después del deployment, verifica:")
    print(f"  {BLUE}python verificar_multitenant.py{NC}\n")


if __name__ == '__main__':
    main()
