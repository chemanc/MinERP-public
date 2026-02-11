"""
Servicios de API para obtener tipos de cambio automáticamente
Incluye APIs para tipo de cambio referencial y SUNAT
"""

import requests
from decimal import Decimal
from datetime import date, datetime
from django.utils import timezone
from django.contrib.auth.models import User
from django.conf import settings
from .models import TipoCambio, Moneda
import logging
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)


class ExchangeRateAPIError(Exception):
    """Excepción personalizada para errores de API de tipo de cambio"""
    pass


class TipoCambioReferencialAPI:
    """
    API para tipo de cambio referencial usando CurrencyAPI (sintético con spread)
    Se usa para estados de cuenta y referencia general
    """

    BASE_URL = "https://api.currencyapi.com/v3/historical"
    CURRENT_URL = "https://api.currencyapi.com/v3/latest"

    @classmethod
    def obtener_tipo_cambio_usd_pen(cls, fecha_solicitada=None):
        """
        Obtener tipo de cambio USD/PEN de CurrencyAPI con spread sintético

        Args:
            fecha_solicitada: Fecha para la cual se solicita el tipo de cambio
                            Si es None, usa la fecha actual

        Returns:
            dict: Información del tipo de cambio con las tasas sintéticas
        """
        if fecha_solicitada is None:
            fecha_solicitada = date.today()
        try:
            # Verificar que tenemos el token API
            api_token = getattr(settings, 'CURRENCYAPI_TOKEN', '')
            if not api_token:
                raise ExchangeRateAPIError("No se ha configurado el token de CurrencyAPI")

            # Parámetros base
            params = {
                'apikey': api_token,
                'currencies': 'PEN',
                'base_currency': 'USD'
            }

            # Decidir endpoint según fecha
            fecha_hoy = date.today()
            if fecha_solicitada == fecha_hoy:
                # Usar endpoint actual para hoy
                url = cls.CURRENT_URL
            else:
                # Usar endpoint histórico
                url = cls.BASE_URL
                params['date'] = fecha_solicitada.strftime('%Y-%m-%d')

            response = requests.get(url, params=params, timeout=15)

            # Logging para debug
            logger.info(f"CurrencyAPI request: {response.url}")
            logger.info(f"CurrencyAPI status: {response.status_code}")

            response.raise_for_status()

            # Procesar respuesta JSON
            data = response.json()
            logger.info(f"CurrencyAPI response: {data}")

            # Validar estructura de respuesta
            if 'data' not in data or 'PEN' not in data['data']:
                raise ExchangeRateAPIError("Estructura de respuesta incorrecta de CurrencyAPI")

            # Extraer tasa única
            pen_data = data['data']['PEN']
            tasa_unica = Decimal(str(pen_data['value']))

            # Validar que la tasa está en un rango razonable
            if not (3.0 <= tasa_unica <= 5.0):
                raise ExchangeRateAPIError(f"Tasa CurrencyAPI fuera de rango razonable: {tasa_unica}")

            # Aplicar spread sintético típico para USD/PEN (0.6% - 1.0%)
            # Uso 0.8% como valor conservador para tipo referencial
            spread_porcentaje = Decimal('0.008')  # 0.8%
            spread_valor = tasa_unica * spread_porcentaje

            # Calcular tasas sintéticas
            tasa_compra = tasa_unica - (spread_valor / 2)
            tasa_venta = tasa_unica + (spread_valor / 2)
            tasa_promedio = tasa_unica

            # Redondear a 6 decimales para consistencia
            tasa_compra = tasa_compra.quantize(Decimal('0.000001'))
            tasa_venta = tasa_venta.quantize(Decimal('0.000001'))
            tasa_promedio = tasa_promedio.quantize(Decimal('0.000001'))

            return {
                'fecha': fecha_solicitada,
                'tasa_compra': tasa_compra,
                'tasa_venta': tasa_venta,
                'tasa_promedio': tasa_promedio,
                'fuente': 'REFERENCIAL',
                'url_fuente': f"{url}?{response.request.url.split('?')[1] if '?' in response.request.url else ''}",
                'ultimo_update': timezone.now()
            }

        except requests.HTTPError as e:
            if e.response.status_code == 401:
                error_msg = "Token de CurrencyAPI inválido o expirado"
            elif e.response.status_code == 422:
                error_msg = f"Fecha no válida o sin datos: {fecha_solicitada}"
            elif e.response.status_code == 429:
                error_msg = "Límite de requests de CurrencyAPI excedido"
            else:
                error_msg = f"Error HTTP {e.response.status_code} en CurrencyAPI"

            logger.error(f"Error HTTP CurrencyAPI: {e}")
            raise ExchangeRateAPIError(error_msg)

        except requests.RequestException as e:
            logger.error(f"Error de conexión con CurrencyAPI: {e}")
            raise ExchangeRateAPIError(f"Error de conexión con CurrencyAPI: {str(e)}")

        except (ValueError, KeyError, TypeError) as e:
            logger.error(f"Error al procesar respuesta de CurrencyAPI: {e}")
            raise ExchangeRateAPIError(f"Error al procesar datos de CurrencyAPI: {str(e)}")

        except Exception as e:
            logger.error(f"Error inesperado en CurrencyAPI: {e}")
            raise ExchangeRateAPIError(f"Error inesperado: {str(e)}")

    @classmethod
    def actualizar_tipo_cambio_referencial(cls, usuario_sistema=None):
        """
        Actualizar o crear tipo de cambio referencial del día

        Args:
            usuario_sistema: Usuario que ejecuta la actualización

        Returns:
            TipoCambio: El tipo de cambio creado o actualizado
        """
        try:
            datos_api = cls.obtener_tipo_cambio_usd_pen()

            if not usuario_sistema:
                usuario_sistema = User.objects.filter(is_superuser=True).first()
                if not usuario_sistema:
                    raise ExchangeRateAPIError("No se encontró usuario administrador para la actualización")

            # Obtener monedas
            usd = Moneda.objects.filter(codigo='USD').first()
            pen = Moneda.objects.filter(codigo='PEN').first()

            if not usd or not pen:
                raise ExchangeRateAPIError("No se encontraron monedas USD y/o PEN en el sistema")

            # Buscar si ya existe un tipo de cambio referencial para esa fecha
            tipo_cambio = TipoCambio.objects.filter(
                moneda_origen=usd,
                moneda_destino=pen,
                fecha=datos_api['fecha'],
                fuente='REFERENCIAL'
            ).first()

            if tipo_cambio:
                # Actualizar existente
                tipo_cambio.tasa_compra = datos_api['tasa_compra']
                tipo_cambio.tasa_venta = datos_api['tasa_venta']
                tipo_cambio.observaciones = f"Actualizado automáticamente desde CurrencyAPI el {timezone.now().strftime('%d/%m/%Y %H:%M')} (Spread sintético: 0.8%)"
                tipo_cambio.save()
                created = False
            else:
                # Crear nuevo
                tipo_cambio = TipoCambio.objects.create(
                    moneda_origen=usd,
                    moneda_destino=pen,
                    fecha=datos_api['fecha'],
                    fuente='REFERENCIAL',
                    tasa_compra=datos_api['tasa_compra'],
                    tasa_venta=datos_api['tasa_venta'],
                    observaciones=f"Creado automáticamente desde CurrencyAPI el {timezone.now().strftime('%d/%m/%Y %H:%M')} (Spread sintético: 0.8%)",
                    created_by=usuario_sistema
                )
                created = True

            action = "Creado" if created else "Actualizado"
            logger.info(f"{action} tipo de cambio referencial USD/PEN: {tipo_cambio.tasa_promedio}")

            return tipo_cambio

        except Exception as e:
            logger.error(f"Error al actualizar tipo de cambio referencial: {e}")
            raise


class TipoCambioSUNATAPI:
    """
    API para tipo de cambio de SUNAT usando Decolecta (datos oficiales históricos)
    Se usa para documentos tributarios y contabilidad
    """

    BASE_URL = "https://api.decolecta.com/v1/tipo-cambio/sunat"

    @classmethod
    def obtener_tipo_cambio_sunat(cls, fecha_solicitada=None):
        """
        Obtener tipo de cambio oficial de SUNAT para una fecha específica usando Decolecta

        Args:
            fecha_solicitada: Fecha en formato date. Si es None, usa fecha actual

        Returns:
            dict: Información del tipo de cambio SUNAT
        """
        if fecha_solicitada is None:
            fecha_solicitada = date.today()

        try:
            # Verificar que tenemos el token API
            api_token = getattr(settings, 'DECOLECTA_API_TOKEN', '')
            if not api_token:
                raise ExchangeRateAPIError("No se ha configurado el token de Decolecta API")

            # Headers para autenticación
            headers = {
                'Authorization': f'Bearer {api_token}',
                'Content-Type': 'application/json',
                'User-Agent': 'MinERP/1.0 (https://minerp.com)'
            }

            # Parámetros de consulta por fecha específica
            fecha_str = fecha_solicitada.strftime("%Y-%m-%d")
            params = {
                'date': fecha_str
            }

            response = requests.get(
                cls.BASE_URL,
                headers=headers,
                params=params,
                timeout=15
            )

            # Logging para debug
            logger.info(f"Decolecta API request: {response.url}")
            logger.info(f"Decolecta API status: {response.status_code}")

            response.raise_for_status()

            # Procesar respuesta JSON
            data = response.json()

            logger.info(f"Decolecta API response: {data}")

            # Validar estructura de respuesta según documentación
            required_fields = ['buy_price', 'sell_price', 'base_currency', 'quote_currency', 'date']
            for field in required_fields:
                if field not in data:
                    raise ExchangeRateAPIError(f"Campo requerido '{field}' no encontrado en respuesta de Decolecta")

            # Validar que es USD/PEN
            if data['base_currency'] != 'USD' or data['quote_currency'] != 'PEN':
                raise ExchangeRateAPIError(f"Monedas incorrectas: {data['base_currency']}/{data['quote_currency']}, se esperaba USD/PEN")

            # Extraer tasas de cambio
            tasa_compra = Decimal(str(data['buy_price']))
            tasa_venta = Decimal(str(data['sell_price']))

            # Validar que las tasas están en un rango razonable
            if not (3.0 <= tasa_compra <= 5.0) or not (3.0 <= tasa_venta <= 5.0):
                raise ExchangeRateAPIError(f"Tasas Decolecta fuera de rango razonable: C:{tasa_compra} V:{tasa_venta}")

            # Asegurar que la tasa de venta >= tasa de compra (permitir igualdad)
            if tasa_compra > tasa_venta:
                # Si están invertidas, intercambiarlas (datos pueden venir en orden diferente)
                tasa_compra, tasa_venta = tasa_venta, tasa_compra

            tasa_promedio = (tasa_compra + tasa_venta) / 2

            # Validar fecha retornada
            fecha_api = datetime.strptime(data['date'], "%Y-%m-%d").date()
            if fecha_api != fecha_solicitada:
                logger.warning(f"Fecha solicitada {fecha_solicitada} vs fecha API {fecha_api}")

            return {
                'fecha': fecha_solicitada,
                'tasa_compra': tasa_compra,
                'tasa_venta': tasa_venta,
                'tasa_promedio': tasa_promedio,
                'fuente': 'SUNAT',
                'url_fuente': f"{cls.BASE_URL}?date={fecha_str}",
                'ultimo_update': timezone.now()
            }

        except requests.HTTPError as e:
            if e.response.status_code == 401:
                error_msg = "Token de Decolecta API inválido o expirado"
            elif e.response.status_code == 404:
                error_msg = f"No hay datos de tipo de cambio para la fecha {fecha_solicitada}"
            else:
                error_msg = f"Error HTTP {e.response.status_code} en Decolecta API"

            logger.error(f"Error HTTP Decolecta: {e}")
            raise ExchangeRateAPIError(error_msg)

        except requests.RequestException as e:
            logger.error(f"Error de conexión con Decolecta: {e}")
            raise ExchangeRateAPIError(f"Error de conexión con Decolecta API: {str(e)}")

        except (ValueError, KeyError, TypeError) as e:
            logger.error(f"Error al procesar respuesta de Decolecta: {e}")
            raise ExchangeRateAPIError(f"Error al procesar datos de Decolecta: {str(e)}")

        except Exception as e:
            logger.error(f"Error inesperado en Decolecta API: {e}")
            raise ExchangeRateAPIError(f"Error inesperado: {str(e)}")

    @classmethod
    def actualizar_tipo_cambio_sunat(cls, fecha_solicitada=None, usuario_sistema=None):
        """
        Actualizar o crear tipo de cambio SUNAT para una fecha específica

        Args:
            fecha_solicitada: Fecha para la cual actualizar. Si es None, usa hoy
            usuario_sistema: Usuario que ejecuta la actualización

        Returns:
            TipoCambio: El tipo de cambio creado o actualizado
        """
        try:
            datos_api = cls.obtener_tipo_cambio_sunat(fecha_solicitada)

            if not usuario_sistema:
                usuario_sistema = User.objects.filter(is_superuser=True).first()
                if not usuario_sistema:
                    raise ExchangeRateAPIError("No se encontró usuario administrador")

            # Obtener monedas
            usd = Moneda.objects.filter(codigo='USD').first()
            pen = Moneda.objects.filter(codigo='PEN').first()

            if not usd or not pen:
                raise ExchangeRateAPIError("No se encontraron monedas USD y/o PEN")

            # Buscar si ya existe un tipo de cambio SUNAT para esa fecha
            tipo_cambio = TipoCambio.objects.filter(
                moneda_origen=usd,
                moneda_destino=pen,
                fecha=datos_api['fecha'],
                fuente='SUNAT'
            ).first()

            if tipo_cambio:
                # Actualizar existente
                tipo_cambio.tasa_compra = datos_api['tasa_compra']
                tipo_cambio.tasa_venta = datos_api['tasa_venta']
                tipo_cambio.url_fuente = datos_api['url_fuente']
                tipo_cambio.ultimo_update_api = datos_api['ultimo_update']
                tipo_cambio.activo_api = True
                tipo_cambio.observaciones = f"Actualizado desde SUNAT el {timezone.now().strftime('%d/%m/%Y %H:%M')}"
                tipo_cambio.save()
                created = False
            else:
                # Crear nuevo
                tipo_cambio = TipoCambio.objects.create(
                    moneda_origen=usd,
                    moneda_destino=pen,
                    fecha=datos_api['fecha'],
                    fuente='SUNAT',
                    tasa_compra=datos_api['tasa_compra'],
                    tasa_venta=datos_api['tasa_venta'],
                    url_fuente=datos_api['url_fuente'],
                    ultimo_update_api=datos_api['ultimo_update'],
                    activo_api=True,
                    observaciones=f"Creado desde SUNAT el {timezone.now().strftime('%d/%m/%Y %H:%M')}",
                    created_by=usuario_sistema
                )
                created = True

            action = "Creado" if created else "Actualizado"
            logger.info(f"{action} tipo de cambio SUNAT USD/PEN para {datos_api['fecha']}: {tipo_cambio.tasa_promedio}")

            return tipo_cambio

        except Exception as e:
            logger.error(f"Error al actualizar tipo de cambio SUNAT: {e}")
            raise


def actualizar_tipos_cambio_automaticos():
    """
    Función para actualizar todos los tipos de cambio automáticos
    Esta función puede ser llamada por un cron job o comando de Django
    """
    resultados = []

    try:
        # Actualizar tipo de cambio referencial
        tc_referencial = TipoCambioReferencialAPI.actualizar_tipo_cambio_referencial()
        resultados.append(f"✓ Tipo de cambio referencial actualizado: {tc_referencial.tasa_promedio}")
    except Exception as e:
        resultados.append(f"✗ Error tipo de cambio referencial: {str(e)}")

    try:
        # Actualizar tipo de cambio SUNAT
        tc_sunat = TipoCambioSUNATAPI.actualizar_tipo_cambio_sunat()
        resultados.append(f"✓ Tipo de cambio SUNAT actualizado: {tc_sunat.tasa_promedio}")
    except Exception as e:
        resultados.append(f"✗ Error tipo de cambio SUNAT: {str(e)}")

    return resultados