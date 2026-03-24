"""
Registro de plantillas predefinidas para cuestionarios y exámenes.
Las plantillas Pro requieren suscripción activa.
"""

TEMPLATES: dict[str, dict] = {
    "parcial_clasico": {
        "id": "parcial_clasico",
        "nombre": "Parcial clásico",
        "descripcion": "Examen formal con múltiple opción, V/F y desarrollo. Ideal para evaluaciones parciales.",
        "tipo": "examen",
        "plan_minimo": "pro",
        "estructura": {
            "secciones": [
                {
                    "nombre": "Sección I: Opción múltiple",
                    "tipo_preguntas": "opcion_multiple",
                    "cantidad_sugerida": 10,
                    "puntaje_por_pregunta": 1,
                },
                {
                    "nombre": "Sección II: Verdadero o Falso",
                    "tipo_preguntas": "verdadero_falso",
                    "cantidad_sugerida": 5,
                    "puntaje_por_pregunta": 1,
                },
                {
                    "nombre": "Sección III: Desarrollo",
                    "tipo_preguntas": "desarrollo",
                    "cantidad_sugerida": 2,
                    "puntaje_por_pregunta": 5,
                },
            ],
            "puntaje_total": 25,
            "nota_aprobacion": "60%",
        },
        "preview_ejemplo": "Examen de Biología — La célula. 10 múltiple opción + 5 V/F + 2 desarrollo.",
    },
    "cuestionario_repaso": {
        "id": "cuestionario_repaso",
        "nombre": "Cuestionario de repaso",
        "descripcion": "Preguntas cortas de comprensión para repasar antes de un examen.",
        "tipo": "cuestionario",
        "plan_minimo": "free",
        "estructura": {
            "secciones": [
                {
                    "nombre": "Preguntas de repaso",
                    "tipo_preguntas": "opcion_multiple",
                    "cantidad_sugerida": 10,
                    "puntaje_por_pregunta": 1,
                },
            ],
            "puntaje_total": 10,
            "nota_aprobacion": None,
        },
        "preview_ejemplo": "10 preguntas de opción múltiple para repasar los conceptos clave.",
    },
    "trabajo_practico": {
        "id": "trabajo_practico",
        "nombre": "Trabajo práctico integrador",
        "descripcion": "Actividad con desarrollo y análisis, incluye espacio para respuestas extensas.",
        "tipo": "cuestionario",
        "plan_minimo": "free",
        "estructura": {
            "secciones": [
                {
                    "nombre": "Análisis y desarrollo",
                    "tipo_preguntas": "desarrollo",
                    "cantidad_sugerida": 5,
                    "puntaje_por_pregunta": 2,
                },
            ],
            "puntaje_total": 10,
            "nota_aprobacion": None,
        },
        "preview_ejemplo": "5 preguntas de desarrollo para analizar el tema en profundidad.",
    },
    "examen_final": {
        "id": "examen_final",
        "nombre": "Examen final completo",
        "descripcion": "Evaluación integradora de todo el año/cuatrimestre con todas las tipologías.",
        "tipo": "examen",
        "plan_minimo": "pro",
        "estructura": {
            "secciones": [
                {
                    "nombre": "Sección I: Opción múltiple",
                    "tipo_preguntas": "opcion_multiple",
                    "cantidad_sugerida": 15,
                    "puntaje_por_pregunta": 1,
                },
                {
                    "nombre": "Sección II: Completar",
                    "tipo_preguntas": "completar",
                    "cantidad_sugerida": 5,
                    "puntaje_por_pregunta": 1,
                },
                {
                    "nombre": "Sección III: Relacionar",
                    "tipo_preguntas": "relacionar",
                    "cantidad_sugerida": 1,
                    "puntaje_por_pregunta": 5,
                },
                {
                    "nombre": "Sección IV: Desarrollo",
                    "tipo_preguntas": "desarrollo",
                    "cantidad_sugerida": 2,
                    "puntaje_por_pregunta": 5,
                },
            ],
            "puntaje_total": 35,
            "nota_aprobacion": "60%",
        },
        "preview_ejemplo": "Examen integrador: 15 M/O + 5 completar + 1 relacionar + 2 desarrollo.",
    },
    "diagnostico": {
        "id": "diagnostico",
        "nombre": "Evaluación diagnóstica",
        "descripcion": "Para tomar al inicio del año o unidad. Detecta conocimientos previos.",
        "tipo": "cuestionario",
        "plan_minimo": "free",
        "estructura": {
            "secciones": [
                {
                    "nombre": "Conocimientos previos",
                    "tipo_preguntas": "opcion_multiple",
                    "cantidad_sugerida": 5,
                    "puntaje_por_pregunta": 1,
                },
                {
                    "nombre": "¿Qué sé sobre el tema?",
                    "tipo_preguntas": "desarrollo",
                    "cantidad_sugerida": 2,
                    "puntaje_por_pregunta": 0,
                },
            ],
            "puntaje_total": 5,
            "nota_aprobacion": None,
        },
        "preview_ejemplo": "5 preguntas + 2 de desarrollo sin puntaje. Solo para diagnóstico.",
    },
    "autoevaluacion": {
        "id": "autoevaluacion",
        "nombre": "Autoevaluación para estudiantes",
        "descripcion": "El estudiante evalúa su propio aprendizaje. Incluye clave de corrección visible.",
        "tipo": "cuestionario",
        "plan_minimo": "pro",
        "estructura": {
            "secciones": [
                {
                    "nombre": "Verificá lo que aprendiste",
                    "tipo_preguntas": "verdadero_falso",
                    "cantidad_sugerida": 6,
                    "puntaje_por_pregunta": 1,
                },
                {
                    "nombre": "Preguntas de aplicación",
                    "tipo_preguntas": "opcion_multiple",
                    "cantidad_sugerida": 4,
                    "puntaje_por_pregunta": 1,
                },
            ],
            "puntaje_total": 10,
            "nota_aprobacion": None,
        },
        "preview_ejemplo": "6 V/F + 4 múltiple opción. Con respuestas al pie para autoevaluar.",
    },
}


def get_template(template_id: str) -> dict | None:
    return TEMPLATES.get(template_id)


def list_templates(plan: str = "free") -> list[dict]:
    """Retorna todas las plantillas. Las Pro se incluyen pero marcadas como bloqueadas."""
    result = []
    for t in TEMPLATES.values():
        item = dict(t)
        item["locked"] = t["plan_minimo"] == "pro" and plan != "pro"
        result.append(item)
    return result
