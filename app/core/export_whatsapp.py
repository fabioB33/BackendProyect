from typing import Any, Dict


class WhatsAppFormatter:
    """Formats educational content for sharing via WhatsApp."""

    def formatear_presentacion(self, contenido: Dict[str, Any], tema: str) -> str:
        titulo = contenido.get("titulo", tema)
        slides = contenido.get("slides", [])
        actividad_final = contenido.get("actividad_final")

        lines = []
        lines.append(f"*{titulo}*")
        lines.append(f"_Presentación generada con ClaseYa_")
        lines.append("")
        lines.append("━" * 30)
        lines.append("")

        for slide in slides:
            numero = slide.get("numero", "")
            titulo_slide = slide.get("titulo", "")
            contenido_slide = slide.get("contenido", [])

            lines.append(f"*📌 Diapositiva {numero}: {titulo_slide}*")
            lines.append("")

            for punto in contenido_slide:
                lines.append(f"▸ {punto}")

            lines.append("")

        if actividad_final and isinstance(actividad_final, dict):
            consigna = actividad_final.get("consigna", "")
            tipo = actividad_final.get("tipo", "")
            duracion = actividad_final.get("duracion_estimada", "")

            lines.append("━" * 30)
            lines.append("")
            lines.append("*📝 Actividad Final*")
            lines.append("")
            lines.append(consigna)
            lines.append("")
            if tipo:
                lines.append(f"_Modalidad: {tipo}_")
            if duracion:
                lines.append(f"_Duración: {duracion}_")
            lines.append("")

        lines.append("━" * 30)
        lines.append("_Generado con ClaseYa_")

        return "\n".join(lines)

    def formatear_actividad(self, contenido: Dict[str, Any], tema: str) -> str:
        titulo = contenido.get("titulo", tema)
        objetivo = contenido.get("objetivo", "")
        consigna_general = contenido.get("consigna_general", "")
        ejercicios = contenido.get("ejercicios", [])
        cierre = contenido.get("cierre", "")

        lines = []
        lines.append(f"*{titulo}*")
        lines.append(f"_Actividad generada con ClaseYa_")
        lines.append("")
        lines.append("━" * 30)
        lines.append("")

        if objetivo:
            lines.append(f"*🎯 Objetivo:*")
            lines.append(objetivo)
            lines.append("")

        if consigna_general:
            lines.append(f"*📋 Consigna general:*")
            lines.append(consigna_general)
            lines.append("")

        lines.append("━" * 30)
        lines.append("")

        for ejercicio in ejercicios:
            numero = ejercicio.get("numero", "")
            consigna = ejercicio.get("consigna", "")
            tipo = ejercicio.get("tipo", "")

            tipo_str = f" _({tipo})_" if tipo else ""
            lines.append(f"*Ejercicio {numero}*{tipo_str}")
            lines.append(consigna)
            lines.append("")

        if cierre:
            lines.append("━" * 30)
            lines.append("")
            lines.append("*🔄 Cierre / Reflexión:*")
            lines.append(cierre)
            lines.append("")

        lines.append("━" * 30)
        lines.append("_Generado con ClaseYa_")

        return "\n".join(lines)

    def formatear_evaluacion(self, contenido: Dict[str, Any], tema: str) -> str:
        titulo = contenido.get("titulo", tema)
        instrucciones = contenido.get("instrucciones_generales", "")
        preguntas = contenido.get("preguntas", [])

        lines = []
        lines.append(f"*{titulo}*")
        lines.append(f"_Evaluación generada con ClaseYa_")
        lines.append("")
        lines.append("━" * 30)
        lines.append("")

        if instrucciones:
            lines.append("*📌 Instrucciones:*")
            lines.append(instrucciones)
            lines.append("")

        puntaje_total = sum(p.get("puntaje", 0) for p in preguntas)
        lines.append(f"_Puntaje total: {puntaje_total} puntos_")
        lines.append("")
        lines.append("━" * 30)
        lines.append("")

        for pregunta in preguntas:
            numero = pregunta.get("numero", "")
            tipo = pregunta.get("tipo", "")
            enunciado = pregunta.get("enunciado", "")
            opciones = pregunta.get("opciones", [])
            puntaje = pregunta.get("puntaje", 1)

            tipo_labels = {
                "opcion_multiple": "Opción múltiple",
                "verdadero_falso": "V/F",
                "desarrollo": "Desarrollo",
            }
            tipo_label = tipo_labels.get(tipo, tipo)

            lines.append(
                f"*{numero}. [{tipo_label} - {puntaje}pt{'s' if puntaje != 1 else ''}]* {enunciado}"
            )

            if opciones:
                for opcion in opciones:
                    lines.append(f"   {opcion}")

            lines.append("")

        lines.append("━" * 30)
        lines.append("_Generado con ClaseYa_")

        return "\n".join(lines)

    def formatear_texto_adaptado(self, contenido: Dict[str, Any], tema: str) -> str:
        texto_adaptado = contenido.get("texto_adaptado", "")
        cambios = contenido.get("cambios_realizados", [])
        nivel = contenido.get("nivel_legibilidad", "")

        lines = []
        lines.append(f"*Texto Adaptado — {tema}*")
        lines.append(f"_Adaptado con ClaseYa_")
        lines.append("")
        lines.append("━" * 30)
        lines.append("")
        lines.append(texto_adaptado)
        lines.append("")

        if cambios:
            lines.append("━" * 30)
            lines.append("")
            lines.append("*📝 Cambios realizados:*")
            for cambio in cambios:
                lines.append(f"▸ {cambio}")
            lines.append("")

        if nivel:
            lines.append(f"_Nivel de legibilidad: {nivel}_")
            lines.append("")

        lines.append("━" * 30)
        lines.append("_Generado con ClaseYa_")

        return "\n".join(lines)


whatsapp_formatter = WhatsAppFormatter()
