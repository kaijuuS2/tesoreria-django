# core/admin.py

from django.contrib import admin
from .models import Persona, ConceptoDeuda, Pago

# Registra los modelos aquí.
admin.site.register(Persona)
admin.site.register(ConceptoDeuda)
admin.site.register(Pago)

# Opcional: Para una mejor visualización en el admin
#class PersonaAdmin(admin.ModelAdmin):
#     list_display = ('nombre', 'cuota_base', 'estado', 'fecha_ingreso')
#     list_filter = ('estado',)
# admin.site.register(Persona, PersonaAdmin)