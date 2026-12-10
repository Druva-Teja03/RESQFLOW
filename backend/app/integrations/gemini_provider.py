import json
from typing import Any, Dict

from app.core.config import settings
from app.core.logging import logger


async def generate_structured_summary(
    prompt: str,
    fallback_data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Optional Gemini LLM adapter using google-genai SDK.
    Reads GEMINI_API_KEY and GEMINI_MODEL from environment configuration.
    If unconfigured or unavailable, returns deterministic fallback with clear labeling.
    """
    if not settings.gemini_configured:
        return {
            "provider": "RULE_BASED",
            "model": None,
            "data": fallback_data,
        }

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=1024,
            ),
        )
        text = response.text or ""
        parsed = json.loads(text)
        return {
            "provider": "GEMINI",
            "model": settings.GEMINI_MODEL,
            "data": parsed,
        }
    except Exception as exc:
        logger.warning(f"Gemini provider unavailable, using deterministic fallback: {exc}")
        return {
            "provider": "RULE_BASED",
            "model": None,
            "data": fallback_data,
            "fallback_reason": "Gemini API unavailable or quota exceeded; deterministic rule engine used.",
        }
