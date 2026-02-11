"""
Modelos del Sistema Monetario de MinERP

Sistema independiente para gestión de monedas múltiples y tipos de cambio.
Diseñado para manejar transacciones en Soles, Dólares y monedas internacionales.
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
from datetime import date
from .currency_data import get_currency_info, get_currency_choices, is_valid_currency_code


class Moneda(models.Model):
    """
    Modelo para gestión de monedas múltiples.
    Incluye monedas principales (PEN, USD) y internacionales para exportaciones.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='monedas')

    # Información básica de la moneda
    codigo = models.CharField(
        max_length=3,
        choices=get_currency_choices(),
        help_text="Código ISO 4217 de la moneda (seleccione país - código)"
    )
    pais = models.CharField(
        max_length=50,
        default='',
        help_text="País o región de la moneda (se completa automáticamente)"
    )
    nombre = models.CharField(
        max_length=50,
        help_text="Nombre completo de la moneda (se completa automáticamente)"
    )
    simbolo = models.CharField(
        max_length=10,
        help_text="Símbolo de la moneda (se completa automáticamente)"
    )

    # Estado y configuración
    es_moneda_base = models.BooleanField(
        default=False,
        help_text="Moneda base del sistema (solo puede haber una)"
    )
    activa = models.BooleanField(
        default=True,
        help_text="Si la moneda está activa para transacciones"
    )

    # Configuración de formato
    decimales = models.PositiveIntegerField(
        default=2,
        help_text="Cantidad de decimales para esta moneda"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='monedas_creadas')

    class Meta:
        verbose_name = "Moneda"
        verbose_name_plural = "Monedas"
        ordering = ['empresa', 'codigo']
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'codigo'], name='unique_moneda_por_empresa'),
            # Validación de moneda base única se maneja en clean() (MySQL no soporta UniqueConstraint con condition)
        ]
        indexes = [
            models.Index(fields=['codigo'], name='idx_moneda_codigo'),
            models.Index(fields=['es_moneda_base', 'activa'], name='idx_moneda_base_activa'),
        ]

    def __str__(self):
        base_indicator = " 🏠 BASE" if self.es_moneda_base else ""
        return f"{self.codigo} - {self.nombre}{base_indicator}"

    def clean(self):
        """Validaciones de la moneda"""
        # Validar código ISO
        if len(self.codigo) != 3:
            raise ValidationError("El código de moneda debe tener exactamente 3 caracteres")

        if not self.codigo.isupper():
            raise ValidationError("El código de moneda debe estar en mayúsculas")

        # Validar que el código existe en el catálogo
        if not is_valid_currency_code(self.codigo):
            raise ValidationError(f"El código de moneda '{self.codigo}' no es válido")

        # Solo puede haber una moneda base por empresa
        if self.es_moneda_base and self.empresa_id:
            moneda_base_existente = Moneda.objects.filter(
                empresa=self.empresa,
                es_moneda_base=True
            ).exclude(pk=self.pk).first()

            if moneda_base_existente:
                raise ValidationError(
                    f"Ya existe una moneda base para esta empresa: {moneda_base_existente.codigo}. "
                    "Solo puede haber una moneda base por empresa."
                )

    def save(self, *args, **kwargs):
        """Completar automáticamente datos de la moneda"""
        if self.codigo:
            currency_info = get_currency_info(self.codigo)
            if currency_info:
                self.pais = currency_info['country']
                self.nombre = currency_info['name']
                self.simbolo = currency_info['symbol']
                self.decimales = currency_info['decimals']

                # Configurar PEN como moneda base por defecto
                if self.codigo == 'PEN' and not hasattr(self, '_skip_base_assignment'):
                    self.es_moneda_base = True

        super().save(*args, **kwargs)

    @property
    def formato_display(self):
        """Formato de visualización de la moneda"""
        return f"{self.simbolo} {{:.{self.decimales}f}}"

    @classmethod
    def get_moneda_base(cls):
        """Obtener la moneda base del sistema"""
        return cls.objects.filter(es_moneda_base=True, activa=True).first()

    @classmethod
    def get_soles(cls):
        """Obtener la moneda Soles (PEN)"""
        return cls.objects.filter(codigo='PEN').first()

    @classmethod
    def get_dolares(cls):
        """Obtener la moneda Dólares (USD)"""
        return cls.objects.filter(codigo='USD').first()

    @classmethod
    def get_moneda_referencia(cls):
        """Obtener la moneda de referencia para cálculos (USD)"""
        return cls.objects.filter(codigo='USD').first()


def get_default_moneda_origen():
    """Obtener USD como moneda de origen por defecto"""
    try:
        return Moneda.objects.get(codigo='USD').pk
    except Moneda.DoesNotExist:
        return None

def get_default_moneda_destino():
    """Obtener PEN como moneda de destino por defecto"""
    try:
        return Moneda.objects.get(codigo='PEN').pk
    except Moneda.DoesNotExist:
        return None

class TipoCambio(models.Model):
    """
    Tabla de tipos de cambio para conversiones entre monedas.

    Lógica de monedas:
    - Moneda origen: Por defecto USD (moneda de referencia internacional)
    - Moneda destino: Por defecto PEN (moneda base del sistema)

    Fuentes soportadas:
    - MANUAL: Ingreso manual con tasas obligatorias
    - REFERENCIAL: API automática para estados de cuenta
    - SUNAT: API automática para documentos tributarios
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='tipos_cambio')

    # Relaciones de monedas
    moneda_origen = models.ForeignKey(
        Moneda,
        on_delete=models.PROTECT,
        related_name='tipos_cambio_origen',
        default=get_default_moneda_origen,
        help_text="Moneda de origen (por defecto USD)"
    )
    moneda_destino = models.ForeignKey(
        Moneda,
        on_delete=models.PROTECT,
        related_name='tipos_cambio_destino',
        default=get_default_moneda_destino,
        help_text="Moneda de destino (por defecto PEN)"
    )

    # Información del tipo de cambio
    fecha = models.DateField(
        help_text="Fecha de validez del tipo de cambio"
    )
    tasa_compra = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.000001'))],
        help_text="Tasa de cambio para compra (opcional para fuentes automáticas)"
    )
    tasa_venta = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.000001'))],
        help_text="Tasa de cambio para venta (opcional para fuentes automáticas)"
    )

    # Fuente del tipo de cambio
    FUENTES_TIPO_CAMBIO = [
        ('MANUAL', 'Ingreso Manual'),
        ('REFERENCIAL', 'Tipo de Cambio Referencial (Estados de Cuenta)'),
        ('SUNAT', 'SUNAT (Documentos Tributarios)'),
    ]

    fuente = models.CharField(
        max_length=20,
        choices=FUENTES_TIPO_CAMBIO,
        default='MANUAL',
        help_text="Fuente del tipo de cambio"
    )


    # Observaciones
    observaciones = models.TextField(
        blank=True,
        help_text="Observaciones adicionales sobre el tipo de cambio"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='tipos_cambio_creados')

    class Meta:
        verbose_name = "Tipo de Cambio"
        verbose_name_plural = "Tipos de Cambio"
        ordering = ['empresa', '-fecha', 'moneda_origen', 'moneda_destino']
        constraints = [
            models.UniqueConstraint(
                fields=['empresa', 'moneda_origen', 'moneda_destino', 'fecha', 'fuente'],
                name='unique_tipo_cambio_por_empresa'
            )
        ]
        indexes = [
            models.Index(fields=['fecha', 'moneda_origen', 'moneda_destino'], name='idx_tc_fecha_monedas'),
            models.Index(fields=['-fecha'], name='idx_tc_fecha_desc'),
            models.Index(fields=['fuente'], name='idx_tc_fuente'),
        ]

    def __str__(self):
        return f"{self.moneda_origen.codigo}/{self.moneda_destino.codigo} - {self.fecha} (C:{self.tasa_compra} V:{self.tasa_venta})"

    def clean(self):
        """Validaciones del tipo de cambio según la fuente"""
        # No puede ser de la misma moneda a la misma moneda
        if self.moneda_origen == self.moneda_destino:
            raise ValidationError("Las monedas de origen y destino deben ser diferentes")

        # La fecha no puede ser futura
        if self.fecha > date.today():
            raise ValidationError("La fecha del tipo de cambio no puede ser futura")

        # Validaciones específicas según fuente
        if self.fuente == 'MANUAL':
            # Para ingreso manual, las tasas son obligatorias
            if self.tasa_compra is None:
                raise ValidationError("La tasa de compra es obligatoria para ingreso manual")

            if self.tasa_venta is None:
                raise ValidationError("La tasa de venta es obligatoria para ingreso manual")

            # Convertir a Decimal para evitar problemas de comparación
            try:
                from decimal import Decimal
                tasa_compra = Decimal(str(self.tasa_compra))
                tasa_venta = Decimal(str(self.tasa_venta))

                # Tasa de venta debe ser mayor o igual a tasa de compra
                if tasa_venta < tasa_compra:
                    raise ValidationError("La tasa de venta debe ser mayor o igual a la tasa de compra")
            except (ValueError, TypeError):
                raise ValidationError("Las tasas de cambio deben ser números válidos")

        elif self.fuente in ['REFERENCIAL', 'SUNAT']:
            # Para fuentes automáticas, las tasas se obtienen de APIs
            # Solo validar que al menos una esté presente si ya se llenaron
            if self.tasa_compra is not None and self.tasa_venta is not None:
                try:
                    from decimal import Decimal
                    tasa_compra = Decimal(str(self.tasa_compra))
                    tasa_venta = Decimal(str(self.tasa_venta))

                    if tasa_venta < tasa_compra:
                        raise ValidationError("La tasa de venta debe ser mayor o igual a la tasa de compra")
                except (ValueError, TypeError):
                    raise ValidationError("Las tasas de cambio deben ser números válidos")

    def save(self, *args, **kwargs):
        """
        Guardar tipo de cambio consultando APIs automáticamente para fuentes automáticas
        """
        # Para fuentes automáticas, obtener tasas de las APIs antes de guardar
        if self.fuente in ['REFERENCIAL', 'SUNAT'] and self.fecha:
            try:
                # Importar aquí para evitar circular imports
                from .api_services import TipoCambioReferencialAPI, TipoCambioSUNATAPI, ExchangeRateAPIError

                if self.fuente == 'REFERENCIAL':
                    try:
                        datos_api = TipoCambioReferencialAPI.obtener_tipo_cambio_usd_pen(self.fecha)
                        self.tasa_compra = datos_api['tasa_compra']
                        self.tasa_venta = datos_api['tasa_venta']

                        # Agregar observación automática
                        observacion_auto = f"Obtenido automáticamente de API Referencial el {timezone.now().strftime('%d/%m/%Y %H:%M')}"
                        self.observaciones = observacion_auto if not self.observaciones else f"{self.observaciones}\n{observacion_auto}"

                    except ExchangeRateAPIError as e:
                        # Si falla la API, permitir guardar con observación de error
                        observacion_error = f"Error API Referencial: {str(e)}"
                        self.observaciones = observacion_error if not self.observaciones else f"{self.observaciones}\n{observacion_error}"

                elif self.fuente == 'SUNAT':
                    try:
                        datos_api = TipoCambioSUNATAPI.obtener_tipo_cambio_sunat(self.fecha)
                        self.tasa_compra = datos_api['tasa_compra']
                        self.tasa_venta = datos_api['tasa_venta']

                        # Agregar observación automática
                        observacion_auto = f"Obtenido automáticamente de SUNAT el {timezone.now().strftime('%d/%m/%Y %H:%M')}"
                        self.observaciones = observacion_auto if not self.observaciones else f"{self.observaciones}\n{observacion_auto}"

                    except ExchangeRateAPIError as e:
                        # Si falla la API, permitir guardar con observación de error
                        observacion_error = f"Error API SUNAT: {str(e)}"
                        self.observaciones = observacion_error if not self.observaciones else f"{self.observaciones}\n{observacion_error}"

            except ImportError:
                # Si hay problemas con imports, continuar el guardado normal
                pass

        super().save(*args, **kwargs)

    @property
    def tasa_promedio(self):
        """Tasa promedio entre compra y venta"""
        if self.tasa_compra is None or self.tasa_venta is None:
            return None
        return (self.tasa_compra + self.tasa_venta) / 2

    @property
    def margen_cambio(self):
        """Margen entre tasa de venta y compra"""
        if self.tasa_compra is None or self.tasa_venta is None:
            return None
        return self.tasa_venta - self.tasa_compra

    @classmethod
    def obtener_tipo_cambio(cls, moneda_origen, moneda_destino, fecha=None, tipo='promedio'):
        """
        Obtener tipo de cambio para una fecha específica.
        Si no encuentra la fecha exacta, busca la más cercana anterior.
        """
        if fecha is None:
            fecha = date.today()

        # Si son la misma moneda, el tipo de cambio es 1
        if moneda_origen == moneda_destino:
            return Decimal('1.0')

        # Buscar tipo de cambio exacto para la fecha
        tipo_cambio = cls.objects.filter(
            moneda_origen=moneda_origen,
            moneda_destino=moneda_destino,
            fecha=fecha
        ).first()

        # Si no encuentra, buscar el más reciente anterior a la fecha
        if not tipo_cambio:
            tipo_cambio = cls.objects.filter(
                moneda_origen=moneda_origen,
                moneda_destino=moneda_destino,
                fecha__lte=fecha
            ).order_by('-fecha').first()

        if not tipo_cambio:
            raise ValueError(
                f"No se encontró tipo de cambio para {moneda_origen.codigo}/{moneda_destino.codigo} "
                f"en fecha {fecha}"
            )

        # Retornar la tasa según el tipo solicitado
        if tipo == 'compra':
            return tipo_cambio.tasa_compra
        elif tipo == 'venta':
            return tipo_cambio.tasa_venta
        else:  # promedio
            return tipo_cambio.tasa_promedio

    @classmethod
    def convertir_moneda(cls, monto, moneda_origen, moneda_destino, fecha=None, tipo='promedio'):
        """
        Convertir un monto de una moneda a otra usando el tipo de cambio.
        """
        if moneda_origen == moneda_destino:
            return monto

        tasa = cls.obtener_tipo_cambio(moneda_origen, moneda_destino, fecha, tipo)
        return monto * tasa

    @property
    def es_referencial(self):
        """Verificar si este es el tipo de cambio referencial (para visualización)"""
        return self.fuente == 'REFERENCIAL'

    @property
    def es_tributario(self):
        """Verificar si este es el tipo de cambio tributario (SUNAT)"""
        return self.fuente == 'SUNAT'

    @classmethod
    def obtener_tipo_cambio_para_visualizacion(cls, moneda_origen, moneda_destino, fecha=None, tipo='promedio'):
        """
        Obtener tipo de cambio principal para visualización general.
        Prioridad: REFERENCIAL > SUNAT > MANUAL > API_EXTERNA
        Para documentos tributarios, usar obtener_tipo_cambio_tributario()
        """
        if fecha is None:
            fecha = date.today()

        # Si son la misma moneda, el tipo de cambio es 1
        if moneda_origen == moneda_destino:
            return Decimal('1.0')

        # Orden de prioridad para visualización general
        fuentes_prioritarias = ['REFERENCIAL', 'SUNAT', 'MANUAL']

        for fuente in fuentes_prioritarias:
            tipo_cambio = cls.objects.filter(
                moneda_origen=moneda_origen,
                moneda_destino=moneda_destino,
                fecha=fecha,
                fuente=fuente
            ).first()

            if not tipo_cambio:
                # Si no encuentra para fecha exacta, buscar el más reciente anterior
                tipo_cambio = cls.objects.filter(
                    moneda_origen=moneda_origen,
                    moneda_destino=moneda_destino,
                    fecha__lte=fecha,
                    fuente=fuente
                ).order_by('-fecha').first()

            if tipo_cambio:
                # Retornar la tasa según el tipo solicitado
                if tipo == 'compra':
                    return tipo_cambio.tasa_compra
                elif tipo == 'venta':
                    return tipo_cambio.tasa_venta
                else:  # promedio
                    return tipo_cambio.tasa_promedio

        # Si no encuentra ningún tipo de cambio, usar el método original
        return cls.obtener_tipo_cambio(moneda_origen, moneda_destino, fecha, tipo)

    @classmethod
    def obtener_tipo_cambio_tributario(cls, moneda_origen, moneda_destino, fecha=None, tipo='promedio'):
        """
        Obtener tipo de cambio específicamente para documentos tributarios.
        Usa exclusivamente SUNAT si está disponible, sino el método estándar.
        """
        if fecha is None:
            fecha = date.today()

        # Si son la misma moneda, el tipo de cambio es 1
        if moneda_origen == moneda_destino:
            return Decimal('1.0')

        # Buscar tipo de cambio SUNAT para la fecha exacta
        tipo_cambio = cls.objects.filter(
            moneda_origen=moneda_origen,
            moneda_destino=moneda_destino,
            fecha=fecha,
            fuente='SUNAT'
        ).first()

        # Si no encuentra, buscar el SUNAT más reciente anterior
        if not tipo_cambio:
            tipo_cambio = cls.objects.filter(
                moneda_origen=moneda_origen,
                moneda_destino=moneda_destino,
                fecha__lte=fecha,
                fuente='SUNAT'
            ).order_by('-fecha').first()

        if tipo_cambio:
            if tipo == 'compra':
                return tipo_cambio.tasa_compra
            elif tipo == 'venta':
                return tipo_cambio.tasa_venta
            else:  # promedio
                return tipo_cambio.tasa_promedio

        # Si no hay SUNAT, usar método estándar como fallback
        return cls.obtener_tipo_cambio_para_visualizacion(moneda_origen, moneda_destino, fecha, tipo)


class MonedaConfiguracion(models.Model):
    """
    Configuración global del sistema monetario.
    Singleton por empresa para configuraciones del módulo.
    """
    # Multi-tenant
    empresa = models.OneToOneField('core.Empresa', on_delete=models.PROTECT, related_name='configuracion_monetaria')

    # Configuración de visualización
    mostrar_simbolo_antes = models.BooleanField(
        default=True,
        help_text="Si mostrar el símbolo antes del número (S/ 100.00 vs 100.00 S/)"
    )
    separador_miles = models.CharField(
        max_length=1,
        default=',',
        help_text="Separador de miles (ej: 1,000.00)"
    )
    separador_decimal = models.CharField(
        max_length=1,
        default='.',
        help_text="Separador decimal (ej: 100.50)"
    )

    # Configuración de conversiones
    precision_calculos = models.PositiveIntegerField(
        default=6,
        help_text="Precisión para cálculos internos de conversión"
    )
    redondeo_final = models.PositiveIntegerField(
        default=2,
        help_text="Decimales para redondeo final en pantallas"
    )

    # Control de versiones de configuración
    version = models.CharField(
        max_length=10,
        default='1.0',
        help_text="Versión de la configuración monetaria"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='config_monetaria_creada')

    class Meta:
        verbose_name = "Configuración Monetaria"
        verbose_name_plural = "Configuraciones Monetarias"
        ordering = ['empresa']

    def __str__(self):
        return f"Configuración Monetaria v{self.version} - {self.empresa.nombre}"

    def clean(self):
        """Validar una configuración por empresa (manejado por OneToOneField)"""
        # OneToOneField ya garantiza una configuración por empresa
        pass

    @classmethod
    def get_configuracion(cls):
        """Obtener la configuración monetaria actual"""
        config = cls.objects.first()
        if not config:
            # Crear configuración por defecto si no existe
            from django.contrib.auth.models import User
            admin_user = User.objects.filter(is_superuser=True).first()
            if admin_user:
                config = cls.objects.create(created_by=admin_user)
        return config

    def format_money(self, monto, moneda):
        """Formatear monto con la configuración actual"""
        # Redondear al número de decimales de la moneda
        monto_redondeado = round(float(monto), moneda.decimales)

        # Formatear número con separadores
        monto_str = f"{monto_redondeado:,.{moneda.decimales}f}"

        # Aplicar separadores personalizados si son diferentes
        if self.separador_miles != ',':
            monto_str = monto_str.replace(',', 'TEMP').replace('.', self.separador_decimal).replace('TEMP', self.separador_miles)
        elif self.separador_decimal != '.':
            monto_str = monto_str.replace('.', self.separador_decimal)

        # Agregar símbolo
        if self.mostrar_simbolo_antes:
            return f"{moneda.simbolo} {monto_str}"
        else:
            return f"{monto_str} {moneda.simbolo}"


class CasaCambio(models.Model):
    """
    Modelo para registrar casas de cambio online y físicas
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='casas_cambio')

    nombre = models.CharField(
        max_length=100,
        unique=True,
        help_text="Nombre de la casa de cambio"
    )
    tipo_casa = models.CharField(
        max_length=20,
        choices=[
            ('ONLINE', 'Casa de Cambio Online'),
            ('FISICA', 'Casa de Cambio Física'),
            ('PARALELA', 'Cambio Paralelo/Calle')
        ],
        help_text="Tipo de casa de cambio"
    )

    # Información de contacto
    telefono = models.CharField(max_length=20, blank=True)
    direccion = models.TextField(blank=True)
    sitio_web = models.URLField(blank=True)

    # Control
    activa = models.BooleanField(default=True)
    es_confiable = models.BooleanField(
        default=True,
        help_text="Si es una casa de cambio confiable para operaciones"
    )

    # Observaciones
    observaciones = models.TextField(
        blank=True,
        help_text="Observaciones sobre esta casa de cambio"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='casas_cambio_creadas')

    class Meta:
        verbose_name = "Casa de Cambio"
        verbose_name_plural = "Casas de Cambio"
        ordering = ['empresa', 'nombre']
        indexes = [
            models.Index(fields=['empresa', 'tipo_casa', 'activa'], name='idx_casa_empresa_tipo_activa'),
            models.Index(fields=['empresa', 'nombre'], name='idx_casa_empresa_nombre'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_casa_cambio_nombre_por_empresa')
        ]

    def __str__(self):
        tipo_indicator = "🌐" if self.tipo_casa == 'ONLINE' else "🏢" if self.tipo_casa == 'FISICA' else "🤝"
        return f"{tipo_indicator} {self.nombre}"


class TransaccionCambio(models.Model):
    """
    Modelo para registrar transacciones específicas de cambio de moneda.
    El tipo de transacción se infiere del tipo de casa de cambio seleccionada.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='transacciones_cambio')

    # Información básica de la transacción
    fecha_transaccion = models.DateTimeField(
        help_text="Fecha y hora de la transacción"
    )

    # Monedas involucradas
    moneda_entregada = models.ForeignKey(
        Moneda,
        on_delete=models.PROTECT,
        related_name='transacciones_entregadas',
        help_text="Moneda que se entregó (ej: USD)"
    )
    monto_entregado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Cantidad entregada"
    )

    moneda_recibida = models.ForeignKey(
        Moneda,
        on_delete=models.PROTECT,
        related_name='transacciones_recibidas',
        help_text="Moneda que se recibió (ej: PEN)"
    )
    monto_recibido = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Cantidad recibida"
    )

    # Tipo de cambio aplicado (calculado automáticamente)
    tipo_cambio_aplicado = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        validators=[MinValueValidator(Decimal('0.000001'))],
        help_text="Tipo de cambio calculado automáticamente (monto_recibido / monto_entregado)",
        editable=False  # Se calcula automáticamente en save()
    )

    # Información de la casa de cambio (opcional para paralelo)
    casa_cambio = models.ForeignKey(
        CasaCambio,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='transacciones',
        help_text="Casa de cambio utilizada (opcional para cambio paralelo)"
    )

    # Comprobantes
    numero_comprobante = models.CharField(
        max_length=50,
        blank=True,
        help_text="Número de factura o comprobante (si existe)"
    )
    archivo_comprobante = models.FileField(
        upload_to='cambios/comprobantes/%Y/%m/',
        blank=True,
        null=True,
        help_text="Foto o archivo del comprobante (opcional)"
    )

    # Información adicional
    observaciones = models.TextField(
        blank=True,
        help_text="Observaciones sobre la transacción"
    )
    ubicacion_cambio = models.CharField(
        max_length=200,
        blank=True,
        help_text="Ubicación donde se realizó el cambio (opcional)"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='transacciones_cambio_creadas')

    class Meta:
        verbose_name = "Transacción de Cambio"
        verbose_name_plural = "Transacciones de Cambio"
        ordering = ['empresa', '-fecha_transaccion']
        indexes = [
            models.Index(fields=['empresa', '-fecha_transaccion'], name='idx_transacc_empresa_fecha'),
            models.Index(fields=['empresa', 'casa_cambio', '-fecha_transaccion'], name='idx_transacc_emp_casa_fecha'),
        ]

    def __str__(self):
        return f"{self.moneda_entregada.codigo}→{self.moneda_recibida.codigo} - {self.fecha_transaccion.strftime('%d/%m/%Y')}"

    @property
    def tipo_transaccion_inferido(self):
        """Inferir tipo de transacción basándose en el tipo de casa de cambio"""
        if not self.casa_cambio:
            return 'PARALELO'

        # Si la casa de cambio es de tipo PARALELA, es cambio paralelo
        if self.casa_cambio.tipo_casa == 'PARALELA':
            return 'PARALELO'

        # Si es ONLINE o FISICA, es casa de cambio con factura
        return 'CASA_CAMBIO'

    @property
    def es_casa_cambio(self):
        """Verificar si es transacción de casa de cambio (con factura)"""
        return self.tipo_transaccion_inferido == 'CASA_CAMBIO'

    @property
    def es_paralelo(self):
        """Verificar si es transacción de cambio paralelo/calle"""
        return self.tipo_transaccion_inferido == 'PARALELO'

    def save(self, *args, **kwargs):
        """Calcular automáticamente el tipo de cambio antes de guardar"""
        if self.monto_entregado and self.monto_recibido:
            # Calcular tipo de cambio: monto_recibido / monto_entregado
            self.tipo_cambio_aplicado = self.monto_recibido / self.monto_entregado
        else:
            # Si no hay montos, poner un valor mínimo para evitar errores
            self.tipo_cambio_aplicado = Decimal('0.000001')

        super().save(*args, **kwargs)

    def clean(self):
        """Validaciones de la transacción"""
        # Validar que las monedas sean diferentes
        if self.moneda_entregada == self.moneda_recibida:
            raise ValidationError("Las monedas de origen y destino deben ser diferentes")

        # Validar montos
        if not self.monto_entregado or self.monto_entregado <= 0:
            raise ValidationError("El monto entregado debe ser mayor a cero")

        if not self.monto_recibido or self.monto_recibido <= 0:
            raise ValidationError("El monto recibido debe ser mayor a cero")

        # Para casas de cambio online/física, se recomienda tener comprobante
        if self.es_casa_cambio and not self.numero_comprobante and not self.archivo_comprobante:
            # Solo advertencia, no error bloqueante
            pass

    @property
    def diferencia_tipo_cambio_referencial(self):
        """Calcular diferencia con tipo de cambio referencial del día"""
        try:
            tc_referencial = TipoCambio.obtener_tipo_cambio_para_visualizacion(
                self.moneda_entregada,
                self.moneda_recibida,
                self.fecha_transaccion.date(),
                'promedio'
            )
            diferencia = self.tipo_cambio_aplicado - tc_referencial
            porcentaje = (diferencia / tc_referencial) * 100
            return {
                'diferencia_absoluta': diferencia,
                'diferencia_porcentual': porcentaje,
                'es_mejor': diferencia > 0  # True si obtuvo mejor tipo de cambio
            }
        except (ValueError, TypeError):
            return None

    @property
    def resumen_transaccion(self):
        """Resumen legible de la transacción"""
        if self.es_casa_cambio:
            lugar = f"en {self.casa_cambio.nombre}" if self.casa_cambio else "en casa de cambio"
        else:
            lugar = f"en {self.ubicacion_cambio}" if self.ubicacion_cambio else "en cambio paralelo"

        return f"Cambió {self.monto_entregado} {self.moneda_entregada.codigo} por {self.monto_recibido} {self.moneda_recibida.codigo} {lugar}"