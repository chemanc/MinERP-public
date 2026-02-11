"""
Catálogo de monedas principales con información automatizada
Incluye códigos ISO 4217, países, nombres y símbolos
"""

# Catálogo de monedas principales para el sistema MinERP
CURRENCY_CATALOG = {
    # Monedas principales (América)
    'PEN': {
        'country': 'Perú',
        'name': 'Sol Peruano',
        'symbol': 'S/',
        'decimals': 2,
        'is_primary': True
    },
    'USD': {
        'country': 'Estados Unidos',
        'name': 'Dólar Estadounidense',
        'symbol': '$',
        'decimals': 2,
        'is_reference': True  # Moneda de referencia para cálculos
    },
    'EUR': {
        'country': 'Eurozona',
        'name': 'Euro',
        'symbol': '€',
        'decimals': 2
    },
    'CAD': {
        'country': 'Canadá',
        'name': 'Dólar Canadiense',
        'symbol': 'C$',
        'decimals': 2
    },
    'MXN': {
        'country': 'México',
        'name': 'Peso Mexicano',
        'symbol': 'MX$',
        'decimals': 2
    },
    'CLP': {
        'country': 'Chile',
        'name': 'Peso Chileno',
        'symbol': 'CL$',
        'decimals': 0
    },
    'COP': {
        'country': 'Colombia',
        'name': 'Peso Colombiano',
        'symbol': 'CO$',
        'decimals': 2
    },
    'ARS': {
        'country': 'Argentina',
        'name': 'Peso Argentino',
        'symbol': 'AR$',
        'decimals': 2
    },
    'BRL': {
        'country': 'Brasil',
        'name': 'Real Brasileño',
        'symbol': 'R$',
        'decimals': 2
    },
    'BOB': {
        'country': 'Bolivia',
        'name': 'Boliviano',
        'symbol': 'Bs',
        'decimals': 2
    },
    'UYU': {
        'country': 'Uruguay',
        'name': 'Peso Uruguayo',
        'symbol': 'UY$',
        'decimals': 2
    },

    # Monedas asiáticas principales
    'JPY': {
        'country': 'Japón',
        'name': 'Yen Japonés',
        'symbol': '¥',
        'decimals': 0
    },
    'CNY': {
        'country': 'China',
        'name': 'Yuan Chino',
        'symbol': '¥',
        'decimals': 2
    },
    'KRW': {
        'country': 'Corea del Sur',
        'name': 'Won Surcoreano',
        'symbol': '₩',
        'decimals': 0
    },

    # Monedas europeas adicionales
    'GBP': {
        'country': 'Reino Unido',
        'name': 'Libra Esterlina',
        'symbol': '£',
        'decimals': 2
    },
    'CHF': {
        'country': 'Suiza',
        'name': 'Franco Suizo',
        'symbol': 'CHF',
        'decimals': 2
    },
    'SEK': {
        'country': 'Suecia',
        'name': 'Corona Sueca',
        'symbol': 'kr',
        'decimals': 2
    },
    'NOK': {
        'country': 'Noruega',
        'name': 'Corona Noruega',
        'symbol': 'kr',
        'decimals': 2
    },

    # Monedas de Oceanía
    'AUD': {
        'country': 'Australia',
        'name': 'Dólar Australiano',
        'symbol': 'A$',
        'decimals': 2
    },
    'NZD': {
        'country': 'Nueva Zelanda',
        'name': 'Dólar Neozelandés',
        'symbol': 'NZ$',
        'decimals': 2
    },

    # Monedas de África y Medio Oriente
    'ZAR': {
        'country': 'Sudáfrica',
        'name': 'Rand Sudafricano',
        'symbol': 'R',
        'decimals': 2
    },
    'AED': {
        'country': 'Emiratos Árabes Unidos',
        'name': 'Dirham',
        'symbol': 'د.إ',
        'decimals': 2
    },
}

def get_currency_choices():
    """Obtener opciones para el desplegable país - código"""
    choices = []
    for code, data in CURRENCY_CATALOG.items():
        choice_label = f"{data['country']} - {code}"
        choices.append((code, choice_label))

    # Ordenar por país
    choices.sort(key=lambda x: x[1])
    return choices

def get_currency_info(code):
    """Obtener información completa de una moneda por código"""
    return CURRENCY_CATALOG.get(code.upper())

def get_primary_currency():
    """Obtener la moneda principal (PEN)"""
    return 'PEN'

def get_reference_currency():
    """Obtener la moneda de referencia para cálculos (USD)"""
    return 'USD'

def is_valid_currency_code(code):
    """Validar si un código de moneda existe en el catálogo"""
    return code.upper() in CURRENCY_CATALOG