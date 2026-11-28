"""Adapter for the OpenAI-compatible Chat Completions protocol."""
import os
from urllib.parse import urlsplit

import requests

from ..settings import positive_int
from .base import LLMError, LLMProvider


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, *, default_url='', default_model='', require_remote_key=True):
        self.url = os.getenv('LLM_BASE_URL', default_url).strip().rstrip('/')
        self.model = os.getenv('LLM_MODEL', default_model).strip()
        self._api_key = os.getenv('LLM_API_KEY', '').strip()
        self.timeout = positive_int('LLM_TIMEOUT', 180)
        self.max_tokens = positive_int('LLM_MAX_TOKENS', 256)
        raw_temperature = os.getenv('LLM_TEMPERATURE', '0.3').strip()
        self.temperature = float(raw_temperature) if raw_temperature else None
        self.token_field = os.getenv('LLM_TOKEN_FIELD', 'max_tokens').strip()
        parts = urlsplit(self.url)
        if (parts.scheme not in ('http', 'https') or not parts.hostname
                or parts.username is not None or parts.password is not None
                or parts.query or parts.fragment):
            raise ValueError('LLM_BASE_URL deve ser uma URL HTTP(S) válida sem credenciais ou query.')
        if not self.model:
            raise ValueError('Defina LLM_MODEL.')
        local = parts.hostname in ('localhost', '127.0.0.1', '::1')
        if self._api_key and parts.scheme != 'https' and not local:
            raise ValueError('Use HTTPS para enviar uma chave a um servidor remoto.')
        if require_remote_key and not local and not self._api_key:
            raise ValueError('Defina LLM_API_KEY para o provedor remoto.')
        if self.temperature is not None and not 0 <= self.temperature <= 2:
            raise ValueError('LLM_TEMPERATURE deve estar entre 0 e 2 ou ficar vazia.')
        if self.token_field not in ('max_tokens', 'max_completion_tokens'):
            raise ValueError('LLM_TOKEN_FIELD inválido.')

    def request(self, method, path, **kwargs):
        headers = {'Accept': 'application/json'}
        if self._api_key:
            headers['Authorization'] = 'Bearer ' + self._api_key
        try:
            response = requests.request(method, self.url + path, headers=headers,
                                        timeout=(5, self.timeout), allow_redirects=False, **kwargs)
            if 300 <= response.status_code < 400:
                raise LLMError('O endpoint redirecionou a requisição; confira LLM_BASE_URL.')
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError('Resposta não é um objeto.')
            return data
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else 'desconhecido'
            raise LLMError(f'API LLM retornou HTTP {status}. Confira chave, modelo e endpoint.') from None
        except requests.RequestException:
            raise LLMError('Falha de conexão com a API LLM; confira rede, URL e timeout.') from None
        except ValueError:
            raise LLMError('Resposta JSON inválida da API LLM.') from None

    def doctor(self):
        data = self.request('GET', '/models')
        models = data.get('data', [])
        if not isinstance(models, list) or not any(
                isinstance(m, dict) and m.get('id') == self.model for m in models):
            raise LLMError('Modelo configurado não encontrado em /models. Confira LLM_MODEL.')
        return self.model

    def extra_fields(self, *, tools=None):
        return {}

    def chat(self, messages, *, tools=None, tool_choice=None):
        payload = {'model': self.model, 'messages': messages, self.token_field: self.max_tokens,
                   'stream': False}
        if self.temperature is not None:
            payload['temperature'] = self.temperature
        if tools is not None:
            payload['tools'] = tools
            if tool_choice is not None:
                payload['tool_choice'] = tool_choice
        elif tool_choice is not None:
            raise ValueError('tool_choice requer tools.')
        payload.update(self.extra_fields(tools=tools))
        return self.request('POST', '/chat/completions', json=payload)
