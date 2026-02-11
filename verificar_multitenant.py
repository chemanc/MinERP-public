#!/usr/bin/env python
"""
Script de Verificación de Integridad Multi-Tenant

Verifica que todos los registros tengan empresa_id asignado correctamente.
Ejecutar DESPUÉS del deployment multi-tenant.

Uso:
    python verificar_multitenant.py
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'minerp.settings.production')
django.setup()

from django.db import connection
from apps.core.models import Empresa


def verificar_tabla(app_label, model_name):
    """Verifica que una tabla no tenga registros con empresa_id NULL"""
    table_name = f"{app_label}_{model_name.lower()}"

    with connection.cursor() as cursor:
        # Verificar si tabla tiene columna empresa_id
        cursor.execute(f"SHOW COLUMNS FROM {table_name} LIKE 'empresa_id'")
        if not cursor.fetchone():
            return None, 0, 0  # Tabla no tiene empresa_id

        # Contar registros totales
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        total = cursor.fetchone()[0]

        # Contar registros sin empresa
        cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE empresa_id IS NULL")
        sin_empresa = cursor.fetchone()[0]

        return table_name, total, sin_empresa


def main():
    print("=" * 70)
    print("  VERIFICACIÓN DE INTEGRIDAD MULTI-TENANT")
    print("=" * 70)
    print()

    # Verificar empresas
    empresas = Empresa.objects.filter(activa=True)
    print(f"✓ Empresas activas: {empresas.count()}")
    for e in empresas:
        print(f"  - {e.id}: {e.nombre_comercial}")
    print()

    # Modelos a verificar (app_label, model_name)
    modelos = [
        # Finanzas (17 modelos)
        ('finanzas', 'ConfiguracionEmpresa'),
        ('finanzas', 'Socio'),
        ('finanzas', 'ParticipacionRegistral'),
        ('finanzas', 'ParticipacionNoRegistral'),
        ('finanzas', 'Equipo'),
        ('finanzas', 'CuentaFinanciera'),
        ('finanzas', 'TipoIngreso'),
        ('finanzas', 'DetalleVenta'),
        ('finanzas', 'Ingreso'),
        ('finanzas', 'TipoEgreso'),
        ('finanzas', 'Egreso'),
        ('finanzas', 'Cuota'),
        ('finanzas', 'PagoSocio'),
        ('finanzas', 'MultaSocio'),
        ('finanzas', 'Proveedor'),
        ('finanzas', 'ProductoTipico'),
        ('finanzas', 'ProductoEgreso'),

        # Monetario (5 modelos)
        ('monetario', 'Moneda'),
        ('monetario', 'TipoCambio'),
        ('monetario', 'MonedaConfiguracion'),
        ('monetario', 'CasaCambio'),
        ('monetario', 'TransaccionCambio'),

        # Operación Minera (12 modelos)
        ('operacion_minera', 'Labor'),
        ('operacion_minera', 'Veta'),
        ('operacion_minera', 'FrenteTrabajo'),
        ('operacion_minera', 'SupervisorFrenteTrabajo'),
        ('operacion_minera', 'CruceVeta'),
        ('operacion_minera', 'ConfiguracionSupervisores'),
        ('operacion_minera', 'Cuadrilla'),
        ('operacion_minera', 'HistorialIntegrantesCuadrilla'),
        ('operacion_minera', 'HistorialTurnoCuadrilla'),
        ('operacion_minera', 'CalendarioCuadrilla'),
        ('operacion_minera', 'OperacionDiaria'),
        ('operacion_minera', 'Alerta'),

        # Personal (ya tenía empresa desde antes)
        ('personal', 'Trabajador'),
        ('personal', 'Cargo'),
        ('personal', 'HistorialSueldo'),
        ('personal', 'RegimenLaboral'),
        ('personal', 'PeriodoPagado'),
        ('personal', 'Pago'),
        ('personal', 'RegistroTrabajo'),
        ('personal', 'EventoLaboral'),
        ('personal', 'CuentaBancaria'),
    ]

    print("VERIFICACIÓN DE TABLAS:")
    print("-" * 70)

    errores = []
    ok_count = 0
    skip_count = 0

    for app_label, model_name in modelos:
        result = verificar_tabla(app_label, model_name)

        if result[0] is None:
            print(f"⊘ {app_label}.{model_name:<30} - Sin campo empresa_id")
            skip_count += 1
            continue

        table_name, total, sin_empresa = result

        if sin_empresa > 0:
            print(f"✗ {app_label}.{model_name:<30} - {sin_empresa}/{total} registros SIN EMPRESA")
            errores.append((app_label, model_name, sin_empresa, total))
        else:
            print(f"✓ {app_label}.{model_name:<30} - {total} registros OK")
            ok_count += 1

    print()
    print("=" * 70)
    print("  RESUMEN")
    print("=" * 70)
    print(f"Total tablas verificadas: {len(modelos)}")
    print(f"  ✓ OK: {ok_count}")
    print(f"  ⊘ Sin campo empresa: {skip_count}")
    print(f"  ✗ Con errores: {len(errores)}")
    print()

    if errores:
        print("⚠️  ERRORES ENCONTRADOS:")
        print()
        for app_label, model_name, sin_empresa, total in errores:
            porcentaje = (sin_empresa / total * 100) if total > 0 else 0
            print(f"  - {app_label}.{model_name}: {sin_empresa}/{total} ({porcentaje:.1f}%) sin empresa")
        print()
        print("ACCIÓN REQUERIDA:")
        print("  1. Revisar por qué hay registros sin empresa_id")
        print("  2. Asignar empresa manualmente o eliminar registros huérfanos")
        print("  3. Volver a ejecutar este script")
        print()
        sys.exit(1)
    else:
        print("✓ INTEGRIDAD VERIFICADA: Todos los registros tienen empresa asignada")
        print()

        # Mostrar distribución por empresa
        if empresas.count() > 1:
            print("DISTRIBUCIÓN POR EMPRESA:")
            print("-" * 70)
            for empresa in empresas:
                from apps.finanzas.models import Socio, Egreso
                from apps.monetario.models import Moneda
                from apps.operacion_minera.models import Cuadrilla
                from apps.personal.models import Trabajador

                print(f"\n{empresa.nombre_comercial}:")
                print(f"  - Trabajadores: {Trabajador.objects.filter(empresa=empresa).count()}")
                print(f"  - Socios: {Socio.objects.filter(empresa=empresa).count()}")
                print(f"  - Egresos: {Egreso.objects.filter(empresa=empresa).count()}")
                print(f"  - Monedas: {Moneda.objects.filter(empresa=empresa).count()}")
                print(f"  - Cuadrillas: {Cuadrilla.objects.filter(empresa=empresa).count()}")

        print()
        sys.exit(0)


if __name__ == '__main__':
    main()
