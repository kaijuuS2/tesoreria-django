# core/views.py (COMPLETO Y FINAL)

from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Sum, F 
from django.db import transaction, models 
from .models import Persona, ConceptoDeuda, Pago, Egreso 
from .forms import PagoForm, EgresoForm 
from decimal import Decimal

# ----------------------------------------------------
# LÓGICA CLAVE: Asignación de Sobrante (FIFO)
# ----------------------------------------------------
def asignar_sobrante_a_deudas_antiguas(persona, monto_sobrante):
    """
    Asigna el MONTO SOBRANTE de un pago a las deudas no saldadas restantes (FIFO).
    """
    monto_restante = monto_sobrante
    
    deudas_pendientes = ConceptoDeuda.objects.filter(
        persona=persona, 
        esta_saldado=False
    ).order_by('periodo_mes')

    with transaction.atomic():
        for deuda in deudas_pendientes:
            monto_pendiente_deuda = deuda.monto_esperado - deuda.monto_abonado
            
            if monto_restante >= monto_pendiente_deuda:
                deuda.monto_abonado = deuda.monto_esperado
                deuda.esta_saldado = True
                monto_restante -= monto_pendiente_deuda
            else:
                deuda.monto_abonado = F('monto_abonado') + monto_restante
                monto_restante = Decimal('0.00')
            
            deuda.save()

            if monto_restante <= Decimal('0.00'):
                break 

    return monto_restante

# ----------------------------------------------------
# FUNCIONES AUXILIARES
# ----------------------------------------------------

def calcular_datos_persona(persona):
    """Calcula la deuda, total pagado y estado de la persona."""
    
    deuda_acumulada_data = ConceptoDeuda.objects.filter(
        persona=persona, 
    ).aggregate(
        deuda_total=Sum(F('monto_esperado') - F('monto_abonado'), 
                        default=Decimal('0.00'), 
                        filter=models.Q(esta_saldado=False))
    )
    deuda_acumulada = Decimal(deuda_acumulada_data['deuda_total'] or Decimal('0.00')) 

    total_pagado = Pago.objects.filter(persona=persona).aggregate(
        total=Sum('monto', default=Decimal('0.00'))
    )['total']

    estado_deuda_visual = 'red' if deuda_acumulada > 0 else 'green'

    return {
        'deuda_acumulada': deuda_acumulada,
        'total_pagado': total_pagado,
        'estado_deuda_visual': estado_deuda_visual
    }

# ----------------------------------------------------
# VISTAS GENERALES Y BALANCE
# ----------------------------------------------------

def balance_global(request):
    """Calcula y muestra el balance general: Ingresos - Egresos."""
    
    # 1. Calcular Ingresos Totales (Pagos)
    total_ingresos = Pago.objects.aggregate(
        total=Sum('monto', default=Decimal('0.00'))
    )['total']

    # 2. Calcular Egresos Totales (Gastos)
    total_egresos = Egreso.objects.aggregate(
        total=Sum('monto', default=Decimal('0.00'))
    )['total']
    
    # 3. Calcular el Saldo
    saldo_disponible = total_ingresos - total_egresos

    context = {
        'total_ingresos': total_ingresos,
        'total_egresos': total_egresos,
        'saldo_disponible': saldo_disponible,
    }
    return render(request, 'core/balance_global.html', context)


# ----------------------------------------------------
# VISTAS DE INGRESOS (PERSONAS/DEUDAS)
# ----------------------------------------------------

def lista_general(request):
    """Muestra la lista de personas y su estado de deuda."""
    
    filtro = request.GET.get('filtro') 
    personas_a_procesar = Persona.objects.all().order_by('nombre')
    total_deuda_global = Decimal('0.00')
    total_pagado_global = Decimal('0.00')
    listado = []
    
    for persona in personas_a_procesar:
        datos = calcular_datos_persona(persona)
        
        item = {
            'persona': persona,
            'deuda': datos['deuda_acumulada'],
            'estado_visual': datos['estado_deuda_visual'],
            'ultimo_pago': persona.pagos.all().first().fecha_pago if persona.pagos.exists() else None
        }

        total_deuda_global += datos['deuda_acumulada']
        total_pagado_global += datos['total_pagado']

        if filtro == 'deudores' and item['deuda'] <= 0:
            continue
        
        listado.append(item)

    total_deudores = Persona.objects.filter(deudas__esta_saldado=False).distinct().count()

    context = {
        'listado': listado,
        'filtro_activo': filtro,
        'total_deuda_global': total_deuda_global,
        'total_pagado_global': total_pagado_global,
        'total_personas': personas_a_procesar.count(),
        'total_deudores': total_deudores, 
    }
    return render(request, 'core/lista_general.html', context)

def ficha_persona(request, pk):
    """Muestra el detalle de una persona, su historial de pagos y deudas."""
    
    persona = get_object_or_404(Persona, pk=pk)
    datos = calcular_datos_persona(persona)
    
    detalle_deuda = ConceptoDeuda.objects.filter(
        persona=persona, 
        esta_saldado=False
    ).order_by('periodo_mes')
    
    motivo_deuda = ""
    if detalle_deuda.count() > 0:
        periodos = [d.periodo_mes.strftime("%B %Y") for d in detalle_deuda]
        motivo_deuda = f"{detalle_deuda.count()} cuota(s) impaga(s) ({' – '.join(periodos)})"

    context = {
        'persona': persona,
        'deuda_acumulada': datos['deuda_acumulada'],
        'total_pagado': datos['total_pagado'],
        'estado_deuda_visual': datos['estado_deuda_visual'],
        'historial_pagos': persona.pagos.all(),
        'detalle_deuda': detalle_deuda, 
        'motivo_deuda': motivo_deuda,
    }
    return render(request, 'core/ficha_persona.html', context)

def registrar_pago(request, pk):
    """Permite registrar un pago y asignarlo a una deuda específica."""
    
    persona = get_object_or_404(Persona, pk=pk)
    
    if request.method == 'POST':
        form = PagoForm(request.POST, request.FILES, persona=persona)
        
        if form.is_valid():
            pago = form.save(commit=False)
            
            deuda_seleccionada = form.cleaned_data['deuda_a_pagar']
            monto_pago = form.cleaned_data['monto']
            
            monto_pendiente_deuda = deuda_seleccionada.monto_esperado - deuda_seleccionada.monto_abonado
            monto_sobrante = Decimal('0.00')

            with transaction.atomic():
                if monto_pago >= monto_pendiente_deuda:
                    deuda_seleccionada.monto_abonado = deuda_seleccionada.monto_esperado
                    deuda_seleccionada.esta_saldado = True
                    deuda_seleccionada.save()
                    
                    monto_sobrante = monto_pago - monto_pendiente_deuda
                else:
                    deuda_seleccionada.monto_abonado = F('monto_abonado') + monto_pago
                    deuda_seleccionada.save()
                    monto_sobrante = Decimal('0.00')
                    
                if monto_sobrante > Decimal('0.00'):
                    monto_sobrante_final = asignar_sobrante_a_deudas_antiguas(persona, monto_sobrante)
                    if monto_sobrante_final > Decimal('0.00'):
                        print(f"Alerta: Sobró {monto_sobrante_final} del pago.")
            
            pago.deuda_principal_cubierta = deuda_seleccionada
            pago.persona = persona
            pago.save()

            return redirect('ficha_persona', pk=persona.pk)
    else:
        form = PagoForm(persona=persona) 

    context = {
        'persona': persona,
        'form': form,
    }
    return render(request, 'core/registrar_pago.html', context)


# ----------------------------------------------------
# VISTAS DE EGRESOS (GASTOS)
# ----------------------------------------------------

def lista_egresos(request):
    """Muestra la lista de todos los egresos registrados."""
    
    egresos = Egreso.objects.all()
    
    context = {
        'egresos': egresos,
        'total_egresos': egresos.aggregate(total=Sum('monto', default=Decimal('0.00'))
        )['total']
    }
    return render(request, 'core/lista_egresos.html', context)

def registrar_egreso(request):
    """Permite a la tesorería registrar un nuevo egreso."""
    
    if request.method == 'POST':
        form = EgresoForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('lista_egresos')
    else:
        form = EgresoForm()
        
    context = {
        'form': form,
    }
    return render(request, 'core/registrar_egreso.html', context)