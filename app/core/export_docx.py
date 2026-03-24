"""
Exporta cuestionarios y exámenes a Word (.docx) formateados para imprimir.
La clave de corrección va siempre en una página separada.
"""

import io
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _agregar_linea_horizontal(doc: Document) -> None:
    """Agrega un separador horizontal."""
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "AAAAAA")
    pBdr.append(bottom)
    pPr.append(pBdr)


def _configurar_pagina(doc: Document) -> None:
    """Configura márgenes A4."""
    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)


def _agregar_encabezado(doc: Document, encabezado: dict | None, titulo: str, materia: str = "") -> None:
    """Agrega el encabezado institucional y el título."""
    if encabezado and encabezado.get("institucion"):
        inst = doc.add_paragraph(encabezado["institucion"])
        inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
        inst.runs[0].font.bold = True
        inst.runs[0].font.size = Pt(12)

    # Título
    titulo_p = doc.add_paragraph(titulo)
    titulo_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    titulo_p.runs[0].font.bold = True
    titulo_p.runs[0].font.size = Pt(14)
    titulo_p.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

    if materia:
        mat_p = doc.add_paragraph(f"Materia: {materia}")
        mat_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        mat_p.runs[0].font.size = Pt(11)

    # Datos del alumno
    doc.add_paragraph()
    if encabezado:
        datos_linea = []
        if encabezado.get("curso"):
            datos_linea.append(f"Curso: {encabezado['curso']}")
        if encabezado.get("docente"):
            datos_linea.append(f"Docente: {encabezado['docente']}")
        if encabezado.get("tiempo_estimado"):
            datos_linea.append(f"Tiempo: {encabezado['tiempo_estimado']}")
        if datos_linea:
            p = doc.add_paragraph("  |  ".join(datos_linea))
            p.runs[0].font.size = Pt(10)

    p_alumno = doc.add_paragraph("Nombre y apellido: ________________________________________   Fecha: ___/___/______")
    p_alumno.runs[0].font.size = Pt(10)

    _agregar_linea_horizontal(doc)
    doc.add_paragraph()


def _formatear_pregunta_opcion_multiple(doc: Document, pregunta: dict, num: int) -> None:
    p = doc.add_paragraph()
    run = p.add_run(f"{num}. {pregunta['enunciado']}")
    run.font.bold = True
    run.font.size = Pt(11)

    for opcion in pregunta.get("opciones", []):
        op_p = doc.add_paragraph(f"      {opcion}", style="List Bullet")
        op_p.runs[0].font.size = Pt(10)

    doc.add_paragraph()


def _formatear_pregunta_vf(doc: Document, pregunta: dict, num: int) -> None:
    p = doc.add_paragraph()
    run = p.add_run(f"{num}. {pregunta['enunciado']}")
    run.font.bold = True
    run.font.size = Pt(11)

    opciones_p = doc.add_paragraph("      ( ) Verdadero      ( ) Falso")
    opciones_p.runs[0].font.size = Pt(10)
    doc.add_paragraph()


def _formatear_pregunta_desarrollo(doc: Document, pregunta: dict, num: int) -> None:
    p = doc.add_paragraph()
    run = p.add_run(f"{num}. {pregunta['enunciado']}")
    run.font.bold = True
    run.font.size = Pt(11)

    # Líneas para responder
    for _ in range(6):
        linea = doc.add_paragraph("_" * 80)
        linea.runs[0].font.size = Pt(10)
        linea.runs[0].font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)

    doc.add_paragraph()


def _formatear_pregunta_completar(doc: Document, pregunta: dict, num: int) -> None:
    p = doc.add_paragraph()
    run = p.add_run(f"{num}. {pregunta['enunciado']}")
    run.font.bold = True
    run.font.size = Pt(11)
    doc.add_paragraph()


def _formatear_pregunta_relacionar(doc: Document, pregunta: dict, num: int) -> None:
    p = doc.add_paragraph()
    run = p.add_run(f"{num}. {pregunta.get('enunciado', 'Relacioná cada elemento de la columna A con la columna B:')}")
    run.font.bold = True
    run.font.size = Pt(11)

    col_a = pregunta.get("columna_a", [])
    col_b = pregunta.get("columna_b", [])
    max_len = max(len(col_a), len(col_b))

    table = doc.add_table(rows=max_len + 1, cols=2)
    table.style = "Table Grid"
    table.cell(0, 0).text = "Columna A"
    table.cell(0, 1).text = "Columna B"
    for cell in table.rows[0].cells:
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
            run.font.size = Pt(10)

    for i in range(max_len):
        if i < len(col_a):
            table.cell(i + 1, 0).text = f"{i + 1}. {col_a[i]}"
        if i < len(col_b):
            letra = chr(65 + i)
            table.cell(i + 1, 1).text = f"{letra}. {col_b[i]}"

    doc.add_paragraph()


FORMATTERS = {
    "opcion_multiple": _formatear_pregunta_opcion_multiple,
    "verdadero_falso": _formatear_pregunta_vf,
    "desarrollo": _formatear_pregunta_desarrollo,
    "completar": _formatear_pregunta_completar,
    "relacionar": _formatear_pregunta_relacionar,
}


def _agregar_secciones(doc: Document, secciones: list) -> None:
    num_global = 1
    for seccion in secciones:
        # Título de sección
        sec_p = doc.add_paragraph(seccion.get("nombre", ""))
        sec_p.runs[0].font.bold = True
        sec_p.runs[0].font.size = Pt(12)
        sec_p.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

        if seccion.get("instruccion"):
            inst_p = doc.add_paragraph(seccion["instruccion"])
            inst_p.runs[0].font.italic = True
            inst_p.runs[0].font.size = Pt(10)

        if seccion.get("puntaje_seccion"):
            pts_p = doc.add_paragraph(f"Puntaje de la sección: {seccion['puntaje_seccion']} puntos")
            pts_p.runs[0].font.size = Pt(10)

        doc.add_paragraph()

        for pregunta in seccion.get("preguntas", []):
            tipo = pregunta.get("tipo", "desarrollo")
            formatter = FORMATTERS.get(tipo, _formatear_pregunta_desarrollo)
            formatter(doc, pregunta, num_global)
            num_global += 1


def _agregar_clave_correccion(doc: Document, secciones: list) -> None:
    """Agrega la clave de corrección en una página separada."""
    doc.add_page_break()

    titulo_p = doc.add_paragraph("CLAVE DE CORRECCIÓN — USO EXCLUSIVO DEL DOCENTE")
    titulo_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    titulo_p.runs[0].font.bold = True
    titulo_p.runs[0].font.size = Pt(13)
    titulo_p.runs[0].font.color.rgb = RGBColor(0x8B, 0x00, 0x00)

    _agregar_linea_horizontal(doc)
    doc.add_paragraph()

    num_global = 1
    for seccion in secciones:
        sec_p = doc.add_paragraph(seccion.get("nombre", ""))
        sec_p.runs[0].font.bold = True
        sec_p.runs[0].font.size = Pt(11)

        for pregunta in seccion.get("preguntas", []):
            tipo = pregunta.get("tipo", "")
            respuesta = pregunta.get("respuesta_correcta", "")
            justificacion = pregunta.get("justificacion", "")
            puntaje = pregunta.get("puntaje", "")

            texto = f"{num_global}. "
            if tipo == "opcion_multiple":
                texto += f"Respuesta correcta: {respuesta}"
            elif tipo == "verdadero_falso":
                texto += f"Respuesta: {respuesta}"
            elif tipo == "completar":
                texto += f"Completa con: {respuesta}"
            elif tipo == "relacionar":
                if isinstance(respuesta, dict):
                    pares = ", ".join(f"{k} → {v}" for k, v in respuesta.items())
                    texto += f"Relaciones: {pares}"
                else:
                    texto += f"Respuesta: {respuesta}"
            else:
                texto += f"Criterios: {respuesta}"

            if puntaje:
                texto += f"  [{puntaje} pts]"

            p = doc.add_paragraph(texto)
            p.runs[0].font.size = Pt(10)

            if justificacion:
                just_p = doc.add_paragraph(f"   Justificación: {justificacion}")
                just_p.runs[0].font.size = Pt(9)
                just_p.runs[0].font.italic = True

            num_global += 1

        doc.add_paragraph()


class DOCXExporter:
    def crear_examen(
        self,
        data: dict,
        incluir_clave: bool = True,
    ) -> bytes:
        """
        Genera un .docx con el examen formateado para imprimir.
        Si incluir_clave=True, agrega la clave en una página aparte.
        """
        doc = Document()
        _configurar_pagina(doc)

        _agregar_encabezado(
            doc,
            encabezado=data.get("encabezado"),
            titulo=data.get("titulo", "Examen"),
            materia=data.get("materia", ""),
        )

        if data.get("instrucciones_generales"):
            inst_p = doc.add_paragraph(f"Instrucciones: {data['instrucciones_generales']}")
            inst_p.runs[0].font.italic = True
            inst_p.runs[0].font.size = Pt(10)
            doc.add_paragraph()

        secciones = data.get("secciones", [])
        if not secciones and data.get("preguntas"):
            # Compatibilidad con formato plano (evaluacion simple)
            secciones = [{"nombre": "", "instruccion": "", "preguntas": data["preguntas"]}]

        _agregar_secciones(doc, secciones)

        if data.get("puntaje_total"):
            pts_p = doc.add_paragraph(f"Puntaje total: {data['puntaje_total']} puntos")
            pts_p.runs[0].font.bold = True
            pts_p.runs[0].font.size = Pt(11)

        if incluir_clave:
            _agregar_clave_correccion(doc, secciones)

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    def crear_cuestionario(
        self,
        data: dict,
        incluir_clave: bool = False,
    ) -> bytes:
        """
        Similar a crear_examen pero sin puntajes ni encabezado formal.
        Más informal, para uso en clase o como repaso.
        """
        doc = Document()
        _configurar_pagina(doc)

        titulo_p = doc.add_paragraph(data.get("titulo", "Cuestionario"))
        titulo_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        titulo_p.runs[0].font.bold = True
        titulo_p.runs[0].font.size = Pt(14)
        titulo_p.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

        if data.get("instrucciones_generales"):
            inst_p = doc.add_paragraph(data["instrucciones_generales"])
            inst_p.runs[0].font.italic = True
            inst_p.runs[0].font.size = Pt(10)

        doc.add_paragraph()

        secciones = data.get("secciones", [])
        if not secciones and data.get("preguntas"):
            secciones = [{"nombre": "", "instruccion": "", "preguntas": data["preguntas"]}]

        _agregar_secciones(doc, secciones)

        if incluir_clave:
            _agregar_clave_correccion(doc, secciones)

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()


    def crear_texto_adaptado(self, data: dict) -> bytes:
        """
        Genera un .docx con el texto adaptado formateado y editable.
        Incluye vocabulario clave y actividades sugeridas si el LLM los generó.
        """
        doc = Document()
        _configurar_pagina(doc)

        titulo = data.get("titulo", "Texto Adaptado")
        nivel = data.get("nivel_destino", "")

        titulo_p = doc.add_paragraph(titulo)
        titulo_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        titulo_p.runs[0].font.bold = True
        titulo_p.runs[0].font.size = Pt(16)
        titulo_p.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

        if nivel:
            nivel_p = doc.add_paragraph(f"Nivel educativo: {nivel}")
            nivel_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            nivel_p.runs[0].font.size = Pt(11)
            nivel_p.runs[0].font.color.rgb = RGBColor(0x6B, 0x72, 0x80)

        doc.add_paragraph()
        _agregar_linea_horizontal(doc)
        doc.add_paragraph()

        # Texto principal
        texto = data.get("texto_adaptado", data.get("texto", ""))
        for parrafo in str(texto).split("\n\n"):
            parrafo = parrafo.strip()
            if parrafo:
                p = doc.add_paragraph(parrafo)
                p.runs[0].font.size = Pt(12)

        # Vocabulario clave
        vocabulario = data.get("vocabulario_clave", [])
        if vocabulario:
            doc.add_paragraph()
            _agregar_linea_horizontal(doc)
            doc.add_paragraph()
            vocab_h = doc.add_paragraph("Vocabulario clave")
            vocab_h.runs[0].font.bold = True
            vocab_h.runs[0].font.size = Pt(12)
            vocab_h.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
            for term in vocabulario:
                if isinstance(term, dict):
                    texto_term = f"• {term.get('termino', '')}: {term.get('definicion', '')}"
                else:
                    texto_term = f"• {term}"
                p = doc.add_paragraph(texto_term)
                p.runs[0].font.size = Pt(11)

        # Actividades sugeridas
        actividades = data.get("actividades_sugeridas", [])
        if actividades:
            doc.add_paragraph()
            act_h = doc.add_paragraph("Actividades sugeridas")
            act_h.runs[0].font.bold = True
            act_h.runs[0].font.size = Pt(12)
            act_h.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
            for i, act in enumerate(actividades, 1):
                p = doc.add_paragraph(f"{i}. {act}")
                p.runs[0].font.size = Pt(11)

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()


docx_exporter = DOCXExporter()
