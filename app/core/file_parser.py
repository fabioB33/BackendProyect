import fitz  # PyMuPDF
from docx import Document as DocxDocument
import pytesseract
from PIL import Image
import io


class FileParser:
    def extraer_texto(self, file_bytes: bytes, tipo: str) -> str:
        tipo_lower = tipo.lower().lstrip(".")
        if tipo_lower == "pdf":
            return self._parse_pdf(file_bytes)
        elif tipo_lower in ("docx", "doc"):
            return self._parse_docx(file_bytes)
        elif tipo_lower in ("png", "jpg", "jpeg", "webp"):
            return self._parse_imagen(file_bytes)
        elif tipo_lower == "txt":
            return file_bytes.decode("utf-8", errors="ignore")
        else:
            raise ValueError(f"Tipo no soportado: {tipo}")

    def _parse_pdf(self, data: bytes) -> str:
        doc = fitz.open(stream=data, filetype="pdf")
        texto = ""
        for page in doc:
            page_text = page.get_text()
            if len(page_text.strip()) < 50:
                pix = page.get_pixmap(dpi=300)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                page_text = pytesseract.image_to_string(img, lang="spa")
            texto += page_text + "\n\n"
        doc.close()
        return texto.strip()

    def _parse_docx(self, data: bytes) -> str:
        doc = DocxDocument(io.BytesIO(data))
        return "\n\n".join([p.text for p in doc.paragraphs if p.text.strip()])

    def _parse_imagen(self, data: bytes) -> str:
        img = Image.open(io.BytesIO(data))
        return pytesseract.image_to_string(img, lang="spa")


file_parser = FileParser()
