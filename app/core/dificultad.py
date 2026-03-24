"""
Define los niveles de dificultad y sus instrucciones para los prompts de IA.
"""

DIFICULTADES_VALIDAS = {"bajo", "medio", "dificil"}

DIFICULTAD_PROMPTS: dict[str, dict] = {
    "bajo": {
        "label": "Bajo",
        "instruccion_prompt": (
            "El contenido debe ser de BAJA dificultad: "
            "usá vocabulario simple, oraciones cortas, conceptos básicos, "
            "muchos ejemplos concretos y cotidianos. "
            "Las preguntas deben ser directas, de memorización o comprensión literal. "
            "Evitá abstracción y análisis complejo."
        ),
        "instruccion_presentacion": (
            "Explicá cada concepto de forma muy simple y directa, "
            "usando ejemplos de la vida cotidiana. Evitá tecnicismos."
        ),
    },
    "medio": {
        "label": "Medio",
        "instruccion_prompt": (
            "El contenido debe ser de DIFICULTAD MEDIA: "
            "balanceá conceptos básicos con algunos de análisis. "
            "Las preguntas deben incluir comprensión, aplicación y algún análisis simple. "
            "Usá vocabulario técnico moderado con explicaciones."
        ),
        "instruccion_presentacion": (
            "Combiná explicaciones claras con conceptos técnicos moderados. "
            "Incluí ejemplos y conexiones con la realidad."
        ),
    },
    "dificil": {
        "label": "Difícil",
        "instruccion_prompt": (
            "El contenido debe ser de ALTA dificultad: "
            "incluí análisis, síntesis, evaluación crítica y aplicación en contextos nuevos. "
            "Las preguntas deben requerir razonamiento profundo, justificaciones, "
            "comparación de perspectivas y elaboración propia. "
            "Usá vocabulario técnico preciso."
        ),
        "instruccion_presentacion": (
            "Incluí análisis profundo, múltiples perspectivas, conexiones interdisciplinarias "
            "y preguntas que desafíen el pensamiento crítico."
        ),
    },
}


def get_instruccion_dificultad(dificultad: str, modo: str = "prompt") -> str:
    """
    Retorna la instrucción de dificultad para incluir en el prompt.
    modo: "prompt" (para cuestionarios/exámenes) o "presentacion"
    """
    config = DIFICULTAD_PROMPTS.get(dificultad, DIFICULTAD_PROMPTS["medio"])
    if modo == "presentacion":
        return config["instruccion_presentacion"]
    return config["instruccion_prompt"]
