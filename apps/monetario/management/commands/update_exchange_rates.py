"""
Comando para actualizar tipos de cambio desde APIs externas
Soporta actualización referencial y SUNAT
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.monetario.api_services import (
    TipoCambioReferencialAPI,
    TipoCambioSUNATAPI,
    actualizar_tipos_cambio_automaticos,
    ExchangeRateAPIError
)
from datetime import date


class Command(BaseCommand):
    help = 'Actualiza tipos de cambio desde APIs externas (Referencial y SUNAT)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--tipo',
            type=str,
            choices=['referencial', 'sunat', 'ambos'],
            default='ambos',
            help='Tipo de cambio a actualizar (default: ambos)'
        )
        parser.add_argument(
            '--fecha',
            type=str,
            help='Fecha para actualizar en formato YYYY-MM-DD (solo para SUNAT, default: hoy)'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Forzar actualización aunque ya exista el tipo de cambio'
        )

    def handle(self, *args, **options):
        # Validar fecha si se proporcionó
        fecha_solicitada = None
        if options['fecha']:
            try:
                fecha_solicitada = date.fromisoformat(options['fecha'])
                self.stdout.write(f"Fecha solicitada: {fecha_solicitada}")
            except ValueError:
                self.stdout.write(
                    self.style.ERROR(f"Fecha inválida: {options['fecha']}. Use formato YYYY-MM-DD")
                )
                return

        # Obtener usuario administrador
        usuario_admin = User.objects.filter(is_superuser=True).first()
        if not usuario_admin:
            self.stdout.write(
                self.style.ERROR('No se encontró usuario administrador. Cree uno con createsuperuser.')
            )
            return

        tipo_solicitado = options['tipo']
        self.stdout.write(f"Actualizando tipos de cambio: {tipo_solicitado.upper()}")
        self.stdout.write("=" * 50)

        resultados_exitosos = []
        errores = []

        # Actualizar tipo de cambio referencial
        if tipo_solicitado in ['referencial', 'ambos']:
            self.stdout.write("\n[API] Actualizando tipo de cambio REFERENCIAL...")
            try:
                tc_referencial = TipoCambioReferencialAPI.actualizar_tipo_cambio_referencial(
                    usuario_sistema=usuario_admin
                )
                mensaje = f"[OK] Referencial USD/PEN: C:{tc_referencial.tasa_compra} V:{tc_referencial.tasa_venta} (Promedio: {tc_referencial.tasa_promedio})"
                self.stdout.write(self.style.SUCCESS(mensaje))
                resultados_exitosos.append(mensaje)

            except ExchangeRateAPIError as e:
                mensaje = f"[ERROR] Referencial: {str(e)}"
                self.stdout.write(self.style.ERROR(mensaje))
                errores.append(mensaje)

        # Actualizar tipo de cambio SUNAT
        if tipo_solicitado in ['sunat', 'ambos']:
            self.stdout.write("\n[SUNAT] Actualizando tipo de cambio SUNAT...")
            try:
                tc_sunat = TipoCambioSUNATAPI.actualizar_tipo_cambio_sunat(
                    fecha_solicitada=fecha_solicitada,
                    usuario_sistema=usuario_admin
                )
                mensaje = f"[OK] SUNAT USD/PEN ({tc_sunat.fecha}): C:{tc_sunat.tasa_compra} V:{tc_sunat.tasa_venta} (Promedio: {tc_sunat.tasa_promedio})"
                self.stdout.write(self.style.SUCCESS(mensaje))
                resultados_exitosos.append(mensaje)

            except ExchangeRateAPIError as e:
                mensaje = f"[ERROR] SUNAT: {str(e)}"
                self.stdout.write(self.style.ERROR(mensaje))
                errores.append(mensaje)

        # Resumen final
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write("=== RESUMEN DE ACTUALIZACION ===")

        if resultados_exitosos:
            self.stdout.write(f"\n[SUCCESS] Exitosos ({len(resultados_exitosos)}):")
            for resultado in resultados_exitosos:
                self.stdout.write(f"   {resultado}")

        if errores:
            self.stdout.write(f"\n[ERROR] Errores ({len(errores)}):")
            for error in errores:
                self.stdout.write(f"   {error}")

        if not errores:
            self.stdout.write(self.style.SUCCESS("\n[COMPLETE] Todos los tipos de cambio se actualizaron correctamente!"))
        elif not resultados_exitosos:
            self.stdout.write(self.style.ERROR("\n[FAILED] Todas las actualizaciones fallaron"))
        else:
            self.stdout.write(self.style.WARNING("\n[PARTIAL] Algunas actualizaciones fallaron"))

        self.stdout.write("\nINFO: Ver tipos de cambio en: /admin/monetario/tipocambio/")
        self.stdout.write("INFO: Para automatizar, configure este comando en cron job")
        self.stdout.write("INFO: Ejemplo cron: 0 9 * * * python manage.py update_exchange_rates")