import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from tal.personality import load_identity, load_examples, retrieve_examples, build_system_prompt
from tal.coach import ask


class TestPersonality(unittest.TestCase):
    def test_identity(self):
        profile = load_identity()
        self.assertEqual(profile['name'], 'TAL')
        self.assertEqual(profile['language'], 'pt-BR')

    def test_seed_dataset(self):
        rows = load_examples()
        self.assertEqual(len(rows), 18)
        self.assertEqual(len({row['id'] for row in rows}), len(rows))

    def test_invalid_dataset_duplicate(self):
        row = {'id': 'duplicate', 'tags': ['mate'], 'input': 'a', 'output': 'b'}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'examples.jsonl'
            path.write_text((json.dumps(row) + '\n') * 2, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'linha 2'):
                load_examples(path)

    def test_retrieval_accent_and_relevance(self):
        rows = retrieve_examples('Sacrificio e material', load_examples())
        self.assertEqual(rows[0]['id'], 'p03')

    def test_unrelated_query_no_examples(self):
        self.assertEqual(retrieve_examples('xyzzy', load_examples()), [])

    def test_limit_and_order(self):
        rows = load_examples()
        self.assertEqual(retrieve_examples('erro', rows, limit=0), [])
        self.assertEqual(retrieve_examples('erro', rows), retrieve_examples('erro', list(reversed(rows))))
        with self.assertRaises(ValueError):
            retrieve_examples('erro', rows, limit=4)

    def test_prompt_preserves_rules(self):
        prompt = build_system_prompt('REGRA TÉCNICA', 'xeque mate')
        self.assertTrue(prompt.startswith('REGRA TÉCNICA'))
        self.assertIn('IDENTIDADE PERMANENTE DO TAL', prompt)
        self.assertIn('não são fatos da posição atual', prompt)
        self.assertIn('Não basta dar xeque', prompt)

    def test_coach_uses_identity(self):
        client = Mock()
        client.complete.return_value = ('ok', 'stop')
        ask(client, {'headers': {}, 'moves': []}, 'Perdi outra vez')
        messages = client.complete.call_args.args[0]
        self.assertIn('IDENTIDADE PERMANENTE DO TAL', messages[0]['content'])
        self.assertIn('Pergunta: Perdi outra vez', messages[1]['content'])

    def test_weak_match_filtered(self):
        rows = retrieve_examples('Perdi de novo', load_examples())
        self.assertEqual([row['id'] for row in rows], ['p01'])

    def test_critical_and_fair_example(self):
        prompt = build_system_prompt('REGRA TÉCNICA', 'Ganhei, então joguei bem?')
        self.assertIn('não desmereça vitórias', prompt)
        self.assertIn('reconheça isso', prompt)
