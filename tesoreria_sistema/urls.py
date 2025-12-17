# tesoreria_sistema/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # AÑADE ESTA LÍNEA para incluir las URLs de tu app 'core'
    path('', include('core.urls')), 
]

# Configuración para servir archivos estáticos y multimedia (comprobantes) en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)