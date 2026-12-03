from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_view, name='inicio'),
    path('crear-sesion/', views.crear_sesion_view, name='crear_sesion'),
    path('crear-sesion/lista/', views.sesion_creada_view, name='sesion_creada'),
    path('entrar/', views.login_view, name='login'),
    path('salir/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('sesiones/', views.sesiones_view, name='sesiones'),
    path('participantes/', views.participantes_view, name='participantes'),
    path('resultados/', views.resultados_view, name='resultados'),
    path('cuestionario/', views.cuestionario_view, name='cuestionario'),

    # Guardar respuestas de los participantes
    path(
        'guardar-respuesta/',
        views.guardar_respuesta_view,
        name='guardar_respuesta'
    ),

    # Consultar porcentaje de coincidencia
    path(
        'calcular-coincidencia/',
        views.calcular_coincidencia_view,
        name='calcular_coincidencia'
    ),
]
