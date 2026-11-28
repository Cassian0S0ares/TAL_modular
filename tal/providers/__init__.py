"""Provider registry; the core does not select models or HTTP endpoints."""
import os

from .base import LLMError, LLMProvider
from .llama_cpp import LocalLLM
from .openai_compatible import OpenAICompatibleProvider


def create_provider():
    name = os.getenv('LLM_PROVIDER', 'llama_cpp').strip().lower()
    if name in ('llama_cpp', 'local'):
        return LocalLLM()
    if name == 'openai_compatible':
        return OpenAICompatibleProvider()
    raise ValueError('LLM_PROVIDER inválido. Use llama_cpp ou openai_compatible.')
