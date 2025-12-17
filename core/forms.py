# core/forms.py (COMPLETO Y FINAL)

from django import forms
from .models import Pago, METODO_CHOICES, ConceptoDeuda, Egreso, ConceptoEgreso
from decimal import Decimal

class PagoForm(forms.ModelForm):
    
    deuda_a_pagar = forms.ModelChoiceField(
        queryset=ConceptoDeuda.objects.none(),
        required=True,
        label="Deuda(s) a Pagar"
    )

    mes_cubierto = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'placeholder': 'AAAA-MM-DD'}),
        label="Mes que Cubre (Opcional)",
        required=False
    )
    
    class Meta:
        model = Pago
        fields = ['monto', 'metodo', 'comprobante', 'mes_cubierto']
        
        widgets = {
            'monto': forms.NumberInput(attrs={'placeholder': 'Monto pagado (ej: 50000)'}),
            'metodo': forms.Select(choices=METODO_CHOICES),
        }

    def __init__(self, *args, **kwargs):
        persona = kwargs.pop('persona', None)
        super().__init__(*args, **kwargs)
        
        if persona:
            self.fields['deuda_a_pagar'].queryset = ConceptoDeuda.objects.filter(
                persona=persona,
                esta_saldado=False
            ).order_by('periodo_mes')

            self.fields['deuda_a_pagar'].label_from_instance = lambda obj: f"{obj.get_motivo_display()} ({obj.periodo_mes.strftime('%b %Y')}) - Pendiente: G. {Decimal(obj.monto_esperado - obj.monto_abonado):,.0f}"


class EgresoForm(forms.ModelForm):
    """Formulario para registrar un nuevo egreso (gasto). - ¡NUEVO!"""

    fecha = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label="Fecha del Gasto"
    )

    class Meta:
        model = Egreso
        fields = ['concepto', 'fecha', 'monto', 'comprobante', 'observacion']
        
        widgets = {
            'monto': forms.NumberInput(attrs={'placeholder': 'Monto del gasto'}),
            'observacion': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Descripción breve del gasto'})
        }