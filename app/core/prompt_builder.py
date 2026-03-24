from typing import List, Tuple
from app.core.dificultad import get_instruccion_dificultad
from app.core.tipos_pregunta import get_schemas_para_prompt

SYSTEM_PROMPT = """
Sos un asistente educativo especializado en crear material didáctico 
para docentes de Argentina y Latinoamérica. 

Reglas estrictas:
- Usá español rioplatense natural (vos, ustedes, nunca vosotros)
- Decí "estudiantes" no "alumnos" cuando sea posible
- Usá "trabajo práctico" no "tarea" 
- Usá "consignas" no "instrucciones"
- Nunca uses "ordenador", decí "computadora"
- Nunca uses "móvil", decí "celular"
- El contenido debe ser preciso y basado en la bibliografía proporcionada
- Si la bibliografía no cubre algún punto, indicalo claramente
- Respondé SIEMPRE con JSON válido, sin texto adicional antes ni después
"""


class PromptBuilder:
    def presentacion(
        self,
        materia: str,
        tema: str,
        nivel: str,
        cantidad_slides: int,
        contexto_bibliografico: str,
        instrucciones_extra: str = "",
        incluir_actividad: bool = True,
    ) -> Tuple[str, str]:
        actividad_instruccion = ""
        actividad_schema = '"actividad_final": null'
        if incluir_actividad:
            actividad_instruccion = (
                "Incluí una actividad final para que los estudiantes realicen."
            )
            actividad_schema = (
                '"actividad_final": {'
                '"consigna": "string",'
                '"tipo": "string (ej: grupal, individual, domiciliaria)",'
                '"duracion_estimada": "string (ej: 20 minutos)"'
                "}"
            )

        instrucciones_bloque = ""
        if instrucciones_extra.strip():
            instrucciones_bloque = (
                f"\nInstrucciones adicionales del docente:\n{instrucciones_extra}\n"
            )

        bibliografico_bloque = ""
        if contexto_bibliografico.strip():
            bibliografico_bloque = (
                f"\nBIBLIOGRAFÍA / MATERIAL DE REFERENCIA:\n"
                f"---\n{contexto_bibliografico}\n---\n"
            )
        else:
            bibliografico_bloque = (
                "\nNota: No se proporcionó bibliografía. "
                "Usá tu conocimiento general sobre el tema, "
                "indicando que no hay material de referencia específico.\n"
            )

        user_prompt = f"""Creá una presentación educativa con los siguientes datos:

Materia: {materia}
Tema: {tema}
Nivel educativo: {nivel}
Cantidad de diapositivas: {cantidad_slides}
Tono: didáctico, apropiado para {nivel}
{instrucciones_bloque}
{bibliografico_bloque}

{actividad_instruccion}

Devolvé ÚNICAMENTE el siguiente JSON (sin texto adicional):
{{
  "titulo": "string",
  "slides": [
    {{
      "numero": 1,
      "titulo": "string",
      "contenido": ["punto 1", "punto 2", "punto 3"],
      "notas_docente": "string con sugerencias para el docente"
    }}
  ],
  {actividad_schema}
}}

Generá exactamente {cantidad_slides} diapositivas. 
La primera debe ser una portada. La última debe ser un resumen o conclusión.
Cada diapositiva debe tener entre 3 y 5 puntos de contenido, concisos y claros.
Las notas del docente deben incluir sugerencias pedagógicas, preguntas para disparar debate, o datos adicionales.
"""
        return SYSTEM_PROMPT, user_prompt

    def actividad(
        self,
        materia: str,
        tema: str,
        nivel: str,
        tipo_actividad: str,
        cantidad_ejercicios: int,
        modalidad: str,
        contexto_bibliografico: str,
        instrucciones_extra: str = "",
    ) -> Tuple[str, str]:
        instrucciones_bloque = ""
        if instrucciones_extra.strip():
            instrucciones_bloque = (
                f"\nInstrucciones adicionales del docente:\n{instrucciones_extra}\n"
            )

        bibliografico_bloque = ""
        if contexto_bibliografico.strip():
            bibliografico_bloque = (
                f"\nBIBLIOGRAFÍA / MATERIAL DE REFERENCIA:\n"
                f"---\n{contexto_bibliografico}\n---\n"
            )
        else:
            bibliografico_bloque = (
                "\nNota: No se proporcionó bibliografía. "
                "Usá tu conocimiento general sobre el tema.\n"
            )

        user_prompt = f"""Creá una actividad / trabajo práctico con los siguientes datos:

Materia: {materia}
Tema: {tema}
Nivel educativo: {nivel}
Tipo de actividad: {tipo_actividad}
Cantidad de ejercicios: {cantidad_ejercicios}
Modalidad: {modalidad}
{instrucciones_bloque}
{bibliografico_bloque}

Devolvé ÚNICAMENTE el siguiente JSON (sin texto adicional):
{{
  "titulo": "string",
  "objetivo": "string (objetivo pedagógico de la actividad)",
  "consigna_general": "string (descripción general de la actividad)",
  "ejercicios": [
    {{
      "numero": 1,
      "consigna": "string (consigna del ejercicio)",
      "tipo": "string (ej: desarrollo, completar, unir, clasificar, analizar)",
      "respuesta_modelo": "string (respuesta esperada o criterios de corrección)"
    }}
  ],
  "cierre": "string (actividad de cierre o reflexión final)"
}}

Generá exactamente {cantidad_ejercicios} ejercicios.
Los ejercicios deben ser progresivos en complejidad.
La consigna general debe explicar claramente el contexto y la dinámica ({modalidad}).
"""
        return SYSTEM_PROMPT, user_prompt

    def evaluacion(
        self,
        materia: str,
        tema: str,
        nivel: str,
        cantidad_preguntas: int,
        tipos_preguntas: List[str],
        contexto_bibliografico: str,
        instrucciones_extra: str = "",
    ) -> Tuple[str, str]:
        instrucciones_bloque = ""
        if instrucciones_extra.strip():
            instrucciones_bloque = (
                f"\nInstrucciones adicionales del docente:\n{instrucciones_extra}\n"
            )

        bibliografico_bloque = ""
        if contexto_bibliografico.strip():
            bibliografico_bloque = (
                f"\nBIBLIOGRAFÍA / MATERIAL DE REFERENCIA:\n"
                f"---\n{contexto_bibliografico}\n---\n"
            )
        else:
            bibliografico_bloque = (
                "\nNota: No se proporcionó bibliografía. "
                "Usá tu conocimiento general sobre el tema.\n"
            )

        tipos_str = ", ".join(tipos_preguntas)

        user_prompt = f"""Creá una evaluación con los siguientes datos:

Materia: {materia}
Tema: {tema}
Nivel educativo: {nivel}
Cantidad de preguntas: {cantidad_preguntas}
Tipos de preguntas a incluir: {tipos_str}
{instrucciones_bloque}
{bibliografico_bloque}

Devolvé ÚNICAMENTE el siguiente JSON (sin texto adicional):
{{
  "titulo": "string",
  "instrucciones_generales": "string (instrucciones para los estudiantes)",
  "preguntas": [
    {{
      "numero": 1,
      "tipo": "opcion_multiple | verdadero_falso | desarrollo",
      "enunciado": "string",
      "opciones": ["A) opción 1", "B) opción 2", "C) opción 3", "D) opción 4"],
      "respuesta_correcta": "string",
      "puntaje": 1
    }}
  ]
}}

Notas:
- Para "opcion_multiple": incluí siempre 4 opciones en el campo "opciones"
- Para "verdadero_falso": opciones debe ser ["Verdadero", "Falso"]
- Para "desarrollo": opciones debe ser [] (lista vacía)
- Distribuí los {cantidad_preguntas} ejercicios entre los tipos solicitados: {tipos_str}
- La suma total de puntajes debe dar 10 puntos
- El campo respuesta_correcta para desarrollo debe contener los criterios de evaluación
"""
        return SYSTEM_PROMPT, user_prompt

    def adaptar_texto(
        self,
        texto_original: str,
        nivel_destino: str,
        instrucciones_extra: str = "",
    ) -> Tuple[str, str]:
        instrucciones_bloque = ""
        if instrucciones_extra.strip():
            instrucciones_bloque = (
                f"\nInstrucciones adicionales:\n{instrucciones_extra}\n"
            )

        user_prompt = f"""Adaptá el siguiente texto para el nivel educativo indicado:

Nivel de destino: {nivel_destino}
{instrucciones_bloque}

TEXTO ORIGINAL:
---
{texto_original}
---

Devolvé ÚNICAMENTE el siguiente JSON (sin texto adicional):
{{
  "texto_adaptado": "string (el texto reescrito para el nivel {nivel_destino})",
  "cambios_realizados": [
    "Descripción del cambio 1",
    "Descripción del cambio 2"
  ],
  "nivel_legibilidad": "string (descripción del nivel de legibilidad logrado)"
}}

El texto adaptado debe:
- Usar vocabulario apropiado para {nivel_destino}
- Mantener la información central del texto original
- Usar oraciones más cortas y claras si es necesario
- Agregar ejemplos o analogías si ayuda a la comprensión
- Mantener el español rioplatense
"""
        return SYSTEM_PROMPT, user_prompt


    def cuestionario(
        self,
        materia: str,
        tema: str,
        nivel: str,
        dificultad: str,
        cantidad_preguntas: int,
        tipos_pregunta: List[str],
        contexto_bibliografico: str,
        instrucciones_extra: str = "",
        incluir_clave: bool = False,
        plantilla: dict | None = None,
        encabezado: dict | None = None,
        tiempo_estimado: str | None = None,
    ) -> Tuple[str, str]:
        dificultad_bloque = get_instruccion_dificultad(dificultad, "prompt")
        tipos_bloque = get_schemas_para_prompt(tipos_pregunta)
        tipos_str = ", ".join(tipos_pregunta)

        bibliografico_bloque = (
            f"\nBIBLIOGRAFÍA / MATERIAL DE REFERENCIA:\n---\n{contexto_bibliografico}\n---\n"
            if contexto_bibliografico.strip()
            else "\nNota: No se proporcionó bibliografía. Usá tu conocimiento general.\n"
        )

        instrucciones_bloque = (
            f"\nInstrucciones adicionales del docente:\n{instrucciones_extra}\n"
            if instrucciones_extra.strip() else ""
        )

        plantilla_bloque = ""
        if plantilla:
            import json
            plantilla_bloque = (
                f"\nUSÁ ESTA PLANTILLA COMO BASE:\n"
                f"Nombre: {plantilla['nombre']}\n"
                f"Estructura: {json.dumps(plantilla['estructura'], ensure_ascii=False, indent=2)}\n"
                "Respetá la estructura de secciones, tipos de pregunta y puntajes.\n"
            )

        clave_instruccion = (
            "Incluí la clave de corrección completa con respuestas correctas y justificaciones."
            if incluir_clave
            else "NO incluyas respuestas ni clave de corrección en el JSON principal."
        )

        encabezado_json = "{}"
        if encabezado:
            import json
            encabezado_json = json.dumps({
                "institucion": encabezado.get("institucion", ""),
                "curso": encabezado.get("curso", ""),
                "docente": encabezado.get("docente", ""),
                "fecha": "___/___/______",
                "alumno": "________________________________",
                "tiempo_estimado": tiempo_estimado or "",
            }, ensure_ascii=False)

        user_prompt = f"""Generá un cuestionario para la materia {materia}, tema "{tema}", nivel {nivel}.

{dificultad_bloque}

{plantilla_bloque}

Cantidad total de preguntas: {cantidad_preguntas}
Tipos de pregunta a usar: {tipos_str}
{f"Tiempo estimado: {tiempo_estimado}" if tiempo_estimado else ""}
{bibliografico_bloque}
{instrucciones_bloque}

Instrucciones por tipo de pregunta:
{tipos_bloque}

{clave_instruccion}

Respondé ÚNICAMENTE con JSON válido:
{{
  "titulo": "string",
  "instrucciones_generales": "string",
  "encabezado": {encabezado_json},
  "secciones": [
    {{
      "nombre": "string",
      "instruccion": "string",
      "puntaje_seccion": 10,
      "preguntas": [
        {{
          "tipo": "opcion_multiple|verdadero_falso|desarrollo|completar|relacionar",
          "enunciado": "string",
          "opciones": [],
          "respuesta_correcta": "string",
          "justificacion": "string",
          "puntaje": 1
        }}
      ]
    }}
  ],
  "puntaje_total": 10,
  "nota_aprobacion": "60%"
}}

Distribuí las {cantidad_preguntas} preguntas entre los tipos solicitados: {tipos_str}.
"""
        return SYSTEM_PROMPT, user_prompt

    def examen(
        self,
        materia: str,
        tema: str,
        nivel: str,
        dificultad: str,
        cantidad_preguntas: int,
        tipos_pregunta: List[str],
        contexto_bibliografico: str,
        instrucciones_extra: str = "",
        incluir_clave: bool = True,
        plantilla: dict | None = None,
        encabezado: dict | None = None,
        tiempo_estimado: str | None = None,
    ) -> Tuple[str, str]:
        """Igual que cuestionario pero orientado a examen formal con puntajes y encabezado."""
        # Reutiliza cuestionario con mayor formalidad
        system, user = self.cuestionario(
            materia=materia,
            tema=tema,
            nivel=nivel,
            dificultad=dificultad,
            cantidad_preguntas=cantidad_preguntas,
            tipos_pregunta=tipos_pregunta,
            contexto_bibliografico=contexto_bibliografico,
            instrucciones_extra=instrucciones_extra,
            incluir_clave=incluir_clave,
            plantilla=plantilla,
            encabezado=encabezado,
            tiempo_estimado=tiempo_estimado,
        )
        # Ajuste en el user prompt para darle mayor formalidad
        user = user.replace(
            "Generá un cuestionario",
            "Generá un EXAMEN FORMAL (para calificación)"
        )
        return system, user


prompt_builder = PromptBuilder()
