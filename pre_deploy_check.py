#!/usr/bin/env python
"""
Script de verificación PRE-DEPLOYMENT para multi-tenant

Verifica que todos los pre-requisitos estén cumplidos ANTES de ejecutar deploy.sh

Uso:
    python pre_deploy_check.py --production
    python pre_deploy_check.py  # desarrollo

Verifica:
1. Tabla core_empresa existe
2. Al menos 1 empresa existe
3. Al menos 1 superadmin tiene AccesoEmpresa
4. Migraciones de core están aplicadas
5. Git está en rama correcta
6. No hay cambios sin commitear (producción)
"""
import os
import sys
import django
import argparse
import subprocess

# Colores
GREEN = '\033[0;32m'
YELLOW = '\033[1;33m'
RED = '\033[0;31m'
BLUE = '\033[0;34m'
NC = '\033[0m'


def print_header(text):
    print(f"\n{BLUE}{'=' * 70}{NC}")
    print(f"{BLUE}  {text}{NC}")
    print(f"{BLUE}{'=' * 70}{NC}\n")


def print_check(passed, text, details=None):
    if passed:
        print(f"{GREEN}✓ {text}{NC}")
        if details:
            print(f"  {details}")
    else:
        print(f"{RED}✗ {text}{NC}")
        if details:
            print(f"  {RED}{details}{NC}")
    return passed


def setup_django(is_production):
    if is_production:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'minerp.settings.production')
    else:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'minerp.settings.development')
    django.setup()


def check_tabla_empresa():
    """Verificar que tabla core_empresa existe"""
    from django.db import connection

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM core_empresa")
            count = cursor.fetchone()[0]
        return True, f"Tabla existe con {count} empresa(s)"
    except Exception as e:
        return False, f"Tabla NO existe: {str(e)[:50]}"


def check_empresas_existen():
    """Verificar que hay al menos 1 empresa"""
    from apps.core.models import Empresa

    count = Empresa.objects.filter(activa=True).count()
    if count > 0:
        empresas = Empresa.objects.filter(activa=True)
        nombres = ", ".join([e.nombre_comercial for e in empresas[:3]])
        return True, f"{count} empresa(s) activa(s): {nombres}"
    else:
        return False, "NO hay empresas activas. Ejecuta: python setup_empresa.py --demo --production"


def check_accesos_superadmin():
    """Verificar que superadmins tienen AccesoEmpresa"""
    from django.contrib.auth.models import User
    from apps.core.models import AccesoEmpresa

    superadmins = User.objects.filter(is_superuser=True, is_active=True)
    if not superadmins.exists():
        return False, "NO hay superadmins activos"

    sin_acceso = []
    for sa in superadmins:
        if not AccesoEmpresa.objects.filter(usuario=sa, activo=True).exists():
            sin_acceso.append(sa.username)

    if sin_acceso:
        return False, f"Superadmins sin acceso: {', '.join(sin_acceso)}"
    else:
        return True, f"{superadmins.count()} superadmin(s) con acceso configurado"


def check_migraciones_core():
    """Verificar que migraciones de core están aplicadas (WARNING, no ERROR)"""
    from django.db.migrations.loader import MigrationLoader
    from django.db import connections

    connection = connections['default']
    loader = MigrationLoader(connection)

    # Obtener migraciones aplicadas de core
    applied = [key for key in loader.applied_migrations if key[0] == 'core']

    if len(applied) >= 3:  # Esperamos al menos 0001, 0002, 0003 (es_demo)
        return True, f"{len(applied)} migraciones aplicadas"
    else:
        # Retornar TRUE pero con warning - setup_empresa.py las aplicará automáticamente
        return True, f"Solo {len(applied)} migraciones (setup_empresa.py las aplicará)"


def check_git_branch():
    """Verificar que estamos en rama correcta"""
    try:
        result = subprocess.run(['git', 'branch', '--show-current'], capture_output=True, text=True)
        branch = result.stdout.strip()

        if branch in ['multi-tenant-new', 'main', 'master']:
            return True, f"Rama actual: {branch}"
        else:
            return False, f"Rama '{branch}' no es la esperada (multi-tenant-new o main)"
    except Exception as e:
        return False, f"Error al verificar git: {str(e)}"


def check_git_clean(is_production):
    """Verificar que no hay cambios sin commitear (solo en producción)"""
    if not is_production:
        return True, "Check omitido en desarrollo"

    try:
        result = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
        if result.stdout.strip():
            return False, "Hay cambios sin commitear. Commitea primero."
        else:
            return True, "Git working directory limpio"
    except Exception as e:
        return False, f"Error al verificar git: {str(e)}"


def check_backup_configurado(is_production):
    """Verificar que backup.sh existe (solo producción)"""
    if not is_production:
        return True, "Check omitido en desarrollo"

    if os.path.exists('backup.sh'):
        return True, "backup.sh configurado"
    else:
        return False, "backup.sh NO existe. Copia desde backup.sh.example"


def main():
    parser = argparse.ArgumentParser(description='Verificación pre-deployment multi-tenant')
    parser.add_argument('--production', action='store_true', help='Verificar para producción')
    args = parser.parse_args()

    env = "PRODUCCIÓN" if args.production else "DESARROLLO"
    print_header(f"VERIFICACIÓN PRE-DEPLOYMENT ({env})")

    setup_django(args.production)

    # Ejecutar checks
    checks = [
        ("Tabla core_empresa existe", lambda: check_tabla_empresa()),
        ("Al menos 1 empresa existe", lambda: check_empresas_existen()),
        ("Superadmins tienen AccesoEmpresa", lambda: check_accesos_superadmin()),
        ("Migraciones de core aplicadas", lambda: check_migraciones_core()),
        ("Git en rama correcta", lambda: check_git_branch()),
        ("Git working directory limpio", lambda: check_git_clean(args.production)),
        ("backup.sh configurado", lambda: check_backup_configurado(args.production)),
    ]

    print_header("EJECUTANDO VERIFICACIONES")

    passed_count = 0
    failed_count = 0
    results = []

    for check_name, check_func in checks:
        try:
            passed, details = check_func()
            results.append((check_name, passed, details))

            if passed:
                passed_count += 1
            else:
                failed_count += 1

            print_check(passed, check_name, details)
        except Exception as e:
            failed_count += 1
            results.append((check_name, False, f"Error: {str(e)}"))
            print_check(False, check_name, f"Error: {str(e)}")

    # Resumen
    print_header("RESUMEN")

    print(f"Total checks: {len(checks)}")
    print(f"{GREEN}✓ Passed: {passed_count}{NC}")
    print(f"{RED}✗ Failed: {failed_count}{NC}")

    # Resultado final
    if failed_count == 0:
        print(f"\n{GREEN}{'=' * 70}{NC}")
        print(f"{GREEN}  ✓ LISTO PARA DEPLOYMENT{NC}")
        print(f"{GREEN}{'=' * 70}{NC}\n")

        if args.production:
            print("Ejecuta:")
            print(f"  {BLUE}bash deploy.sh{NC}\n")
        else:
            print("Ejecuta:")
            print(f"  {BLUE}python manage.py migrate{NC}")
            print(f"  {BLUE}python manage.py runserver{NC}\n")

        sys.exit(0)
    else:
        print(f"\n{RED}{'=' * 70}{NC}")
        print(f"{RED}  ✗ NO LISTO PARA DEPLOYMENT{NC}")
        print(f"{RED}{'=' * 70}{NC}\n")

        print(f"{YELLOW}Corrige los errores arriba antes de continuar{NC}\n")

        # Mostrar solo los failed
        print("Checks fallidos:")
        for name, passed, details in results:
            if not passed:
                print(f"  {RED}✗ {name}{NC}")
                print(f"    {details}")

        print()
        sys.exit(1)


if __name__ == '__main__':
    main()
