import io
from typing import Any, Dict, List
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    PageBreak,
)
from reportlab.pdfgen import canvas


# Brand colors
COLOR_PRIMARY = colors.HexColor("#1E3A5F")
COLOR_ACCENT = colors.HexColor("#2563EB")
COLOR_GREEN = colors.HexColor("#2D6A4F")
COLOR_LIGHT_BG = colors.HexColor("#F0F4F8")
COLOR_DARK_TEXT = colors.HexColor("#1F2937")
COLOR_GRAY = colors.HexColor("#6B7280")
COLOR_BORDER = colors.HexColor("#D1D5DB")


def _get_styles() -> Dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "ClaseYaTitle",
            parent=base["Title"],
            fontSize=22,
            textColor=COLOR_PRIMARY,
            spaceAfter=12,
            fontName="Helvetica-Bold",
        ),
        "heading1": ParagraphStyle(
            "ClaseYaH1",
            parent=base["Heading1"],
            fontSize=16,
            textColor=COLOR_PRIMARY,
            spaceAfter=8,
            spaceBefore=16,
            fontName="Helvetica-Bold",
        ),
        "heading2": ParagraphStyle(
            "ClaseYaH2",
            parent=base["Heading2"],
            fontSize=13,
            textColor=COLOR_ACCENT,
            spaceAfter=6,
            spaceBefore=12,
            fontName="Helvetica-Bold",
        ),
        "body": ParagraphStyle(
            "ClaseYaBody",
            parent=base["Normal"],
            fontSize=11,
            textColor=COLOR_DARK_TEXT,
            spaceAfter=6,
            leading=16,
            fontName="Helvetica",
        ),
        "small": ParagraphStyle(
            "ClaseYaSmall",
            parent=base["Normal"],
            fontSize=9,
            textColor=COLOR_GRAY,
            spaceAfter=4,
            fontName="Helvetica",
        ),
        "answer": ParagraphStyle(
            "ClaseYaAnswer",
            parent=base["Normal"],
            fontSize=10,
            textColor=COLOR_GREEN,
            spaceAfter=4,
            fontName="Helvetica-Oblique",
        ),
        "header_text": ParagraphStyle(
            "ClaseYaHeaderText",
            parent=base["Normal"],
            fontSize=10,
            textColor=COLOR_PRIMARY,
            fontName="Helvetica-Bold",
        ),
        "footer_text": ParagraphStyle(
            "ClaseYaFooter",
            parent=base["Normal"],
            fontSize=8,
            textColor=COLOR_GRAY,
            alignment=TA_CENTER,
            fontName="Helvetica",
        ),
    }
    return styles


def _build_header_footer(canvas_obj: canvas.Canvas, doc: Any, titulo: str) -> None:
    canvas_obj.saveState()
    width, height = A4

    # Header
    canvas_obj.setFillColor(COLOR_PRIMARY)
    canvas_obj.rect(0, height - 1.5 * cm, width, 1.5 * cm, fill=True, stroke=False)
    canvas_obj.setFillColor(colors.white)
    canvas_obj.setFont("Helvetica-Bold", 12)
    canvas_obj.drawString(1 * cm, height - 1.0 * cm, "ClaseYa")
    canvas_obj.setFont("Helvetica", 10)
    canvas_obj.drawRightString(width - 1 * cm, height - 1.0 * cm, titulo[:60])

    # Footer
    canvas_obj.setFillColor(COLOR_GRAY)
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawCentredString(
        width / 2, 0.7 * cm, f"Página {canvas_obj.getPageNumber()}"
    )
    canvas_obj.setFont("Helvetica", 7)
    canvas_obj.drawRightString(
        width - 1 * cm, 0.7 * cm, "Generado con ClaseYa — claseyah"
    )

    canvas_obj.restoreState()


class PDFExporter:
    def _make_doc(self, buffer: io.BytesIO) -> SimpleDocTemplate:
        return SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2.5 * cm,
            bottomMargin=2 * cm,
        )

    def crear_actividad(self, contenido: Dict[str, Any], tema: str) -> bytes:
        buffer = io.BytesIO()
        doc = self._make_doc(buffer)
        styles = _get_styles()
        story = []

        titulo = contenido.get("titulo", tema)
        objetivo = contenido.get("objetivo", "")
        consigna_general = contenido.get("consigna_general", "")
        ejercicios = contenido.get("ejercicios", [])
        cierre = contenido.get("cierre", "")

        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph(titulo, styles["title"]))
        story.append(HRFlowable(width="100%", thickness=2, color=COLOR_PRIMARY))
        story.append(Spacer(1, 0.3 * cm))

        if objetivo:
            story.append(Paragraph("<b>Objetivo:</b>", styles["heading2"]))
            story.append(Paragraph(objetivo, styles["body"]))

        if consigna_general:
            story.append(Paragraph("<b>Consigna general:</b>", styles["heading2"]))
            story.append(Paragraph(consigna_general, styles["body"]))

        story.append(Spacer(1, 0.5 * cm))
        story.append(HRFlowable(width="100%", thickness=1, color=COLOR_BORDER))
        story.append(Spacer(1, 0.3 * cm))

        for ejercicio in ejercicios:
            numero = ejercicio.get("numero", "")
            consigna = ejercicio.get("consigna", "")
            tipo = ejercicio.get("tipo", "")

            header = f"<b>Ejercicio {numero}</b>"
            if tipo:
                header += f"  <font size='9' color='#6B7280'>({tipo})</font>"
            story.append(Paragraph(header, styles["heading2"]))
            story.append(Paragraph(consigna, styles["body"]))
            story.append(Spacer(1, 1 * cm))

        if cierre:
            story.append(HRFlowable(width="100%", thickness=1, color=COLOR_BORDER))
            story.append(Spacer(1, 0.3 * cm))
            story.append(Paragraph("<b>Cierre / Reflexión final:</b>", styles["heading2"]))
            story.append(Paragraph(cierre, styles["body"]))

        def on_page(c, d):
            _build_header_footer(c, d, titulo)

        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
        buffer.seek(0)
        return buffer.read()

    def crear_evaluacion(self, contenido: Dict[str, Any], tema: str) -> bytes:
        buffer = io.BytesIO()
        doc = self._make_doc(buffer)
        styles = _get_styles()

        titulo = contenido.get("titulo", tema)
        instrucciones = contenido.get("instrucciones_generales", "")
        preguntas = contenido.get("preguntas", [])

        # Student version
        story = []
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph(titulo, styles["title"]))
        story.append(HRFlowable(width="100%", thickness=2, color=COLOR_PRIMARY))
        story.append(Spacer(1, 0.3 * cm))

        # Name / date fields
        data_table = [
            [
                Paragraph("Nombre y Apellido: ___________________________________", styles["body"]),
                Paragraph("Fecha: _____________", styles["body"]),
            ]
        ]
        t = Table(data_table, colWidths=[12 * cm, 5 * cm])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(t)
        story.append(Spacer(1, 0.5 * cm))

        if instrucciones:
            story.append(Paragraph("<b>Instrucciones:</b>", styles["heading2"]))
            story.append(Paragraph(instrucciones, styles["body"]))
            story.append(Spacer(1, 0.3 * cm))

        story.append(HRFlowable(width="100%", thickness=1, color=COLOR_BORDER))
        story.append(Spacer(1, 0.3 * cm))

        puntaje_total = sum(p.get("puntaje", 0) for p in preguntas)

        for pregunta in preguntas:
            numero = pregunta.get("numero", "")
            tipo = pregunta.get("tipo", "")
            enunciado = pregunta.get("enunciado", "")
            opciones = pregunta.get("opciones", [])
            puntaje = pregunta.get("puntaje", 1)

            tipo_label = {"opcion_multiple": "Opción múltiple", "verdadero_falso": "Verdadero / Falso", "desarrollo": "Desarrollo"}.get(tipo, tipo)
            header = f"<b>Pregunta {numero}</b> <font size='9' color='#6B7280'>({tipo_label} — {puntaje} pt{'s' if puntaje != 1 else ''})</font>"
            story.append(Paragraph(header, styles["heading2"]))
            story.append(Paragraph(enunciado, styles["body"]))

            if opciones:
                for opcion in opciones:
                    story.append(Paragraph(f"   {opcion}", styles["body"]))
                story.append(Spacer(1, 0.3 * cm))
            elif tipo == "desarrollo":
                # Add lines for writing
                for _ in range(5):
                    story.append(
                        HRFlowable(
                            width="100%",
                            thickness=0.5,
                            color=COLOR_BORDER,
                            spaceAfter=14,
                        )
                    )
                story.append(Spacer(1, 0.3 * cm))
            else:
                story.append(Spacer(1, 0.5 * cm))

        story.append(HRFlowable(width="100%", thickness=1, color=COLOR_PRIMARY))
        story.append(
            Paragraph(
                f"<b>Puntaje total: {puntaje_total} puntos</b>",
                styles["small"],
            )
        )

        # Answer key on last page
        story.append(PageBreak())
        story.append(Paragraph("Clave de Respuestas — Solo para el Docente", styles["title"]))
        story.append(HRFlowable(width="100%", thickness=2, color=COLOR_GREEN))
        story.append(Spacer(1, 0.3 * cm))

        for pregunta in preguntas:
            numero = pregunta.get("numero", "")
            enunciado = pregunta.get("enunciado", "")
            respuesta = pregunta.get("respuesta_correcta", "")
            story.append(
                Paragraph(
                    f"<b>Pregunta {numero}:</b> {enunciado[:80]}{'...' if len(enunciado) > 80 else ''}",
                    styles["body"],
                )
            )
            story.append(
                Paragraph(
                    f"✓ Respuesta: {respuesta}",
                    styles["answer"],
                )
            )
            story.append(Spacer(1, 0.2 * cm))

        def on_page(c, d):
            _build_header_footer(c, d, titulo)

        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
        buffer.seek(0)
        return buffer.read()

    def crear_presentacion_resumen(self, contenido: Dict[str, Any], tema: str) -> bytes:
        buffer = io.BytesIO()
        doc = self._make_doc(buffer)
        styles = _get_styles()

        titulo = contenido.get("titulo", tema)
        slides = contenido.get("slides", [])
        actividad_final = contenido.get("actividad_final")

        story = []
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph(f"Resumen de presentación: {titulo}", styles["title"]))
        story.append(HRFlowable(width="100%", thickness=2, color=COLOR_PRIMARY))
        story.append(Spacer(1, 0.3 * cm))

        for slide in slides:
            numero = slide.get("numero", "")
            titulo_slide = slide.get("titulo", "")
            contenido_slide = slide.get("contenido", [])
            notas = slide.get("notas_docente", "")

            story.append(
                Paragraph(
                    f"<b>Diapositiva {numero}: {titulo_slide}</b>",
                    styles["heading1"],
                )
            )

            for punto in contenido_slide:
                story.append(Paragraph(f"• {punto}", styles["body"]))

            if notas:
                story.append(Spacer(1, 0.2 * cm))
                story.append(
                    Paragraph(
                        f"<i>Nota del docente: {notas}</i>",
                        styles["small"],
                    )
                )

            story.append(Spacer(1, 0.4 * cm))
            story.append(HRFlowable(width="100%", thickness=0.5, color=COLOR_BORDER))
            story.append(Spacer(1, 0.3 * cm))

        if actividad_final and isinstance(actividad_final, dict):
            story.append(Paragraph("Actividad Final", styles["heading1"]))
            consigna = actividad_final.get("consigna", "")
            tipo = actividad_final.get("tipo", "")
            duracion = actividad_final.get("duracion_estimada", "")
            story.append(Paragraph(consigna, styles["body"]))
            story.append(
                Paragraph(
                    f"<b>Modalidad:</b> {tipo}  |  <b>Duración estimada:</b> {duracion}",
                    styles["small"],
                )
            )

        def on_page(c, d):
            _build_header_footer(c, d, titulo)

        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
        buffer.seek(0)
        return buffer.read()


pdf_exporter = PDFExporter()
