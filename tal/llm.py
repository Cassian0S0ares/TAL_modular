"""Backward-compatible imports. New code uses tal.providers."""
import requests  # retained for existing integrations mocking the transport
from .providers import LLMError, LLMProvider, LocalLLM, create_provider

__all__ = ['LLMError', 'LLMProvider', 'LocalLLM', 'create_provider']
