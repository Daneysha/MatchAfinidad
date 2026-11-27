
from django.core.management.base import BaseCommand
from cuestionario.models import Categoria, Pregunta, Opcion


class Command(BaseCommand):
    help = "Carga las 5 categorías, 25 preguntas y 100 opciones de MatchAfinidad."

    def handle(self, *args, **kwargs):

        cuestionarios = [
            {
                "nombre": "Música",
                "descripcion": "Preferencias y hábitos musicales.",
                "preguntas": [
                    {
                        "texto": "¿Qué género musical prefieres escuchar?",
                        "opciones": ["Pop", "Rock", "Regional mexicano", "Electrónica"]
                    },
                    {
                        "texto": "¿En qué momento prefieres escuchar música?",
                        "opciones": ["Por la mañana", "Por la tarde", "Por la noche", "En cualquier momento"]
                    },
                    {
                        "texto": "¿Cómo prefieres escuchar música?",
                        "opciones": ["Con audífonos", "Con bocinas", "En conciertos", "No suelo escuchar música"]
                    },
                    {
                        "texto": "¿Qué tan importante es la música en tu vida?",
                        "opciones": ["Muy importante", "Importante", "Poco importante", "Nada importante"]
                    },
                    {
                        "texto": "¿Qué prefieres descubrir musicalmente?",
                        "opciones": ["Artistas nuevos", "Canciones populares", "Música clásica", "Escuchar mis canciones favoritas"]
                    }
                ]
            },
            {
                "nombre": "Actividades y tiempo libre",
                "descripcion": "Actividades recreativas y preferencias durante el tiempo libre.",
                "preguntas": [
                    {
                        "texto": "¿Qué actividad prefieres realizar en tu tiempo libre?",
                        "opciones": ["Ver películas o series", "Practicar deportes", "Leer", "Jugar videojuegos"]
                    },
                    {
                        "texto": "¿Dónde prefieres pasar un día libre?",
                        "opciones": ["En casa", "En un parque", "En un centro comercial", "En algún lugar turístico"]
                    },
                    {
                        "texto": "¿Qué tipo de películas prefieres?",
                        "opciones": ["Comedia", "Terror", "Acción", "Romance"]
                    },
                    {
                        "texto": "¿Qué actividad te gustaría aprender?",
                        "opciones": ["Cocinar", "Tocar un instrumento", "Practicar un deporte", "Aprender un idioma"]
                    },
                    {
                        "texto": "¿Cómo prefieres pasar tus vacaciones?",
                        "opciones": ["Viajando", "Descansando en casa", "Visitando familiares", "Realizando actividades nuevas"]
                    }
                ]
            },
            {
                "nombre": "Convivencia y socialización",
                "descripcion": "Preferencias de convivencia, comunicación y amistad.",
                "preguntas": [
                    {
                        "texto": "¿Cómo prefieres convivir con tus amistades?",
                        "opciones": ["En reuniones pequeñas", "En fiestas", "En actividades al aire libre", "Por videollamada"]
                    },
                    {
                        "texto": "¿Qué valoras más en una amistad?",
                        "opciones": ["Confianza", "Honestidad", "Diversión", "Apoyo"]
                    },
                    {
                        "texto": "¿Cómo prefieres resolver un desacuerdo?",
                        "opciones": ["Dialogando", "Tomando un tiempo para pensar", "Buscando un acuerdo", "Pidiendo ayuda"]
                    },
                    {
                        "texto": "¿Prefieres trabajar en equipo o individualmente?",
                        "opciones": ["En equipo", "Individualmente", "Depende de la actividad", "Me gustan ambas opciones"]
                    },
                    {
                        "texto": "¿Cómo te sientes al conocer personas nuevas?",
                        "opciones": ["Muy cómodo", "Cómodo", "Un poco nervioso", "Prefiero evitarlo"]
                    }
                ]
            },
            {
                "nombre": "Estilo de vida y hábitos",
                "descripcion": "Hábitos y preferencias de la vida cotidiana.",
                "preguntas": [
                    {
                        "texto": "¿A qué hora prefieres comenzar tu día?",
                        "opciones": ["Antes de las 6:00", "Entre 6:00 y 9:00", "Entre 9:00 y 12:00", "Después de las 12:00"]
                    },
                    {
                        "texto": "¿Qué tipo de alimentación prefieres?",
                        "opciones": ["Comida casera", "Comida rápida", "Comida vegetariana", "Un poco de todo"]
                    },
                    {
                        "texto": "¿Con qué frecuencia realizas actividad física?",
                        "opciones": ["Todos los días", "Varias veces por semana", "Ocasionalmente", "Nunca"]
                    },
                    {
                        "texto": "¿Cómo prefieres organizar tus actividades?",
                        "opciones": ["Con una agenda", "Con listas de pendientes", "Improvisando", "Mentalmente"]
                    },
                    {
                        "texto": "¿Qué prefieres durante un fin de semana?",
                        "opciones": ["Descansar", "Salir con amistades", "Realizar actividades pendientes", "Conocer lugares nuevos"]
                    }
                ]
            },
            {
                "nombre": "Preferencias personales y planes",
                "descripcion": "Preferencias personales, motivaciones y planes futuros.",
                "preguntas": [
                    {
                        "texto": "¿Qué clima prefieres?",
                        "opciones": ["Frío", "Caluroso", "Templado", "Lluvioso"]
                    },
                    {
                        "texto": "¿Qué tipo de lugar prefieres visitar?",
                        "opciones": ["Playa", "Montaña", "Ciudad", "Pueblo tranquilo"]
                    },
                    {
                        "texto": "¿Qué te motiva más al realizar un proyecto?",
                        "opciones": ["Aprender algo nuevo", "Obtener buenos resultados", "Trabajar con otras personas", "Superar un reto"]
                    },
                    {
                        "texto": "¿Qué prefieres para tu futuro profesional?",
                        "opciones": ["Trabajar en una empresa", "Emprender un negocio", "Trabajar de manera independiente", "Continuar estudiando"]
                    },
                    {
                        "texto": "¿Qué te gustaría hacer en los próximos años?",
                        "opciones": ["Viajar", "Comprar una casa", "Crear un proyecto propio", "Conocer nuevas experiencias"]
                    }
                ]
            }
        ]

        coordenadas = {
            "A": (190, 800),
            "B": (410, 800),
            "C": (630, 800),
            "D": (850, 800)
        }

        letras = ["A", "B", "C", "D"]

        total_preguntas = 0
        total_opciones = 0

        for numero_categoria, datos_categoria in enumerate(cuestionarios, start=1):

            categoria, _ = Categoria.objects.update_or_create(
                nombre=datos_categoria["nombre"],
                defaults={
                    "descripcion": datos_categoria["descripcion"],
                    "orden": numero_categoria
                }
            )

            for numero_pregunta, datos_pregunta in enumerate(
                datos_categoria["preguntas"], start=1
            ):

                numero_global = ((numero_categoria - 1) * 5) + numero_pregunta
                codigo = f"P{numero_global:02d}"

                pregunta, _ = Pregunta.objects.update_or_create(
                    codigo=codigo,
                    defaults={
                        "categoria": categoria,
                        "texto": datos_pregunta["texto"],
                        "orden": numero_global,
                        "activa": True
                    }
                )

                for letra, texto_opcion in zip(
                    letras, datos_pregunta["opciones"]
                ):

                    x, y = coordenadas[letra]

                    Opcion.objects.update_or_create(
                        pregunta=pregunta,
                        clave=letra,
                        defaults={
                            "texto": texto_opcion,
                            "coordenada_x": x,
                            "coordenada_y": y
                        }
                    )

                    total_opciones += 1

                total_preguntas += 1

        self.stdout.write(
            self.style.SUCCESS(
                "¡Cuestionario cargado correctamente!"
            )
        )

        self.stdout.write(f"Categorías: {len(cuestionarios)}")
        self.stdout.write(f"Preguntas: {total_preguntas}")
        self.stdout.write(f"Opciones procesadas: {total_opciones}")
