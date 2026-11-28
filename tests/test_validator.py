import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock

import chess

from tal.validator import evidence_for, protocol, validate, verified_answer, ValidationError
from tal.coach import show_answer


def demo():
    b = chess.Board()
    for san in ('f3', 'e5', 'g4'):
        b.push_san(san)
    a = b.copy()
    a.push_san('Qh4#')
    row = {'color': 'black', 'move_number': 2, 'played_san': 'Qh4#',
           'best_san': 'Qh4#', 'fen_before': b.fen(), 'fen_after': a.fen(),
           'classification': 'melhor'}
    report = {'moves': [row]}
    return report, row


class TestValidator(unittest.TestCase):
    def setUp(self):
        self.report, self.row = demo()
        self.e = evidence_for(self.report, self.row)
        self.data = {'claims': {k: self.e.values[k] for k in self.e.required},
                     'lesson': 'defesas'}

    def raw(self):
        return json.dumps(self.data)

    def test_valid_claims(self):
        text, accepted = verified_answer(self.raw(), 'stop', self.e)
        self.assertTrue(accepted)
        self.assertIn('30 lances legais', text)
        self.assertIn('Qh4#', text)
        self.assertIn('0 respostas legais', text)
        self.assertIn('diagonal', text)

    def test_wrong_legal_count(self):
        self.data['claims']['lances_antes'] = 1
        with self.assertRaisesRegex(ValidationError, 'lances_antes'):
            validate(self.raw(), self.e)

    def test_wrong_mate(self):
        self.data['claims']['mate'] = False
        with self.assertRaises(ValidationError):
            validate(self.raw(), self.e)

    def test_type_confusion(self):
        self.data['claims']['lances_depois'] = False
        with self.assertRaises(ValidationError):
            validate(self.raw(), self.e)

    def test_missing_and_unknown_claims(self):
        del self.data['claims']['mate']
        with self.assertRaises(ValidationError):
            validate(self.raw(), self.e)
        self.data['claims']['mate'] = True
        self.data['claims']['inventado'] = 'garfo'
        with self.assertRaises(ValidationError):
            validate(self.raw(), self.e)

    def test_wrong_geometry(self):
        self.data['claims']['atacantes'] = [{'tipo': 'coluna'}]
        with self.assertRaises(ValidationError):
            validate(self.raw(), self.e)

    def test_duplicate_and_free_text(self):
        for raw in ('{"claims":{},"claims":{},"lesson":"defesas"}', 'Qh4 era o único lance legal'):
            with self.assertRaises(ValidationError):
                validate(raw, self.e)

    def test_invalid_lesson_and_no_model_text_leak(self):
        self.data['lesson'] = 'INVENCAO DO MODELO'
        text, accepted = verified_answer(self.raw(), 'stop', self.e)
        self.assertFalse(accepted)
        self.assertNotIn('INVENCAO', text)
        self.assertIn('30 lances legais', text)

    def test_truncated_response_discarded(self):
        text, accepted = verified_answer(self.raw(), 'length', self.e)
        self.assertFalse(accepted)
        self.assertIn('xeque-mate', text)

    def test_protocol_and_coach_integration(self):
        self.assertIn('CONTRATO FINAL', protocol(self.e))
        client = Mock()
        client.complete.return_value = ('O único lance legal.', 'stop')
        output = StringIO()
        with redirect_stdout(output):
            show_answer(client, self.report, 'Era o único?', self.row)
        self.assertIn('Saída descartada', output.getvalue())
        self.assertNotIn('O único lance legal.', output.getvalue())
        self.assertIn('30 lances legais', output.getvalue())
        self.assertIn('CONTRATO FINAL', client.complete.call_args.args[0][0]['content'])

    def test_non_mate_position(self):
        b = chess.Board()
        row = {'color': 'white', 'move_number': 1, 'played_san': 'e4',
               'best_san': 'e4', 'fen_before': b.fen()}
        e = evidence_for({'moves': [row]}, row)
        self.assertFalse(e.values['mate'])
        self.assertNotIn('atacantes', e.values)
        self.assertIn('mate', e.required)
