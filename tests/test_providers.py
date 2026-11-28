import unittest
from unittest.mock import patch, Mock

import requests
from tal.providers import create_provider, LLMError
from tal.providers.llama_cpp import LocalLLM
from tal.providers.openai_compatible import OpenAICompatibleProvider


class TestProviders(unittest.TestCase):
    def setUp(self):
        env = patch.dict('os.environ', {}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def remote(self, **kwargs):
        return patch.dict('os.environ', dict(
            LLM_PROVIDER='openai_compatible',
            LLM_BASE_URL='https://example.invalid/v1',
            LLM_MODEL='example-model',
            LLM_API_KEY='test-only-secret', **kwargs))

    def test_default_local(self):
        self.assertIsInstance(create_provider(), LocalLLM)

    def test_unknown_provider(self):
        with patch.dict('os.environ', {'LLM_PROVIDER': 'unknown'}):
            with self.assertRaises(ValueError):
                create_provider()

    @patch('tal.providers.openai_compatible.requests.request')
    def test_cloud_headers_and_tools(self, request):
        request.return_value.status_code = 200
        request.return_value.json.return_value = {'choices': []}
        with self.remote():
            provider = create_provider()
            self.assertIsInstance(provider, OpenAICompatibleProvider)
            provider.chat([{'role': 'user', 'content': 'teste'}], tools=[], tool_choice='auto')
        sent = request.call_args.kwargs
        self.assertEqual(sent['headers']['Authorization'], 'Bearer test-only-secret')
        self.assertEqual(sent['json']['tool_choice'], 'auto')
        self.assertNotIn('chat_template_kwargs', sent['json'])
        self.assertFalse(sent['allow_redirects'])

    @patch('tal.providers.openai_compatible.requests.request')
    def test_cloud_complete_no_local_marker(self, request):
        request.return_value.status_code = 200
        request.return_value.json.return_value = {
            'choices': [{'message': {'content': 'Olá'}, 'finish_reason': 'stop'}]}
        with self.remote(LLM_TOKEN_FIELD='max_completion_tokens', LLM_TEMPERATURE=''):
            self.assertEqual(create_provider().complete([{'role': 'user', 'content': 'Teste'}]),
                             ('Olá', 'stop'))
        payload = request.call_args.kwargs['json']
        self.assertEqual(payload['messages'][-1]['content'], 'Teste')
        self.assertIn('max_completion_tokens', payload)
        self.assertNotIn('max_tokens', payload)
        self.assertNotIn('temperature', payload)

    def test_missing_remote_key(self):
        with self.remote():
            with patch.dict('os.environ', {'LLM_API_KEY': ''}):
                with self.assertRaisesRegex(ValueError, 'LLM_API_KEY'):
                    create_provider()

    def test_remote_http_rejected_with_key(self):
        with self.remote():
            with patch.dict('os.environ', {'LLM_BASE_URL': 'http://example.invalid/v1'}):
                with self.assertRaisesRegex(ValueError, 'HTTPS'):
                    create_provider()

    @patch('tal.providers.openai_compatible.requests.request')
    def test_http_error_redacted(self, request):
        response = request.return_value
        response.status_code = 401
        response.raise_for_status.side_effect = requests.HTTPError('test-only-secret', response=response)
        with self.remote():
            with self.assertRaises(LLMError) as ctx:
                create_provider().doctor()
        self.assertIn('401', str(ctx.exception))
        self.assertNotIn('test-only-secret', str(ctx.exception))

    @patch('tal.providers.openai_compatible.requests.request')
    def test_local_flags_preserved(self, request):
        request.return_value.status_code = 200
        request.return_value.json.return_value = {'choices': []}
        create_provider().chat([], tools=[], tool_choice='auto')
        sent = request.call_args.kwargs
        self.assertEqual(sent['json']['chat_template_kwargs'], {'enable_thinking': False})
        self.assertNotIn('Authorization', sent['headers'])
