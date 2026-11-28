import json
import unittest

from tal.agent import compact_context
from tal.context import context, side_summary


REPORT = {
    'headers': {'Result': '0-1'},
    'player_color': 'white',
    'summary': {'scope': 'player', 'plies': 2},
    'moves': [
        {'color': 'white', 'move_number': 1, 'played_san': 'f3', 'best_san': 'e4',
         'classification': 'erro'},
        {'color': 'black', 'move_number': 1, 'played_san': 'e5', 'best_san': 'e5',
         'classification': 'melhor'},
        {'color': 'white', 'move_number': 2, 'played_san': 'g4', 'best_san': 'e3',
         'classification': 'permite_mate'},
        {'color': 'black', 'move_number': 2, 'played_san': 'Qh4#', 'best_san': 'Qh4#',
         'classification': 'melhor'},
    ],
}


class TestScope(unittest.TestCase):
    def test_side_summary_ignores_report_player_color(self):
        result = side_summary(REPORT, 'black')
        self.assertEqual(result['lances_registrados'], 2)
        self.assertEqual(result['classificacoes'], {'melhor': 2})
        self.assertEqual(result['lances_iguais_ao_melhor_do_motor'], 2)
        self.assertEqual(side_summary(REPORT, 'white')['classificacoes'],
                         {'erro': 1, 'permite_mate': 1})

    def test_side_summary_missing_comparison(self):
        result = side_summary({'moves': [{'color': 'black'}]}, 'black')
        self.assertEqual(result['lances_com_alternativa_do_motor'], 0)
        self.assertEqual(result['classificacoes'], {'nao_classificado': 1})
        self.assertEqual(side_summary({'moves': []}, 'white')['lances_registrados'], 0)

    def test_agent_scope(self):
        data = json.loads(compact_context(REPORT, REPORT['moves'][-1]))
        self.assertIn('lance selecionado', data['escopo_consulta'])
        self.assertEqual(data['resumo_cor_selecionada']['lances_iguais_ao_melhor_do_motor'], 2)
        self.assertNotIn('mean_centipawn_loss', data)

    def test_coach_scope(self):
        data = json.loads(context(REPORT, REPORT['moves'][-1]))
        self.assertEqual(data['escopo_resumo_original'], 'white')
        self.assertEqual(data['resumo_cor_selecionada']['cor'], 'black')
        self.assertEqual(data['resumo_cor_selecionada']['classificacoes'], {'melhor': 2})
        self.assertEqual(len(data['moves']), 1)
