"""
URL configuration for minerp project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.autenticacion.admin_site import minerp_admin_site

# Los modelos se registran automáticamente en AutenticacionConfig.ready()

urlpatterns = [
    path('', include('apps.core.urls')),  # Core URLs (landing, selector empresa)
    path('admin/', minerp_admin_site.urls),
    path('operacion-minera/', include('apps.operacion_minera.urls')),
]

# Servir archivos estáticos en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
