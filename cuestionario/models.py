
from django.db import models


# 1. Categorías del cuestionario
class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ["orden"]

    def __str__(self):
        return self.nombre


# 2. Preguntas del cuestionario
class Pregunta(models.Model):
    codigo = models.CharField(max_length=3, unique=True)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.CASCADE,
        related_name="preguntas"
    )
    texto = models.TextField()
    orden = models.PositiveIntegerField(default=0)
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Pregunta"
        verbose_name_plural = "Preguntas"
        ordering = ["orden"]
    
    def __str__(self):
        return f"{self.codigo} - {self.texto[:60]}"


# 3. Opciones de respuesta
class Opcion(models.Model):
    CLAVES = [
        ("A", "Opción A"),
        ("B", "Opción B"),
        ("C", "Opción C"),
        ("D", "Opción D"),
    ]

    pregunta = models.ForeignKey(
        Pregunta,
        on_delete=models.CASCADE,
        related_name="opciones"
    )
    clave = models.CharField(max_length=1, choices=CLAVES)
    texto = models.CharField(max_length=255)

    # Coordenadas lógicas normalizadas (0 a 1000)
    coordenada_x = models.PositiveIntegerField()
    coordenada_y = models.PositiveIntegerField()

    class Meta:
        verbose_name = "Opción"
        verbose_name_plural = "Opciones"
        ordering = ["clave"]
        constraints = [
            models.UniqueConstraint(
                fields=["pregunta", "clave"],
                name="opcion_clave_unica_por_pregunta"
            )
        ]

    def __str__(self):
        return f"{self.pregunta.codigo} - {self.clave}: {self.texto}"


# 4. Sesiones de afinidad
class SesionMatch(models.Model):
    codigo = models.CharField(max_length=12, unique=True)
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True)
    activa = models.BooleanField(default=True)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sesión de afinidad"
        verbose_name_plural = "Sesiones de afinidad"
        ordering = ["-creada_en"]

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


# 5. Participantes de cada sesión
class Participante(models.Model):
    sesion = models.ForeignKey(
        SesionMatch,
        on_delete=models.CASCADE,
        related_name="participantes"
    )
    nombre = models.CharField(max_length=100)
    numero = models.PositiveSmallIntegerField(
        choices=[(1, "Participante 1"), (2, "Participante 2")]
    )
    token_acceso = models.CharField(max_length=64, unique=True)

    class Meta:
        verbose_name = "Participante"
        verbose_name_plural = "Participantes"
        constraints = [
            models.UniqueConstraint(
                fields=["sesion", "numero"],
                name="participante_numero_unico_por_sesion"
            )
        ]

    def __str__(self):
        return f"{self.nombre} - {self.sesion.codigo}"


# 6. Respuestas de los participantes
class Respuesta(models.Model):
    participante = models.ForeignKey(
        Participante,
        on_delete=models.CASCADE,
        related_name="respuestas"
    )
    pregunta = models.ForeignKey(
        Pregunta,
        on_delete=models.CASCADE,
        related_name="respuestas"
    )
    opcion = models.ForeignKey(
        Opcion,
        on_delete=models.CASCADE,
        related_name="respuestas"
    )

    # Se guardan las coordenadas de la opción seleccionada
    coordenada_x = models.PositiveIntegerField()
    coordenada_y = models.PositiveIntegerField()

    respondida_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Respuesta"
        verbose_name_plural = "Respuestas"
        constraints = [
            models.UniqueConstraint(
                fields=["participante", "pregunta"],
                name="una_respuesta_por_pregunta_participante"
            )
        ]

    def __str__(self):
        return f"{self.participante.nombre} - {self.pregunta.codigo}"
