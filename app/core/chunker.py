from typing import List


class TextChunker:
    def extraer_relevante(
        self, textos_completos: List[str], tema: str, max_tokens: int = 8000
    ) -> str:
        """
        Joins all texts, then trims to fit within max_tokens (approx 4 chars/token).
        Simple strategy: take first N chars. Future: semantic chunking.
        """
        combined = "\n\n---\n\n".join(t for t in textos_completos if t and t.strip())
        max_chars = max_tokens * 4
        if len(combined) <= max_chars:
            return combined
        # Trim and add notice
        return combined[:max_chars] + (
            f"\n\n[Texto recortado por límite de contexto. "
            f"Total original: {len(combined)} caracteres]"
        )


chunker = TextChunker()
