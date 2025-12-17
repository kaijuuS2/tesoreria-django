# core/urls.py (COMPLETO Y FINAL)

from django.urls import path
from . import views

urlpatterns = [
    # Nueva Ruta Raíz: Muestra el Balance Global
    path('', views.balance_global, name='balance_global'), 
    
    # Rutas de Ingresos / Personas
    path('ingresos/', views.lista_general, name='lista_general'), # Lista de deudores
    path('persona/<int:pk>/', views.ficha_persona, name='ficha_persona'),
    path('persona/<int:pk>/pagar/', views.registrar_pago, name='registrar_pago'),
    
    # Rutas de Egresos
    path('egresos/', views.lista_egresos, name='lista_egresos'),
    path('egresos/registrar/', views.registrar_egreso, name='registrar_egreso'),
]