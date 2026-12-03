import logging
import secrets
from collections import defaultdict

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import DatabaseError, transaction
from django.db.models import Count, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .forms import CrearSesionForm

from .models import (
    Opcion,
    Participante,
    Pregunta,
    Respuesta,
    SesionMatch,
)

logger = logging.getLogger(__name__)


# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def _sesiones_con_avance():
    """
    Sesiones con sus participantes, ya ordenados por número y con
    'respuestas_activas': cuántas preguntas ACTIVAS ha respondido cada uno.
    Todo en 2 consultas, en lugar de una consulta por participante.
    """
    participantes = (
        Participante.objects
        .annotate(
            respuestas_activas=Count(
                'respuestas',
                filter=Q(respuestas__pregunta__activa=True)
            )
        )
        .order_by('numero')
    )

    return SesionMatch.objects.prefetch_related(
        Prefetch('participantes', queryset=participantes)
    )


def _contar_completadas(sesiones, total_preguntas):
    """Una sesión está completada si sus 2 participantes respondieron todo."""
    completadas = 0

    for sesion in sesiones:
        participantes = list(sesion.participantes.all())

        if (
            total_preguntas > 0
            and len(participantes) == 2
            and all(
                p.respuestas_activas >= total_preguntas
                for p in participantes
            )
        ):
            completadas += 1

    return completadas


def _comparar_respuestas(respuestas_a, respuestas_b):
    """
    Recibe dos diccionarios {pregunta_id: (x, y)} y devuelve
    (coincidencias, preguntas_evaluadas, porcentaje).
    El porcentaje es None si no hay preguntas respondidas por ambos.
    """
    comunes = respuestas_a.keys() & respuestas_b.keys()
    evaluadas = len(comunes)

    coincidencias = sum(
        1 for pregunta_id in comunes
        if respuestas_a[pregunta_id] == respuestas_b[pregunta_id]
    )

    porcentaje = (
        round((coincidencias / evaluadas) * 100, 2)
        if evaluadas > 0
        else None
    )

    return coincidencias, evaluadas, porcentaje


@require_GET
def inicio_view(request):
    """Página pública sin datos personales ni credenciales de sesiones."""
    sesiones = _sesiones_con_avance()
    total_preguntas = Pregunta.objects.filter(activa=True).count()

    return render(
        request,
        'cuestionario/inicio.html',
        {
            'total_sesiones': sesiones.count(),
            'total_participantes': Participante.objects.count(),
            'sesiones_completadas': _contar_completadas(
                sesiones, total_preguntas
            ),
            'total_preguntas': total_preguntas,
        }
    )


def _crear_sesion(nombre1, nombre2, *, nombre='', descripcion=''):
    with transaction.atomic():
        codigo = secrets.token_hex(4).upper()
        while SesionMatch.objects.filter(codigo=codigo).exists():
            codigo = secrets.token_hex(4).upper()

        sesion = SesionMatch.objects.create(
            codigo=codigo,
            nombre=nombre or f'Sesión {codigo}',
            descripcion=descripcion,
        )
        participantes = []
        for numero, nombre_participante in enumerate((nombre1, nombre2), start=1):
            participante = Participante.objects.create(
                sesion=sesion,
                nombre=nombre_participante,
                numero=numero,
                token_acceso=secrets.token_urlsafe(32),
            )
            participantes.append({
                'nombre': participante.nombre,
                'token': participante.token_acceso,
                'numero': numero,
            })

    return {
        'codigo': sesion.codigo,
        'nombre_sesion': sesion.nombre,
        'participantes': participantes,
    }


@never_cache
@require_http_methods(['GET', 'POST'])
def crear_sesion_view(request):
    form = CrearSesionForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            credenciales = _crear_sesion(
                form.cleaned_data['participante1'],
                form.cleaned_data['participante2'],
            )
        except DatabaseError:
            logger.exception('No se pudo crear la sesión pública de afinidad')
            form.add_error(None, 'No se pudo crear la sesión. Inténtalo nuevamente.')
        else:
            request.session['credenciales_sesion_publica'] = credenciales
            return redirect('sesion_creada')

    return render(request, 'cuestionario/crear_sesion.html', {'form': form})


@never_cache
@require_GET
def sesion_creada_view(request):
    credenciales = request.session.get('credenciales_sesion_publica')
    if not credenciales:
        return redirect('crear_sesion')

    creador, invitado = credenciales['participantes']
    return render(request, 'cuestionario/sesion_creada.html', {
        'codigo': credenciales['codigo'],
        'creador': creador,
        'invitado': invitado,
        'url_entrada': request.build_absolute_uri(reverse('login')),
    })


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


@require_POST
def logout_view(request):
    """Cierra la sesión (participante o administrador) y vuelve al login."""
    request.session.flush()
    messages.success(request, 'Cerraste sesión correctamente.')
    return redirect('login')


@staff_member_required
def dashboard_view(request):

    # Recuperar las sesiones registradas
    sesiones = _sesiones_con_avance().order_by('-id')

    # Estadísticas generales
    total_sesiones = sesiones.count()
    total_participantes = Participante.objects.count()

    # Total de preguntas activas
    total_preguntas = Pregunta.objects.filter(
        activa=True
    ).count()

    # Contar sesiones completadas
    sesiones_completadas = _contar_completadas(
        sesiones, total_preguntas
    )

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


@staff_member_required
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
            credenciales = _crear_sesion(
                nombre_participante1,
                nombre_participante2,
                nombre=nombre_sesion,
                descripcion=descripcion,
            )
        except DatabaseError:
            logger.exception('No se pudo crear la sesión administrativa de afinidad')
            messages.error(
                request,
                'Ocurrió un error al crear la sesión. Inténtalo nuevamente.'
            )
        else:
            request.session['credenciales_recientes'] = credenciales
            messages.success(
                request,
                f"¡Sesión creada correctamente! Código: {credenciales['codigo']}"
            )

        return redirect('sesiones')

    # Recuperar las credenciales una sola vez
    credenciales = request.session.pop(
        'credenciales_recientes',
        None
    )

    sesiones = _sesiones_con_avance()

    total_sesiones = sesiones.count()

    total_preguntas = Pregunta.objects.filter(
        activa=True
    ).count()

    sesiones_completadas = _contar_completadas(
        sesiones, total_preguntas
    )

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

    # Recuperar las respuestas (de preguntas activas) de ambos participantes
    def _respuestas_de(persona):
        return {
            r.pregunta_id: (r.coordenada_x, r.coordenada_y)
            for r in Respuesta.objects.filter(
                participante=persona,
                pregunta__activa=True
            )
        }

    coincidencias, total_evaluadas, porcentaje = _comparar_respuestas(
        _respuestas_de(participante),
        _respuestas_de(otro_participante)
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

@staff_member_required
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

@staff_member_required
def resultados_view(request):

    sesiones = _sesiones_con_avance().order_by('-creada_en')

    total_preguntas = Pregunta.objects.filter(
        activa=True
    ).count()

    # Todas las respuestas de preguntas activas en UNA sola consulta,
    # agrupadas por participante: {participante_id: {pregunta_id: (x, y)}}
    respuestas_por_participante = defaultdict(dict)

    filas = Respuesta.objects.filter(
        pregunta__activa=True
    ).values_list(
        'participante_id', 'pregunta_id', 'coordenada_x', 'coordenada_y'
    )

    for participante_id, pregunta_id, x, y in filas:
        respuestas_por_participante[participante_id][pregunta_id] = (x, y)

    resultados = []

    for sesion in sesiones:

        # Ya vienen ordenados por número gracias al Prefetch
        participantes = list(sesion.participantes.all())

        coincidencias = 0
        preguntas_evaluadas = 0
        porcentaje = None
        completada = False

        if len(participantes) == 2:

            respuestas_p1 = respuestas_por_participante[participantes[0].id]
            respuestas_p2 = respuestas_por_participante[participantes[1].id]

            coincidencias, preguntas_evaluadas, porcentaje = (
                _comparar_respuestas(respuestas_p1, respuestas_p2)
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
