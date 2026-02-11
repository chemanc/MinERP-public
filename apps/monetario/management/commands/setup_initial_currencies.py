"""
Comando para configurar monedas iniciales del sistema MinERP
Crea PEN como moneda base y USD como moneda de referencia
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.monetario.models import Moneda, TipoCambio, MonedaConfiguracion
from decimal import Decimal
from datetime import date


class Command(BaseCommand):
    help = 'Configura las monedas iniciales del sistema (PEN y USD) con datos automatizados'

    def add_arguments(self, parser):
        parser.add_argument(
            '--tipo-cambio',
            type=float,
            default=3.75,
            help='Tipo de cambio inicial USD/PEN (default: 3.75)'
        )

    def handle(self, *args, **options):
        # Obtener un usuario admin para created_by
        admin_user = User.objects.filter(is_superuser=True).first()
        if not admin_user:
            self.stdout.write(
                self.style.ERROR('No se encontró un usuario administrador. Cree uno primero con createsuperuser.')
            )
            return

        tipo_cambio_inicial = Decimal(str(options['tipo_cambio']))

        # Crear moneda PEN (Sol Peruano) como moneda base
        pen, created_pen = Moneda.objects.get_or_create(
            codigo='PEN',
            defaults={'created_by': admin_user}
        )

        if created_pen:
            self.stdout.write(
                self.style.SUCCESS(f'[OK] Creada moneda base: {pen.codigo} - {pen.nombre}')
            )
        else:
            # Actualizar datos si ya existía
            pen.save()  # Esto ejecutará el método save() que actualiza los datos automáticamente
            self.stdout.write(
                self.style.WARNING(f'[UPDATE] Actualizada moneda existente: {pen.codigo} - {pen.nombre}')
            )

        # Crear moneda USD (Dólar) como moneda de referencia
        usd, created_usd = Moneda.objects.get_or_create(
            codigo='USD',
            defaults={'created_by': admin_user}
        )

        if created_usd:
            self.stdout.write(
                self.style.SUCCESS(f'[OK] Creada moneda de referencia: {usd.codigo} - {usd.nombre}')
            )
        else:
            # Actualizar datos si ya existía
            usd.save()  # Esto ejecutará el método save() que actualiza los datos automáticamente
            self.stdout.write(
                self.style.WARNING(f'[UPDATE] Actualizada moneda existente: {usd.codigo} - {usd.nombre}')
            )

        # Crear tipo de cambio inicial USD → PEN
        tipo_cambio_usd_pen, created_tc = TipoCambio.objects.get_or_create(
            moneda_origen=usd,
            moneda_destino=pen,
            fecha=date.today(),
            defaults={
                'tasa_compra': tipo_cambio_inicial - Decimal('0.05'),  # Tasa de compra ligeramente menor
                'tasa_venta': tipo_cambio_inicial + Decimal('0.05'),   # Tasa de venta ligeramente mayor
                'fuente': 'MANUAL',
                'observaciones': 'Tipo de cambio inicial configurado automáticamente',
                'created_by': admin_user
            }
        )

        if created_tc:
            self.stdout.write(
                self.style.SUCCESS(
                    f'[OK] Creado tipo de cambio: {usd.codigo}/{pen.codigo} = '
                    f'C:{tipo_cambio_usd_pen.tasa_compra} V:{tipo_cambio_usd_pen.tasa_venta}'
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f'[EXISTS] Ya existe tipo de cambio para {usd.codigo}/{pen.codigo} en {date.today()}'
                )
            )

        # Crear tipo de cambio inverso PEN → USD
        tasa_inversa_compra = 1 / tipo_cambio_usd_pen.tasa_venta  # Inverso de la tasa de venta
        tasa_inversa_venta = 1 / tipo_cambio_usd_pen.tasa_compra  # Inverso de la tasa de compra

        tipo_cambio_pen_usd, created_tc_inv = TipoCambio.objects.get_or_create(
            moneda_origen=pen,
            moneda_destino=usd,
            fecha=date.today(),
            defaults={
                'tasa_compra': tasa_inversa_compra,
                'tasa_venta': tasa_inversa_venta,
                'fuente': 'MANUAL',
                'observaciones': 'Tipo de cambio inverso configurado automáticamente',
                'created_by': admin_user
            }
        )

        if created_tc_inv:
            self.stdout.write(
                self.style.SUCCESS(
                    f'[OK] Creado tipo de cambio inverso: {pen.codigo}/{usd.codigo} = '
                    f'C:{tipo_cambio_pen_usd.tasa_compra:.6f} V:{tipo_cambio_pen_usd.tasa_venta:.6f}'
                )
            )

        # Crear configuración monetaria inicial si no existe
        config, created_config = MonedaConfiguracion.objects.get_or_create(
            defaults={'created_by': admin_user}
        )

        if created_config:
            self.stdout.write(
                self.style.SUCCESS('[OK] Creada configuracion monetaria inicial')
            )

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('[SUCCESS] Sistema monetario configurado exitosamente!'))
        self.stdout.write('')
        self.stdout.write('=== Resumen de configuracion ===')
        self.stdout.write(f'   - Moneda base: {pen.codigo} - {pen.nombre} ({pen.simbolo})')
        self.stdout.write(f'   - Moneda referencia: {usd.codigo} - {usd.nombre} ({usd.simbolo})')
        self.stdout.write(f'   - Tipo de cambio USD/PEN: {tipo_cambio_usd_pen.tasa_promedio:.4f}')
        self.stdout.write('')
        self.stdout.write('INFO: Puedes ver las monedas en: /admin/monetario/moneda/')
        self.stdout.write('INFO: Puedes ver los tipos de cambio en: /admin/monetario/tipocambio/')