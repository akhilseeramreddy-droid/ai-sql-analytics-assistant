import logging

from .config import settings

log = logging.getLogger("llm")

class LLMError(Exception):
    pass

def _models():
    if settings.google_api_key:
        from langchain_google_genai import ChatGoogleGenerativeAI
        yield ChatGoogleGenerativeAI(model=settings.gemini_model, google_api_key=settings.google_api_key, timeout=60, max_retries=1)
    if settings.groq_api_key:
        from langchain_groq import ChatGroq
        yield ChatGroq(model=settings.groq_model, api_key=settings.groq_api_key, timeout=60, max_retries=1)

def complete(system: str, user: str) -> str:
    """Try each configured provider in order."""
    for model in _models():
        try:
            return str(model.invoke([("system", system), ("human", user)]).text)
        except Exception as exc:  # noqa: BLE001 - any provider failure triggers fallback
            log.warning("provider %s failed: %s", type(model).__name__, type(exc).__name__)
    raise LLMError("No LLM provider responded. Check API keys and quota.")
