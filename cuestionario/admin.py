
from django.contrib import admin
from .models import (
    Categoria,
    Pregunta,
    Opcion,
    SesionMatch,
    Participante,
    Respuesta
)


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "orden")
    search_fields = ("nombre",)
    ordering = ("orden",)


class OpcionInline(admin.TabularInline):
    model = Opcion
    extra = 4


@admin.register(Pregunta)
class PreguntaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "texto", "categoria", "orden", "activa")
    list_filter = ("categoria", "activa")
    search_fields = ("codigo", "texto")
    ordering = ("orden",)
    inlines = [OpcionInline]


@admin.register(SesionMatch)
class SesionMatchAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "activa", "creada_en")
    list_filter = ("activa",)
    search_fields = ("codigo", "nombre")


@admin.register(Participante)
class ParticipanteAdmin(admin.ModelAdmin):
    list_display = ("nombre", "sesion", "numero")
    list_filter = ("numero", "sesion")
    search_fields = ("nombre",)


@admin.register(Respuesta)
class RespuestaAdmin(admin.ModelAdmin):
    list_display = (
        "participante",
        "pregunta",
        "opcion",
        "respondida_en"
    )
    list_filter = ("pregunta__categoria",)
    search_fields = ("participante__nombre", "pregunta__codigo")
