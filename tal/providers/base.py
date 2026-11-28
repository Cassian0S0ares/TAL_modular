"""Provider contract: transport-independent chat, with canonical tool messages."""
from abc import ABC, abstractmethod


class LLMError(RuntimeError):
    """Provider error safe to display in the CLI."""


class LLMProvider(ABC):
    @abstractmethod
    def doctor(self):
        """Check connectivity and return the configured model identifier."""

    @abstractmethod
    def chat(self, messages, *, tools=None, tool_choice=None):
        """Return canonical choices/message/tool_calls; adapters normalize wire formats."""

    def complete(self, messages):
        try:
            choice = self.chat(messages)['choices'][0]
            answer = choice['message']['content']
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError('Resposta vazia.')
            return answer.strip(), choice.get('finish_reason')
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError('Resposta textual inválida ou vazia.') from exc
