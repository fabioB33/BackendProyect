import anthropic
import json
import logging
import re
from app.config import settings

logger = logging.getLogger(__name__)


def _extract_json(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group())
        raise ValueError("No se encontró JSON válido en la respuesta del LLM")


class LLMClient:
    def __init__(self):
        self.max_retries = 3
        self._anthropic = None
        self._gemini = None

        if settings.ANTHROPIC_API_KEY:
            self._anthropic = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        if settings.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self._gemini = genai.GenerativeModel("gemini-1.5-pro")
            except ImportError:
                logger.warning("google-generativeai no instalado, Gemini no disponible")

        if not self._anthropic and not self._gemini:
            raise RuntimeError("Se necesita al menos ANTHROPIC_API_KEY o GEMINI_API_KEY")

        # Orden de proveedores según config
        primary = settings.LLM_PROVIDER
        if primary == "gemini":
            self._providers = [p for p in ["gemini", "anthropic"] if getattr(self, f"_{p}")]
        else:
            self._providers = [p for p in ["anthropic", "gemini"] if getattr(self, f"_{p}")]

    def _generar_anthropic(self, system_prompt: str, user_prompt: str, max_tokens: int) -> dict:
        message = self._anthropic.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return _extract_json(message.content[0].text)

    def _generar_gemini(self, system_prompt: str, user_prompt: str, max_tokens: int) -> dict:
        prompt = f"{system_prompt}\n\n{user_prompt}"
        response = self._gemini.generate_content(
            prompt,
            generation_config={"max_output_tokens": max_tokens},
        )
        return _extract_json(response.text)

    def generar(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> dict:
        errors = []
        for provider in self._providers:
            for attempt in range(self.max_retries):
                try:
                    if provider == "anthropic":
                        result = self._generar_anthropic(system_prompt, user_prompt, max_tokens)
                    else:
                        result = self._generar_gemini(system_prompt, user_prompt, max_tokens)
                    if attempt > 0 or provider != self._providers[0]:
                        logger.info(f"LLM respondió con proveedor={provider} intento={attempt+1}")
                    return result
                except (json.JSONDecodeError, ValueError) as e:
                    errors.append(f"{provider}[{attempt}]: {e}")
                    continue
                except Exception as e:
                    errors.append(f"{provider}[{attempt}]: {e}")
                    if attempt == self.max_retries - 1:
                        logger.warning(f"Proveedor {provider} falló, probando fallback. Error: {e}")
                    break  # pasa al siguiente proveedor

        raise ValueError(f"Todos los proveedores LLM fallaron: {errors}")


llm_client = LLMClient()
