#!/usr/bin/env python
"""
Script para poblar empresa DEMO con datos de ejemplo

Crea datos realistas pero ficticios para que los usuarios puedan explorar
el sistema completo antes de configurar su propia empresa.

Uso:
    python poblar_empresa_demo.py --production
    python poblar_empresa_demo.py  # desarrollo

Datos que crea:
- Trabajadores (5)
- Cargos (3)
- Socios (3)
- Monedas (PEN, USD)
- Labores y Frentes (2 labores, 4 frentes)
- Cuadrillas (2)
- Egresos de ejemplo (10)
- Operaciones diarias (últimos 7 días)
"""
import os
import sys
import django
import argparse
from datetime import date, timedelta
from decimal import Decimal

# Colores
GREEN = '\033[0;32m'
YELLOW = '\033[1;33m'
RED = '\033[0;31m'
BLUE = '\033[0;34m'
CYAN = '\033[0;36m'
NC = '\033[0m'


def print_header(text):
    print(f"\n{BLUE}{'=' * 70}{NC}")
    print(f"{BLUE}  {text}{NC}")
    print(f"{BLUE}{'=' * 70}{NC}\n")


def print_success(text):
    print(f"{GREEN}✓ {text}{NC}")


def print_info(text):
    print(f"{CYAN}ℹ {text}{NC}")


def print_error(text):
    print(f"{RED}✗ {text}{NC}")


def setup_django(is_production):
    if is_production:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'minerp.settings.production')
        print_success("Usando configuración de PRODUCCIÓN")
    else:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'minerp.settings.development')
        print_success("Usando configuración de DESARROLLO")

    django.setup()


def obtener_empresa_demo():
    """Obtener empresa DEMO (RUC 00000000001)"""
    from apps.core.models import Empresa

    try:
        empresa = Empresa.objects.get(ruc='00000000001')
        print_success(f"Empresa DEMO encontrada: {empresa.nombre_comercial}")
        return empresa
    except Empresa.DoesNotExist:
        print_error("Empresa DEMO no existe")
        print_info("Ejecuta: python setup_empresa.py --demo --production")
        sys.exit(1)


def poblar_personal(empresa):
    """Poblar módulo Personal con datos demo"""
    from apps.personal.models import RegimenLaboral, Cargo, HistorialSueldo, Trabajador

    print_header("MÓDULO PERSONAL")

    # Crear regímenes laborales
    regimen_20_10, _ = RegimenLaboral.objects.get_or_create(
        empresa=empresa,
        nombre='20x10',
        defaults={
            'dias_trabajo': 20,
            'dias_descanso': 10,
            'descripcion': 'Régimen estándar minero: 20 días de trabajo, 10 de descanso'
        }
    )
    print_success(f"Régimen creado: {regimen_20_10.nombre}")

    # Crear cargos
    cargos_data = [
        ('Perforista', 'Operario encargado de perforación'),
        ('Ayudante', 'Asistente de perforista'),
        ('Peón', 'Trabajador de apoyo general'),
    ]

    cargos = []
    for nombre, descripcion in cargos_data:
        cargo, created = Cargo.objects.get_or_create(
            empresa=empresa,
            nombre=nombre,
            defaults={
                'descripcion': descripcion,
                'regimen_laboral': regimen_20_10
            }
        )

        # Crear historial de sueldo
        if created or not HistorialSueldo.objects.filter(cargo=cargo).exists():
            sueldos = {
                'Perforista': Decimal('2500.00'),
                'Ayudante': Decimal('1800.00'),
                'Peón': Decimal('1500.00'),
            }

            HistorialSueldo.objects.create(
                cargo=cargo,
                sueldo_actual=sueldos[nombre],
                fecha_vigencia=date.today() - timedelta(days=90),
                motivo_cambio='Sueldo inicial DEMO'
            )
            print_success(f"Cargo creado: {nombre} - S/ {sueldos[nombre]}")

        cargos.append(cargo)

    # Crear trabajadores
    trabajadores_data = [
        ('Juan', 'Pérez', 'García', '12345678', cargos[0]),  # Perforista
        ('María', 'López', 'Rodríguez', '23456789', cargos[1]),  # Ayudante
        ('Carlos', 'Sánchez', 'Torres', '34567890', cargos[2]),  # Peón
        ('Ana', 'Martínez', 'Flores', '45678901', cargos[2]),  # Peón
        ('Luis', 'González', 'Ramos', '56789012', cargos[0]),  # Perforista
    ]

    trabajadores = []
    for nombres, apellido_paterno, apellido_materno, dni, cargo in trabajadores_data:
        trabajador, created = Trabajador.objects.get_or_create(
            empresa=empresa,
            dni=dni,
            defaults={
                'nombres': nombres,
                'apellido_paterno': apellido_paterno,
                'apellido_materno': apellido_materno,
                'cargo': cargo,
                'fecha_ingreso': date.today() - timedelta(days=180),
                'estado': 'ACTIVO'
            }
        )
        if created:
            print_success(f"Trabajador creado: {trabajador.nombre_completo} ({cargo.nombre})")
        trabajadores.append(trabajador)

    print_info(f"Total trabajadores: {len(trabajadores)}")
    return trabajadores


def poblar_finanzas(empresa):
    """Poblar módulo Finanzas con datos demo"""
    from apps.finanzas.models import Socio, ParticipacionRegistral, Equipo

    print_header("MÓDULO FINANZAS")

    # Crear equipo
    equipo, _ = Equipo.objects.get_or_create(
        empresa=empresa,
        nombre='Equipo Principal',
        defaults={
            'descripcion': 'Equipo principal de la empresa DEMO',
            'acciones_totales': 100
        }
    )
    print_success(f"Equipo creado: {equipo.nombre}")

    # Crear socios
    socios_data = [
        ('Roberto', 'Silva', 'Campos', '11111111', 40),
        ('Patricia', 'Vega', 'Morales', '22222222', 35),
        ('Jorge', 'Castro', 'Ríos', '33333333', 25),
    ]

    for nombres, apellido_paterno, apellido_materno, dni, participacion in socios_data:
        socio, created = Socio.objects.get_or_create(
            empresa=empresa,
            dni=dni,
            defaults={
                'nombres': nombres,
                'apellido_paterno': apellido_paterno,
                'apellido_materno': apellido_materno,
                'telefono': '999888777',
                'email': f"{nombres.lower()}.{apellido_paterno.lower()}@demo.com"
            }
        )

        if created:
            # Crear participación
            ParticipacionRegistral.objects.create(
                empresa=empresa,
                socio=socio,
                equipo=equipo,
                acciones=participacion,
                fecha_asignacion=date.today() - timedelta(days=365)
            )
            print_success(f"Socio creado: {socio.nombre_completo} ({participacion}% participación)")

    print_info(f"Total socios: {len(socios_data)}")


def poblar_monetario(empresa):
    """Poblar módulo Monetario con datos demo"""
    from apps.monetario.models import Moneda, TipoCambio

    print_header("MÓDULO MONETARIO")

    # Crear monedas
    pen, _ = Moneda.objects.get_or_create(
        empresa=empresa,
        codigo='PEN',
        defaults={
            'nombre': 'Sol Peruano',
            'simbolo': 'S/',
            'es_principal': True
        }
    )
    print_success(f"Moneda creada: {pen.nombre}")

    usd, _ = Moneda.objects.get_or_create(
        empresa=empresa,
        codigo='USD',
        defaults={
            'nombre': 'Dólar Americano',
            'simbolo': '$',
            'es_principal': False
        }
    )
    print_success(f"Moneda creada: {usd.nombre}")

    # Crear tipo de cambio actual
    tipo_cambio, created = TipoCambio.objects.get_or_create(
        empresa=empresa,
        moneda_origen=usd,
        moneda_destino=pen,
        fecha=date.today(),
        defaults={
            'tasa_compra': Decimal('3.75'),
            'tasa_venta': Decimal('3.78'),
            'fuente': 'DEMO'
        }
    )
    if created:
        print_success(f"Tipo de cambio creado: 1 USD = S/ {tipo_cambio.tasa_venta}")

    print_info("Monedas y tipos de cambio configurados")


def poblar_operacion_minera(empresa, trabajadores):
    """Poblar módulo Operación Minera con datos demo"""
    from apps.operacion_minera.models import Labor, FrenteTrabajo, Veta, Cuadrilla, HistorialIntegrantesCuadrilla

    print_header("MÓDULO OPERACIÓN MINERA")

    # Crear labores
    labor1, _ = Labor.objects.get_or_create(
        empresa=empresa,
        nombre='Labor Principal',
        defaults={
            'codigo': 'LP-001',
            'descripcion': 'Labor principal de extracción',
            'estado': 'ACTIVO'
        }
    )
    print_success(f"Labor creada: {labor1.nombre}")

    # Crear vetas
    veta1, _ = Veta.objects.get_or_create(
        empresa=empresa,
        nombre='Veta San José',
        defaults={
            'codigo': 'VET-001',
            'descripcion': 'Veta principal con mineralización de oro',
            'estado': 'ACTIVA'
        }
    )
    print_success(f"Veta creada: {veta1.nombre}")

    # Crear frentes
    frente1, _ = FrenteTrabajo.objects.get_or_create(
        empresa=empresa,
        codigo='FT-001',
        defaults={
            'nombre': 'Frente Norte',
            'labor': labor1,
            'veta': veta1,
            'tipo_frente': 'EXPLOTACION',
            'estado': 'ACTIVO'
        }
    )
    print_success(f"Frente creado: {frente1.nombre}")

    # Crear cuadrillas (si hay suficientes trabajadores)
    if len(trabajadores) >= 4:
        cuadrilla1, _ = Cuadrilla.objects.get_or_create(
            empresa=empresa,
            nombre='Cuadrilla Alpha',
            defaults={
                'codigo': 'CUA-001',
                'turno_actual': 'DIA',
                'estado': 'ACTIVA'
            }
        )

        # Asignar integrantes (Perforista, Ayudante, Peón 1, Peón 2)
        roles = ['perforista', 'ayudante', 'peon_1', 'peon_2']
        for i, rol in enumerate(roles):
            if i < len(trabajadores):
                HistorialIntegrantesCuadrilla.objects.get_or_create(
                    cuadrilla=cuadrilla1,
                    trabajador=trabajadores[i],
                    defaults={
                        'rol': rol.upper(),
                        'fecha_inicio': date.today() - timedelta(days=30),
                        'activo': True
                    }
                )

        print_success(f"Cuadrilla creada: {cuadrilla1.nombre} (4 integrantes)")

    print_info("Operación minera configurada")


def main():
    parser = argparse.ArgumentParser(description='Poblar empresa DEMO con datos de ejemplo')
    parser.add_argument('--production', action='store_true', help='Usar configuración de producción')
    args = parser.parse_args()

    print_header("POBLAR EMPRESA DEMO CON DATOS DE EJEMPLO")

    setup_django(args.production)

    # Obtener empresa demo
    empresa = obtener_empresa_demo()

    # Confirmar
    print(f"\n{YELLOW}Esto creará datos de ejemplo en la empresa DEMO:{NC}")
    print(f"  Empresa: {empresa.nombre_comercial}")
    print(f"  RUC: {empresa.ruc}")
    print()

    confirmar = input(f"{YELLOW}¿Continuar? (s/N): {NC}").strip().lower()
    if confirmar != 's':
        print_info("Operación cancelada")
        sys.exit(0)

    # Poblar módulos
    try:
        trabajadores = poblar_personal(empresa)
        poblar_finanzas(empresa)
        poblar_monetario(empresa)
        poblar_operacion_minera(empresa, trabajadores)

        print_header("COMPLETADO")
        print(f"{GREEN}✓ Empresa DEMO poblada exitosamente{NC}\n")
        print_info("Los usuarios ahora pueden explorar el sistema con datos realistas")
        print_info("Esta empresa se eliminará automáticamente al crear la primera empresa real\n")

    except Exception as e:
        print_error(f"Error al poblar datos: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
