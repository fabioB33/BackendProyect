"""
Define los tipos de pregunta disponibles, sus schemas JSON esperados
y las instrucciones para el LLM.
"""

TIPOS_PREGUNTA: dict[str, dict] = {
    "opcion_multiple": {
        "label": "Opción múltiple",
        "descripcion": "Una pregunta con 4 opciones, solo una correcta.",
        "json_schema": {
            "tipo": "opcion_multiple",
            "enunciado": "string",
            "opciones": ["A) ...", "B) ...", "C) ...", "D) ..."],
            "respuesta_correcta": "string (ej: 'A')",
            "justificacion": "string (por qué es correcta)",
            "puntaje": "number",
        },
        "instruccion": (
            "Generá 4 opciones plausibles (A, B, C, D). "
            "Solo una debe ser correcta. Los distractores deben ser verosímiles."
        ),
    },
    "verdadero_falso": {
        "label": "Verdadero / Falso",
        "descripcion": "Afirmación que el estudiante debe clasificar como V o F.",
        "json_schema": {
            "tipo": "verdadero_falso",
            "enunciado": "string (afirmación, no pregunta)",
            "opciones": ["Verdadero", "Falso"],
            "respuesta_correcta": "string ('Verdadero' o 'Falso')",
            "justificacion": "string",
            "puntaje": "number",
        },
        "instruccion": (
            "El enunciado debe ser una afirmación clara (no una pregunta). "
            "Incluí tanto afirmaciones verdaderas como falsas."
        ),
    },
    "desarrollo": {
        "label": "Desarrollo",
        "descripcion": "Pregunta abierta que requiere respuesta elaborada.",
        "json_schema": {
            "tipo": "desarrollo",
            "enunciado": "string",
            "opciones": [],
            "respuesta_correcta": "string (criterios de evaluación y puntos clave esperados)",
            "puntaje": "number",
        },
        "instruccion": (
            "Formulá una pregunta que requiera análisis, síntesis o evaluación. "
            "En respuesta_correcta incluí los criterios de corrección y puntos clave esperados."
        ),
    },
    "completar": {
        "label": "Completar espacios",
        "descripcion": "Oración con espacio en blanco para completar.",
        "json_schema": {
            "tipo": "completar",
            "enunciado": "string (usá '___' para el espacio en blanco)",
            "opciones": [],
            "respuesta_correcta": "string (la palabra o frase que completa)",
            "puntaje": "number",
        },
        "instruccion": (
            "Usá '___' para indicar el espacio en blanco. "
            "La respuesta debe ser única y no ambigua."
        ),
    },
    "relacionar": {
        "label": "Relacionar columnas",
        "descripcion": "Dos columnas para unir con flechas.",
        "json_schema": {
            "tipo": "relacionar",
            "enunciado": "string (instrucción general)",
            "columna_a": ["item1", "item2", "item3"],
            "columna_b": ["descripcion1", "descripcion2", "descripcion3"],
            "respuesta_correcta": {"item1": "descripcion1", "item2": "descripcion3"},
            "puntaje": "number",
        },
        "instruccion": (
            "Generá dos columnas con al menos 4 items cada una para relacionar. "
            "Puede haber items en columna_b que no corresponden a ninguno de columna_a (distractores)."
        ),
    },
}

TIPOS_VALIDOS = set(TIPOS_PREGUNTA.keys())


def get_schemas_para_prompt(tipos: list[str]) -> str:
    """Retorna las instrucciones y schemas de los tipos solicitados para incluir en el prompt."""
    lineas = []
    for tipo in tipos:
        if tipo in TIPOS_PREGUNTA:
            t = TIPOS_PREGUNTA[tipo]
            lineas.append(
                f"- **{t['label']}**: {t['instruccion']}"
            )
    return "\n".join(lineas)
