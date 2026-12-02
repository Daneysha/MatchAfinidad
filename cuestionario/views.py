
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from .models import Opcion, Respuesta

import secrets

from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import transaction

from .models import (
    Pregunta,
    SesionMatch,
    Participante
)


def login_view(request):

    if request.method == 'POST':

        codigo = request.POST.get(
            'codigo_sesion', ''
        ).strip().upper()

        nombre = request.POST.get(
            'nombre', ''
        ).strip()

        token = request.POST.get(
            'token_acceso', ''
        ).strip()

        participante = (
            Participante.objects
            .select_related('sesion')
            .filter(
                sesion__codigo__iexact=codigo,
                token_acceso=token
            )
            .first()
        )

        if (
            participante
            and participante.nombre.casefold() == nombre.casefold()
            and participante.sesion.activa
        ):

            request.session.cycle_key()

            request.session['participante_id'] = participante.id
            request.session['sesion_id'] = participante.sesion_id

            messages.success(
                request,
                f'¡Bienvenido, {participante.nombre}!'
            )

            return redirect('cuestionario')

        messages.error(
            request,
            'Los datos de acceso son incorrectos o la sesión está inactiva.'
        )

    return render(request, 'cuestionario/login.html')



def dashboard_view(request):

    # Recuperar las sesiones registradas
    sesiones = (
        SesionMatch.objects
        .prefetch_related('participantes')
        .order_by('-id')
    )

    # Estadísticas generales
    total_sesiones = sesiones.count()
    total_participantes = Participante.objects.count()

    # Total de preguntas activas
    total_preguntas = Pregunta.objects.filter(
        activa=True
    ).count()

    # Contar sesiones completadas
    sesiones_completadas = 0

    for sesion in sesiones:

        participantes = list(sesion.participantes.all())

        if (
            total_preguntas > 0
            and len(participantes) == 2
            and all(
                participante.respuestas.count() >= total_preguntas
                for participante in participantes
            )
        ):
            sesiones_completadas += 1

    sesiones_pendientes = (
        total_sesiones - sesiones_completadas
    )

    # Enviar información al dashboard
    contexto = {
        'sesiones': sesiones,
        'total_sesiones': total_sesiones,
        'total_participantes': total_participantes,
        'sesiones_completadas': sesiones_completadas,
        'sesiones_pendientes': sesiones_pendientes,
    }

    return render(
        request,
        'cuestionario/dashboard.html',
        contexto
    )


def sesiones_view(request):

    if request.method == 'POST':

        nombre_sesion = request.POST.get(
            'nombre_sesion', ''
        ).strip()

        descripcion = request.POST.get(
            'descripcion', ''
        ).strip()

        nombre_participante1 = request.POST.get(
            'participante1', ''
        ).strip()

        nombre_participante2 = request.POST.get(
            'participante2', ''
        ).strip()

        if not all([
            nombre_sesion,
            nombre_participante1,
            nombre_participante2
        ]):
            messages.error(
                request,
                'Completa el nombre de la sesión y los dos participantes.'
            )
            return redirect('sesiones')

        try:

            with transaction.atomic():

                # Generar código único de sesión
                codigo = secrets.token_hex(4).upper()

                while SesionMatch.objects.filter(
                    codigo=codigo
                ).exists():
                    codigo = secrets.token_hex(4).upper()

                # Generar tokens individuales
                token1 = secrets.token_urlsafe(32)
                token2 = secrets.token_urlsafe(32)

                # Crear sesión
                sesion = SesionMatch.objects.create(
                    codigo=codigo,
                    nombre=nombre_sesion,
                    descripcion=descripcion,
                    activa=True
                )

                # Crear participante 1
                participante1 = Participante.objects.create(
                    sesion=sesion,
                    nombre=nombre_participante1,
                    numero=1,
                    token_acceso=token1
                )

                # Crear participante 2
                participante2 = Participante.objects.create(
                    sesion=sesion,
                    nombre=nombre_participante2,
                    numero=2,
                    token_acceso=token2
                )

            # Conservar temporalmente las credenciales para mostrarlas
            # después de redirigir a la página de sesiones.
            request.session['credenciales_recientes'] = {
                'codigo': codigo,
                'nombre_sesion': nombre_sesion,
                'participantes': [
                    {
                        'nombre': participante1.nombre,
                        'token': token1,
                        'numero': 1,
                    },
                    {
                        'nombre': participante2.nombre,
                        'token': token2,
                        'numero': 2,
                    }
                ]
            }

            messages.success(
                request,
                f'¡Sesión creada correctamente! Código: {codigo}'
            )

        except Exception:
            messages.error(
                request,
                'Ocurrió un error al crear la sesión. Inténtalo nuevamente.'
            )

        return redirect('sesiones')

    # Recuperar las credenciales una sola vez
    credenciales = request.session.pop(
        'credenciales_recientes',
        None
    )

    sesiones = (
        SesionMatch.objects
        .prefetch_related('participantes')
        .all()
    )

    total_sesiones = sesiones.count()

    total_preguntas = Pregunta.objects.filter(
        activa=True
    ).count()

    sesiones_completadas = 0

    for sesion in sesiones:

        participantes = list(sesion.participantes.all())

        if (
            total_preguntas > 0
            and len(participantes) == 2
            and all(
                participante.respuestas.count() >= total_preguntas
                for participante in participantes
            )
        ):
            sesiones_completadas += 1

    sesiones_pendientes = (
        total_sesiones - sesiones_completadas
    )

    return render(
        request,
        'cuestionario/sesiones.html',
        {
            'sesiones': sesiones,
            'total_sesiones': total_sesiones,
            'sesiones_completadas': sesiones_completadas,
            'sesiones_pendientes': sesiones_pendientes,
            'credenciales': credenciales,
        }
    )



def cuestionario_view(request):

    # Verificar que exista una sesión iniciada
    participante_id = request.session.get('participante_id')
    sesion_id = request.session.get('sesion_id')

    if not participante_id or not sesion_id:
        messages.warning(
            request,
            'Debes iniciar sesión para acceder al cuestionario.'
        )
        return redirect('login')

    # Verificar que el participante pertenezca a la sesión
    participante = (
        Participante.objects
        .select_related('sesion')
        .filter(
            id=participante_id,
            sesion_id=sesion_id
        )
        .first()
    )

    # Comprobar que el participante y su sesión sigan activos
    if not participante or not participante.sesion.activa:

        request.session.pop('participante_id', None)
        request.session.pop('sesion_id', None)

        messages.error(
            request,
            'Tu sesión de acceso no es válida o está inactiva.'
        )
        return redirect('login')

    # Obtener las preguntas activas
    preguntas_db = (
        Pregunta.objects
        .filter(activa=True)
        .select_related('categoria')
        .prefetch_related('opciones')
        .order_by('categoria__orden', 'orden')
    )

    preguntas = []

    for pregunta in preguntas_db:

        opciones = []

        for opcion in pregunta.opciones.all():
            opciones.append({
                'clave': opcion.clave,
                'texto': opcion.texto,
                'x': opcion.coordenada_x,
                'y': opcion.coordenada_y,
            })

        preguntas.append({
            'codigo': pregunta.codigo,
            'categoria': pregunta.categoria.nombre,
            'texto': pregunta.texto,
            'opciones': opciones,
        })

    
    # Recuperar las respuestas guardadas del participante
    respuestas_db = (
        Respuesta.objects
        .filter(participante=participante)
        .select_related('pregunta', 'opcion')
    )

    respuestas_guardadas = {}

    for respuesta in respuestas_db:
        respuestas_guardadas[respuesta.pregunta.codigo] = (
            respuesta.opcion.clave
        )

    # Enviar preguntas y respuestas al HTML
    return render(
        request,
        'cuestionario/cuestionario.html',
        {
            'preguntas': preguntas,
            'participante': participante,
            'respuestas_guardadas': respuestas_guardadas,
        }
    )



@require_POST
def guardar_respuesta_view(request):

    # Verificar la sesión del participante
    participante_id = request.session.get('participante_id')
    sesion_id = request.session.get('sesion_id')

    if not participante_id or not sesion_id:
        return JsonResponse({
            'error': 'Debes iniciar sesión.'
        }, status=401)

    participante = (
        Participante.objects
        .select_related('sesion')
        .filter(
            id=participante_id,
            sesion_id=sesion_id,
            sesion__activa=True
        )
        .first()
    )

    if not participante:
        return JsonResponse({
            'error': 'La sesión no es válida.'
        }, status=403)

    # Recibir los datos enviados desde JavaScript
    codigo_pregunta = request.POST.get('pregunta')
    clave_opcion = request.POST.get('opcion')

    if not codigo_pregunta or not clave_opcion:
        return JsonResponse({
            'error': 'Faltan datos de la respuesta.'
        }, status=400)

    # Buscar la opción y comprobar que pertenece a la pregunta
    opcion = (
        Opcion.objects
        .select_related('pregunta')
        .filter(
            pregunta__codigo=codigo_pregunta,
            pregunta__activa=True,
            clave=clave_opcion
        )
        .first()
    )

    if not opcion:
        return JsonResponse({
            'error': 'La opción seleccionada no es válida.'
        }, status=400)

    # Guardar o actualizar la respuesta
    Respuesta.objects.update_or_create(
        participante=participante,
        pregunta=opcion.pregunta,
        defaults={
            'opcion': opcion,
            'coordenada_x': opcion.coordenada_x,
            'coordenada_y': opcion.coordenada_y,
        }
    )

    return JsonResponse({
        'mensaje': 'Respuesta guardada correctamente.',
        'pregunta': codigo_pregunta,
        'opcion': clave_opcion,
        'coordenadas': {
            'x': opcion.coordenada_x,
            'y': opcion.coordenada_y,
        }
    })


@require_GET
def calcular_coincidencia_view(request):

    # Obtener los datos del participante actual
    participante_id = request.session.get('participante_id')
    sesion_id = request.session.get('sesion_id')

    if not participante_id or not sesion_id:
        return JsonResponse({
            'error': 'Debes iniciar sesión.'
        }, status=401)

    # Verificar al participante y su sesión
    participante = (
        Participante.objects
        .select_related('sesion')
        .filter(
            id=participante_id,
            sesion_id=sesion_id,
            sesion__activa=True
        )
        .first()
    )

    if not participante:
        return JsonResponse({
            'error': 'La sesión no es válida.'
        }, status=403)

    # Buscar al otro participante de la misma sesión
    otro_participante = (
        Participante.objects
        .filter(sesion_id=sesion_id)
        .exclude(id=participante_id)
        .first()
    )

    if not otro_participante:
        return JsonResponse({
            'error': 'Todavía no existe otro participante.'
        }, status=404)

    # Recuperar las respuestas de ambos participantes
    respuestas_actuales = {
        respuesta.pregunta_id: (
            respuesta.coordenada_x,
            respuesta.coordenada_y
        )
        for respuesta in Respuesta.objects.filter(
            participante=participante
        )
    }

    respuestas_otro = {
        respuesta.pregunta_id: (
            respuesta.coordenada_x,
            respuesta.coordenada_y
        )
        for respuesta in Respuesta.objects.filter(
            participante=otro_participante
        )
    }

    # Obtener las preguntas respondidas por ambos
    preguntas_comunes = (
        respuestas_actuales.keys()
        & respuestas_otro.keys()
    )

    # Contar las coincidencias de coordenadas
    coincidencias = sum(
        1
        for pregunta_id in preguntas_comunes
        if respuestas_actuales[pregunta_id]
        == respuestas_otro[pregunta_id]
    )

    total_evaluadas = len(preguntas_comunes)

    # Calcular porcentaje
    porcentaje = (
        round((coincidencias / total_evaluadas) * 100, 2)
        if total_evaluadas > 0
        else None
    )

    return JsonResponse({
        'participante': participante.nombre,
        'otro_participante': otro_participante.nombre,
        'coincidencias': coincidencias,
        'preguntas_evaluadas': total_evaluadas,
        'porcentaje': porcentaje,
    })

# ==========================================
# VISTA DE PARTICIPANTES
# ==========================================

def participantes_view(request):

    participantes = (
        Participante.objects
        .select_related('sesion')
        .order_by('-sesion__creada_en', 'numero')
    )

    contexto = {
        'participantes': participantes,
        'total_participantes': participantes.count(),
    }

    return render(
        request,
        'cuestionario/participantes.html',
        contexto
    )


# ==========================================
# VISTA DE RESULTADOS
# ==========================================

def resultados_view(request):

    sesiones = (
        SesionMatch.objects
        .prefetch_related('participantes')
        .order_by('-creada_en')
    )

    total_preguntas = Pregunta.objects.filter(
        activa=True
    ).count()

    resultados = []

    for sesion in sesiones:

        participantes = list(
            sesion.participantes.all().order_by('numero')
        )

        coincidencias = 0
        preguntas_evaluadas = 0
        porcentaje = None
        completada = False

        if len(participantes) == 2:

            # Recuperar respuestas de ambos participantes
            respuestas_p1 = {
                respuesta.pregunta_id: (
                    respuesta.coordenada_x,
                    respuesta.coordenada_y
                )
                for respuesta in Respuesta.objects.filter(
                    participante=participantes[0],
                    pregunta__activa=True
                )
            }

            respuestas_p2 = {
                respuesta.pregunta_id: (
                    respuesta.coordenada_x,
                    respuesta.coordenada_y
                )
                for respuesta in Respuesta.objects.filter(
                    participante=participantes[1],
                    pregunta__activa=True
                )
            }

            # Preguntas que ambos han respondido
            preguntas_comunes = (
                respuestas_p1.keys() & respuestas_p2.keys()
            )

            preguntas_evaluadas = len(preguntas_comunes)

            # Comparar las coordenadas de sus respuestas
            coincidencias = sum(
                1
                for pregunta_id in preguntas_comunes
                if respuestas_p1[pregunta_id] == respuestas_p2[pregunta_id]
            )

            # Calcular porcentaje de afinidad
            if preguntas_evaluadas > 0:
                porcentaje = round(
                    (coincidencias / preguntas_evaluadas) * 100,
                    2
                )

            # Comprobar si ambos terminaron el cuestionario
            completada = (
                total_preguntas > 0
                and len(respuestas_p1) >= total_preguntas
                and len(respuestas_p2) >= total_preguntas
            )

        resultados.append({
            'sesion': sesion,
            'participantes': participantes,
            'coincidencias': coincidencias,
            'preguntas_evaluadas': preguntas_evaluadas,
            'porcentaje': porcentaje,
            'completada': completada,
        })

    contexto = {
        'resultados': resultados,
        'total_sesiones': len(resultados),
    }

    return render(
        request,
        'cuestionario/resultados.html',
        contexto
    )