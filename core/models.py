# core/models.py (COMPLETO Y FINAL)

from django.db import models
from django.utils import timezone
from decimal import Decimal

MOTIVO_CHOICES = [
    ('REG', 'Cuota regular'),
    ('REINC', 'Reincorporación'),
    ('PARC', 'Pago parcial/Diferencia'),
    ('ESP', 'Concepto Especial'),
]

METODO_CHOICES = [
    ('TRANS', 'Transferencia'),
    ('EFE', 'Efectivo'),
    ('DEB', 'Débito Automático'),
]

class Persona(models.Model):
    nombre = models.CharField(max_length=150, verbose_name="Nombre Completo")
    cuota_base = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name="Cuota Base")
    estado = models.CharField(max_length=20, default='Activo', choices=[('Activo', 'Activo'), ('Inactivo', 'Inactivo'), ('Suspendido', 'Suspendido')])
    fecha_ingreso = models.DateField(default=timezone.now, verbose_name="Fecha de Ingreso")

    def __str__(self):
        return self.nombre
        
    class Meta:
        verbose_name = "Persona"
        verbose_name_plural = "Personas"


class ConceptoDeuda(models.Model):
    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name='deudas')
    periodo_mes = models.DateField(verbose_name="Mes de Obligación") 
    monto_esperado = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Monto Esperado")
    monto_abonado = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name="Monto Abonado")
    motivo = models.CharField(max_length=5, choices=MOTIVO_CHOICES, default='REG', verbose_name="Motivo del Cargo")
    esta_saldado = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.persona.nombre} - {self.get_motivo_display()} ({self.periodo_mes.strftime('%b %Y')})"
    
    class Meta:
        verbose_name = "Concepto de Deuda"
        verbose_name_plural = "Conceptos de Deuda"
        unique_together = ('persona', 'periodo_mes', 'motivo')
        ordering = ['periodo_mes']


class Pago(models.Model):
    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name='pagos')
    fecha_pago = models.DateField(default=timezone.now, verbose_name="Fecha de Pago")
    monto = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Monto Pagado")
    metodo = models.CharField(max_length=5, choices=METODO_CHOICES, default='TRANS')
    comprobante = models.FileField(upload_to='comprobantes/', blank=True, null=True)
    mes_cubierto = models.DateField(verbose_name="Mes que Cubre") 
    
    # Referencia a la Deuda principal seleccionada (para auditoría)
    deuda_principal_cubierta = models.ForeignKey(
        ConceptoDeuda, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name="Concepto de Deuda principal cubierto"
    )

    def __str__(self):
        return f"Pago de {self.persona.nombre} - {self.monto} el {self.fecha_pago}"

    class Meta:
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        ordering = ['-fecha_pago']


# ----------------------------------------------------
# MODELOS PARA EGRESOS (GASTOS) - ¡NUEVO!
# ----------------------------------------------------

class ConceptoEgreso(models.Model):
    """Conceptos en los que se puede gastar el dinero (ej: Alquiler, Servicios)."""
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre del Concepto de Egreso")

    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name = "Concepto de Egreso"
        verbose_name_plural = "Conceptos de Egreso"
        ordering = ['nombre']


class Egreso(models.Model):
    """Registro de cada gasto o salida de dinero de Tesorería."""
    
    concepto = models.ForeignKey(ConceptoEgreso, on_delete=models.PROTECT, related_name='egresos', verbose_name="Concepto de Gasto")
    fecha = models.DateField(default=timezone.now, verbose_name="Fecha del Egreso")
    monto = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Monto del Egreso")
    comprobante = models.FileField(upload_to='egresos_comprobantes/', blank=True, null=True, verbose_name="Comprobante/Factura")
    observacion = models.TextField(blank=True, verbose_name="Observación/Descripción")

    def __str__(self):
        return f"Egreso de {self.monto} por {self.concepto.nombre} el {self.fecha}"

    class Meta:
        verbose_name = "Egreso"
        verbose_name_plural = "Egresos"
        ordering = ['-fecha'] # Más reciente primero