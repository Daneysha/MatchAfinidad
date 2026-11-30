
document.addEventListener("DOMContentLoaded", function () {

    // Obtener los datos enviados por Django
    const datosPreguntas = document.getElementById("preguntas-data");

    // Evitar errores en páginas que no contienen el cuestionario
    if (!datosPreguntas) return;

    const preguntas = JSON.parse(datosPreguntas.textContent);

    // Recuperar las respuestas guardadas desde Django
    const datosRespuestas = document.getElementById("respuestas-data");

    const respuestas = datosRespuestas
        ? JSON.parse(datosRespuestas.textContent)
        : {};

    if (!preguntas || preguntas.length === 0) {
        document.getElementById("question-text").textContent =
            "No hay preguntas disponibles.";
        return;
    }

    // Elementos HTML
    const categoryName = document.getElementById("category-name");
    const questionCategory = document.getElementById("question-category");
    const currentQuestion = document.getElementById("current-question");
    const questionTotalLabel = document.getElementById("question-total-label");
    const progressPercent = document.getElementById("progress-percent");
    const progressFill = document.getElementById("progress-fill");
    const answeredQuestionCount = document.getElementById("answered-question-count");
    const totalQuestionCount = document.getElementById("total-question-count");
    const questionText = document.getElementById("question-text");
    const questionNumber = document.getElementById("question-number");
    const answerOptions = document.getElementById("answer-options");
    const previousButton = document.getElementById("previous-question");
    const nextButton = document.getElementById("next-question");

    // Elementos del panel de coincidencia
    const matchPercentage = document.getElementById("match-percentage");
    const matchProgressFill = document.getElementById("match-progress-fill");
    const matchCount = document.getElementById("match-count");
    const evaluatedCount = document.getElementById("evaluated-count");
    const matchStatus = document.getElementById("match-status");

    // Elemento donde se dibujará la gráfica
    const matchChartCanvas = document.getElementById("match-chart");

    // Crear gráfica circular
    let graficaCoincidencia = null;

    if (matchChartCanvas && typeof Chart !== "undefined") {

        graficaCoincidencia = new Chart(matchChartCanvas, {
            type: "doughnut",

            data: {
                labels: [
                    "Coincidencias",
                    "Diferencias"
                ],

                datasets: [{
                    data: [0, 0],

                    backgroundColor: [
                        "#2563eb",
                        "#f59e0b"
                    ],

                    borderColor: [
                        "#ffffff",
                        "#ffffff"
                    ],

                    borderWidth: 3,
                    hoverOffset: 8
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        position: "bottom",

                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    },

                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                    const total = context.dataset.data.reduce(
                                        (sum, value) => sum + Number(value),
                                        0
                                    );
                                    const parte = total
                                        ? `${((Number(context.raw) / total) * 100).toFixed(1)}%`
                                        : "0%";
                                    return `${context.label}: ${context.raw} (${parte})`;
                            }
                        }
                    }
                },

                cutout: "65%"
            }
        });

    } else {
        console.error(
            "No se pudo cargar Chart.js o no se encontró el elemento de la gráfica."
        );
    }

    // Controlar la pregunta que se está mostrando
    let preguntaActual = 0;

    // El avance representa respuestas guardadas, no la pregunta que se está viendo.
    function actualizarProgreso() {
        const total = preguntas.length;
        const respondidas = preguntas.reduce(
            (cantidad, pregunta) => cantidad + (respuestas[pregunta.codigo] ? 1 : 0),
            0
        );
        const progreso = total ? Math.round((respondidas / total) * 100) : 0;

        if (questionTotalLabel) {
            questionTotalLabel.textContent = `/ ${total} preguntas`;
        }
        if (answeredQuestionCount) {
            answeredQuestionCount.textContent = respondidas;
        }
        if (totalQuestionCount) {
            totalQuestionCount.textContent = total;
        }
        progressPercent.textContent = `${progreso}%`;
        progressFill.style.width = `${progreso}%`;
    }

    // Obtener el token CSRF
    function obtenerCSRF() {
        const elemento = document.querySelector(
            '[name=csrfmiddlewaretoken]'
        );

        return elemento ? elemento.value : "";
    }

    // Guardar respuesta en la base de datos
    async function guardarRespuesta(codigoPregunta, claveOpcion) {

        const datos = new URLSearchParams();

        datos.append("pregunta", codigoPregunta);
        datos.append("opcion", claveOpcion);

        try {

            const respuesta = await fetch("/guardar-respuesta/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-CSRFToken": obtenerCSRF()
                },
                body: datos
            });

            const resultado = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    resultado.error || "No se pudo guardar la respuesta."
                );
            }

            console.log(
                "Respuesta guardada:",
                resultado.pregunta,
                resultado.opcion
            );

            return true;

        } catch (error) {

            console.error("Error al guardar:", error);

            alert(
                "No se pudo guardar tu respuesta. " +
                "Comprueba tu conexión e inténtalo nuevamente."
            );

            return false;
        }
    }

    // Consultar y actualizar el porcentaje y la gráfica
    async function actualizarCoincidencia() {

        if (
            !matchPercentage ||
            !matchProgressFill ||
            !matchCount ||
            !evaluatedCount ||
            !matchStatus
        ) {
            return;
        }

        try {

            const respuesta = await fetch(
                "/calcular-coincidencia/",
                {
                    method: "GET",
                    cache: "no-store"
                }
            );

            const resultado = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    resultado.error || "No se pudo calcular la coincidencia."
                );
            }

            // Cuando todavía no existen respuestas en común
            if (resultado.porcentaje === null) {

                matchPercentage.textContent = "--%";
                matchProgressFill.style.width = "0%";
                matchCount.textContent = "0";
                evaluatedCount.textContent = "0";

                matchStatus.textContent =
                    "Esperando respuestas de ambos participantes...";

                // Reiniciar gráfica
                if (graficaCoincidencia) {
                    graficaCoincidencia.data.datasets[0].data = [0, 0];
                    graficaCoincidencia.update();
                }

                return;
            }

            // Obtener los datos del servidor
            const porcentaje = Number(resultado.porcentaje);
            const coincidencias = Number(resultado.coincidencias);
            const evaluadas = Number(resultado.preguntas_evaluadas);

            // Calcular respuestas diferentes
            const diferencias = Math.max(
                0,
                evaluadas - coincidencias
            );

            // Actualizar porcentaje
            matchPercentage.textContent = `${porcentaje}%`;

            matchProgressFill.style.width =
                `${Math.max(0, Math.min(100, porcentaje))}%`;

            // Actualizar cantidades
            matchCount.textContent = coincidencias;
            evaluatedCount.textContent = evaluadas;

            // Actualizar gráfica circular
            if (graficaCoincidencia) {

                graficaCoincidencia.data.datasets[0].data = [
                    coincidencias,
                    diferencias
                ];

                graficaCoincidencia.update();
            }

            // Actualizar mensaje de estado
            matchStatus.textContent =
                `${resultado.participante} y ${resultado.otro_participante}: ` +
                `${coincidencias} de ${evaluadas} preguntas coincidentes ` +
                `evaluadas.`;

        } catch (error) {

            console.error(
                "Error al actualizar coincidencia:",
                error
            );

            matchStatus.textContent =
                "No se pudo actualizar la coincidencia. Reintentando...";

        }
    }

    // Mostrar una pregunta
    function mostrarPregunta() {

        const pregunta = preguntas[preguntaActual];

        const numero = preguntaActual + 1;
        const total = preguntas.length;

        // Calcular número de categoría
        const numeroCategoria = preguntas
            .slice(0, preguntaActual + 1)
            .filter((p, i, lista) =>
                i === 0 || p.categoria !== lista[i - 1].categoria
            ).length;

        questionCategory.textContent =
            `CATEGORÍA ${String(numeroCategoria).padStart(2, "0")}`;

        categoryName.textContent = pregunta.categoria;

        currentQuestion.textContent =
            String(numero).padStart(2, "0");

        questionNumber.textContent =
            `PREGUNTA ${String(numero).padStart(2, "0")}`;

        questionText.textContent = pregunta.texto;

        // Mantener visible el avance real aunque se navegue entre preguntas.
        actualizarProgreso();

        // Limpiar opciones
        answerOptions.innerHTML = "";

        // Crear opciones
        pregunta.opciones.forEach(opcion => {

            const label = document.createElement("label");
            label.className = "answer-option";

            const radio = document.createElement("input");
            radio.type = "radio";
            radio.name = "respuesta";
            radio.value = opcion.clave;

            // Recuperar selección realizada anteriormente
            if (respuestas[pregunta.codigo] === opcion.clave) {
                radio.checked = true;
                label.classList.add("selected");
            }

            const letra = document.createElement("span");
            letra.className = "option-letter";
            letra.textContent = opcion.clave;

            const texto = document.createElement("span");
            texto.className = "option-text";
            texto.textContent = opcion.texto;

            // Guardar respuesta al seleccionar
            radio.addEventListener("change", async function () {

                // Deshabilitar opciones mientras se guarda
                answerOptions
                    .querySelectorAll("input")
                    .forEach(input => input.disabled = true);

                const guardada = await guardarRespuesta(
                    pregunta.codigo,
                    opcion.clave
                );

                if (guardada) {

                    respuestas[pregunta.codigo] = opcion.clave;
                    actualizarProgreso();

                    answerOptions
                        .querySelectorAll(".answer-option")
                        .forEach(elemento => {
                            elemento.classList.remove("selected");
                        });

                    label.classList.add("selected");

                    // Actualizar porcentaje y gráfica
                    actualizarCoincidencia();

                } else {

                    radio.checked = false;
                }

                // Habilitar nuevamente las opciones
                answerOptions
                    .querySelectorAll("input")
                    .forEach(input => input.disabled = false);
            });

            label.appendChild(radio);
            label.appendChild(letra);
            label.appendChild(texto);

            answerOptions.appendChild(label);
        });

        previousButton.disabled = preguntaActual === 0;

        nextButton.textContent =
            preguntaActual === total - 1
                ? "Finalizar →"
                : "Siguiente →";
    }

    // Botón anterior
    previousButton.addEventListener("click", function () {

        if (preguntaActual > 0) {
            preguntaActual--;
            mostrarPregunta();
        }

    });

    // Botón siguiente
    nextButton.addEventListener("click", function () {

        const pregunta = preguntas[preguntaActual];

        if (!respuestas[pregunta.codigo]) {
            alert("Selecciona una respuesta antes de continuar.");
            return;
        }

        if (preguntaActual < preguntas.length - 1) {

            preguntaActual++;
            mostrarPregunta();

        } else {

            alert(
                "¡Cuestionario completado!\n\n" +
                "Tus respuestas se han guardado en la base de datos."
            );

        }

    });

    // Mostrar primera pregunta
    mostrarPregunta();

    // Consultar coincidencia al cargar el cuestionario
    actualizarCoincidencia();

    // Actualizar automáticamente cada 3 segundos
    setInterval(actualizarCoincidencia, 3000);

});
