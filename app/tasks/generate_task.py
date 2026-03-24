import uuid
import logging
from datetime import datetime

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="app.tasks.generate_task.extraer_texto_archivo")
def extraer_texto_archivo(self, file_id: str):
    """Extract text from an uploaded file and update the DB record."""
    from app.db.session import SessionLocal
    from app.models.file import File
    from app.core.file_parser import file_parser
    from app.core.storage import storage

    db = SessionLocal()
    try:
        db_file = db.query(File).filter(File.id == uuid.UUID(file_id)).first()
        if not db_file:
            logger.error(f"Archivo no encontrado: {file_id}")
            return

        db_file.estado_extraccion = "procesando"
        db.commit()

        # Download file bytes
        file_bytes = storage().download_file(db_file.storage_path)

        # Extract text
        texto = file_parser.extraer_texto(file_bytes, db_file.tipo)

        db_file.texto_extraido = texto
        db_file.estado_extraccion = "completado"
        db.commit()
        logger.info(f"Extracción completada para archivo {file_id}: {len(texto)} chars")

    except Exception as e:
        logger.error(f"Error extrayendo texto del archivo {file_id}: {e}")
        try:
            db_file.estado_extraccion = "error"
            db.commit()
        except Exception:
            pass
    finally:
        db.close()


@celery_app.task(
    bind=True,
    name="app.tasks.generate_task.generar_contenido",
    time_limit=360,        # kill hard a los 6 min
    soft_time_limit=300,   # señal suave a los 5 min para cierre graceful
)
def generar_contenido(self, generation_id: str):
    """Full pipeline: fetch files, build prompt, call LLM, export file, update DB."""
    from app.db.session import SessionLocal
    from app.models.generation import Generation
    from app.models.file import File
    from app.core.chunker import chunker
    from app.core.prompt_builder import prompt_builder
    from app.core.llm_client import llm_client
    from app.core.export_pptx import pptx_exporter
    from app.core.export_pdf import pdf_exporter
    from app.core.export_docx import docx_exporter
    from app.core.storage import storage

    db = SessionLocal()
    gen = None
    try:
        gen = db.query(Generation).filter(
            Generation.id == uuid.UUID(generation_id)
        ).first()
        if not gen:
            logger.error(f"Generación no encontrada: {generation_id}")
            return

        gen.estado = "procesando"
        db.commit()

        # Collect text from source files
        textos = []
        for file_id_str in gen.archivos_fuente:
            try:
                db_file = db.query(File).filter(
                    File.id == uuid.UUID(file_id_str)
                ).first()
                if db_file and db_file.texto_extraido:
                    textos.append(db_file.texto_extraido)
            except Exception as e:
                logger.warning(f"No se pudo obtener texto del archivo {file_id_str}: {e}")

        # Get relevant context
        contexto = chunker.extraer_relevante(textos, gen.tema)

        # Build prompts based on type
        config = gen.config_json or {}

        if gen.tipo == "presentacion":
            system_prompt, user_prompt = prompt_builder.presentacion(
                materia=gen.materia,
                tema=gen.tema,
                nivel=gen.nivel,
                cantidad_slides=config.get("cantidad_slides", 10),
                contexto_bibliografico=contexto,
                instrucciones_extra=config.get("instrucciones_extra", ""),
                incluir_actividad=config.get("incluir_actividad_final", True),
            )
        elif gen.tipo == "actividad":
            system_prompt, user_prompt = prompt_builder.actividad(
                materia=gen.materia,
                tema=gen.tema,
                nivel=gen.nivel,
                tipo_actividad=config.get("tipo_actividad", "Trabajo práctico"),
                cantidad_ejercicios=config.get("cantidad_ejercicios", 5),
                modalidad=config.get("modalidad", "individual"),
                contexto_bibliografico=contexto,
                instrucciones_extra=config.get("instrucciones_extra", ""),
            )
        elif gen.tipo == "evaluacion":
            system_prompt, user_prompt = prompt_builder.evaluacion(
                materia=gen.materia,
                tema=gen.tema,
                nivel=gen.nivel,
                cantidad_preguntas=config.get("cantidad_preguntas", 10),
                tipos_preguntas=config.get("tipos_preguntas", ["opcion_multiple"]),
                contexto_bibliografico=contexto,
                instrucciones_extra=config.get("instrucciones_extra", ""),
            )
        elif gen.tipo == "texto_adaptado":
            system_prompt, user_prompt = prompt_builder.adaptar_texto(
                texto_original=config.get("texto_original", ""),
                nivel_destino=config.get("nivel_destino", gen.nivel),
                instrucciones_extra=config.get("instrucciones_extra", ""),
            )
        elif gen.tipo == "cuestionario":
            from app.core.templates import TEMPLATES
            plantilla = TEMPLATES.get(gen.plantilla_id) if gen.plantilla_id else None
            system_prompt, user_prompt = prompt_builder.cuestionario(
                materia=gen.materia,
                tema=gen.tema,
                nivel=gen.nivel,
                dificultad=gen.dificultad or "medio",
                cantidad_preguntas=config.get("cantidad_preguntas", 10),
                tipos_pregunta=config.get("tipos_pregunta", ["opcion_multiple"]),
                contexto_bibliografico=contexto,
                instrucciones_extra=config.get("instrucciones_extra", ""),
                incluir_clave=config.get("incluir_clave", False),
                plantilla=plantilla,
                encabezado=config.get("encabezado"),
                tiempo_estimado=config.get("tiempo_estimado"),
            )
        elif gen.tipo == "examen":
            from app.core.templates import TEMPLATES
            plantilla = TEMPLATES.get(gen.plantilla_id) if gen.plantilla_id else None
            system_prompt, user_prompt = prompt_builder.examen(
                materia=gen.materia,
                tema=gen.tema,
                nivel=gen.nivel,
                dificultad=gen.dificultad or "medio",
                cantidad_preguntas=config.get("cantidad_preguntas", 10),
                tipos_pregunta=config.get("tipos_pregunta", ["opcion_multiple"]),
                contexto_bibliografico=contexto,
                instrucciones_extra=config.get("instrucciones_extra", ""),
                incluir_clave=config.get("incluir_clave", True),
                plantilla=plantilla,
                encabezado=config.get("encabezado"),
                tiempo_estimado=config.get("tiempo_estimado"),
            )
        else:
            raise ValueError(f"Tipo de generación no soportado: {gen.tipo}")

        # Call LLM
        resultado = llm_client.generar(system_prompt, user_prompt, max_tokens=4096)

        # Generate output file
        output_bytes: bytes
        extension: str
        content_type: str

        if gen.tipo == "presentacion":
            output_bytes = pptx_exporter.crear(resultado, gen.tema)
            extension = "pptx"
            content_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        elif gen.tipo == "actividad":
            output_bytes = pdf_exporter.crear_actividad(resultado, gen.tema)
            extension = "pdf"
            content_type = "application/pdf"
        elif gen.tipo == "evaluacion":
            output_bytes = pdf_exporter.crear_evaluacion(resultado, gen.tema)
            extension = "pdf"
            content_type = "application/pdf"
        elif gen.tipo == "texto_adaptado":
            output_bytes = docx_exporter.crear_texto_adaptado(resultado)
            extension = "docx"
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif gen.tipo == "cuestionario":
            incluir_clave = config.get("incluir_clave", False)
            output_bytes = docx_exporter.crear_cuestionario(resultado, incluir_clave=incluir_clave)
            extension = "docx"
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif gen.tipo == "examen":
            incluir_clave = config.get("incluir_clave", True)
            output_bytes = docx_exporter.crear_examen(resultado, incluir_clave=incluir_clave)
            extension = "docx"
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        else:
            raise ValueError(f"Tipo de exportación no soportado: {gen.tipo}")

        # Upload output file to storage
        output_path = f"users/{gen.user_id}/outputs/{generation_id}.{extension}"
        storage().upload_file(output_bytes, output_path, content_type)

        # Update generation record
        gen.resultado_json = resultado
        gen.archivo_output_path = output_path
        gen.estado = "completado"
        gen.updated_at = datetime.utcnow()
        db.commit()

        logger.info(f"Generación {generation_id} completada exitosamente ({gen.tipo})")

    except Exception as e:
        from celery.exceptions import SoftTimeLimitExceeded
        if isinstance(e, SoftTimeLimitExceeded):
            logger.error(f"Timeout en generación {generation_id}: superó 5 min")
            error_msg = "La generación tardó demasiado. Intentá con menos contenido o sin archivos adjuntos."
        else:
            logger.error(f"Error en generación {generation_id}: {e}", exc_info=True)
            error_msg = str(e)
        if gen is not None:
            try:
                gen.estado = "error"
                gen.error_mensaje = error_msg
                gen.updated_at = datetime.utcnow()
                db.commit()
            except Exception as commit_err:
                logger.error(f"Error al guardar estado de error: {commit_err}")
    finally:
        db.close()
