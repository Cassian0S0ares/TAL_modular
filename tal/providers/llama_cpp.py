"""Local llama.cpp adapter; Qwen-specific flags never leak to cloud adapters."""
from .openai_compatible import OpenAICompatibleProvider


class LocalLLM(OpenAICompatibleProvider):
    def __init__(self):
        super().__init__(default_url='http://127.0.0.1:8080/v1',
                         default_model='tal-base', require_remote_key=False)

    def extra_fields(self, *, tools=None):
        if tools is not None:
            return {'chat_template_kwargs': {'enable_thinking': False}}
        return {}

    def complete(self, messages):
        messages = [dict(message) for message in messages]
        if messages and isinstance(messages[-1].get('content'), str):
            messages[-1]['content'] += '\n/no_think'
        return super().complete(messages)
