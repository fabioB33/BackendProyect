import io
from typing import Any, Dict
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN


# Brand colors
COLOR_DARK_BLUE = RGBColor(0x1E, 0x3A, 0x5F)
COLOR_ACCENT_BLUE = RGBColor(0x25, 0x63, 0xEB)
COLOR_GREEN = RGBColor(0x2D, 0x6A, 0x4F)
COLOR_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
COLOR_LIGHT_GRAY = RGBColor(0xF8, 0xF9, 0xFA)
COLOR_DARK_TEXT = RGBColor(0x1F, 0x29, 0x37)


def _set_background(slide, color: RGBColor) -> None:
    from pptx.oxml.ns import qn
    from lxml import etree

    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_text_box(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: int,
    bold: bool = False,
    color: RGBColor = COLOR_DARK_TEXT,
    alignment=PP_ALIGN.LEFT,
    wrap: bool = True,
) -> Any:
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = alignment
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return txBox


class PPTXExporter:
    SLIDE_WIDTH = Inches(13.33)
    SLIDE_HEIGHT = Inches(7.5)

    def crear(self, slides_data: Dict[str, Any], tema: str) -> bytes:
        prs = Presentation()
        prs.slide_width = self.SLIDE_WIDTH
        prs.slide_height = self.SLIDE_HEIGHT

        blank_layout = prs.slide_layouts[6]  # Blank layout

        slides = slides_data.get("slides", [])
        titulo_presentacion = slides_data.get("titulo", tema)
        actividad_final = slides_data.get("actividad_final")

        for i, slide_data in enumerate(slides):
            slide = prs.slides.add_slide(blank_layout)

            if i == 0:
                # Cover slide: dark blue background
                _set_background(slide, COLOR_DARK_BLUE)

                # Title
                title_text = slide_data.get("titulo", titulo_presentacion)
                _add_text_box(
                    slide,
                    left=1.0,
                    top=2.0,
                    width=11.33,
                    height=2.0,
                    text=title_text,
                    font_size=40,
                    bold=True,
                    color=COLOR_WHITE,
                    alignment=PP_ALIGN.CENTER,
                )

                # Subtitle with materia + nivel from notes
                notas = slide_data.get("notas_docente", "")
                _add_text_box(
                    slide,
                    left=1.0,
                    top=4.2,
                    width=11.33,
                    height=0.8,
                    text=notas if notas else "ClaseYa — Material Educativo",
                    font_size=18,
                    bold=False,
                    color=COLOR_WHITE,
                    alignment=PP_ALIGN.CENTER,
                )

                # ClaseYa watermark
                _add_text_box(
                    slide,
                    left=0.3,
                    top=6.8,
                    width=12.73,
                    height=0.4,
                    text="Generado con ClaseYa",
                    font_size=10,
                    bold=False,
                    color=RGBColor(0xA0, 0xB4, 0xC8),
                    alignment=PP_ALIGN.RIGHT,
                )
            else:
                # Content slide: white background
                _set_background(slide, COLOR_WHITE)

                # Title bar (top strip)
                from pptx.oxml.ns import qn
                from lxml import etree

                title_box = slide.shapes.add_shape(
                    1,  # MSO_SHAPE_TYPE.RECTANGLE
                    Inches(0),
                    Inches(0),
                    Inches(13.33),
                    Inches(1.1),
                )
                title_box.fill.solid()
                title_box.fill.fore_color.rgb = COLOR_DARK_BLUE
                title_box.line.fill.background()

                # Slide title text
                slide_title = slide_data.get("titulo", f"Diapositiva {i + 1}")
                _add_text_box(
                    slide,
                    left=0.3,
                    top=0.1,
                    width=12.73,
                    height=0.9,
                    text=slide_title,
                    font_size=24,
                    bold=True,
                    color=COLOR_WHITE,
                    alignment=PP_ALIGN.LEFT,
                )

                # Slide number
                _add_text_box(
                    slide,
                    left=11.83,
                    top=0.15,
                    width=1.2,
                    height=0.8,
                    text=f"{i + 1}/{len(slides)}",
                    font_size=12,
                    bold=False,
                    color=RGBColor(0xA0, 0xB4, 0xC8),
                    alignment=PP_ALIGN.RIGHT,
                )

                # Content bullets
                contenido = slide_data.get("contenido", [])
                content_top = 1.3
                content_height_per_item = min(
                    0.7, (5.5 - content_top) / max(len(contenido), 1)
                )

                for j, punto in enumerate(contenido):
                    _add_text_box(
                        slide,
                        left=0.5,
                        top=content_top + j * content_height_per_item,
                        width=12.0,
                        height=content_height_per_item,
                        text=f"• {punto}",
                        font_size=18,
                        bold=False,
                        color=COLOR_DARK_TEXT,
                        alignment=PP_ALIGN.LEFT,
                    )

                # Speaker notes
                notas = slide_data.get("notas_docente", "")
                if notas:
                    notes_slide = slide.notes_slide
                    tf = notes_slide.notes_text_frame
                    tf.text = notas

        # Activity slide (if present)
        if actividad_final and isinstance(actividad_final, dict):
            slide = prs.slides.add_slide(blank_layout)
            _set_background(slide, COLOR_GREEN)

            _add_text_box(
                slide,
                left=0.5,
                top=0.3,
                width=12.33,
                height=0.9,
                text="Actividad Final",
                font_size=30,
                bold=True,
                color=COLOR_WHITE,
                alignment=PP_ALIGN.CENTER,
            )

            consigna = actividad_final.get("consigna", "")
            _add_text_box(
                slide,
                left=0.8,
                top=1.5,
                width=11.73,
                height=3.5,
                text=consigna,
                font_size=20,
                bold=False,
                color=COLOR_WHITE,
                alignment=PP_ALIGN.LEFT,
            )

            tipo = actividad_final.get("tipo", "")
            duracion = actividad_final.get("duracion_estimada", "")
            meta_text = f"Modalidad: {tipo}  |  Duración estimada: {duracion}"
            _add_text_box(
                slide,
                left=0.5,
                top=5.5,
                width=12.33,
                height=0.6,
                text=meta_text,
                font_size=14,
                bold=False,
                color=RGBColor(0xA8, 0xD8, 0xC0),
                alignment=PP_ALIGN.CENTER,
            )

        buffer = io.BytesIO()
        prs.save(buffer)
        buffer.seek(0)
        return buffer.read()


pptx_exporter = PPTXExporter()
