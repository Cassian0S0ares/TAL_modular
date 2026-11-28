import json
import unittest

import chess

from tal.tactics import position_tactics, move_tactics, absolute_pins
from tal.vision import vision_facts
from tal.tools import ChessTools
from tal.agent import compact_context


def fool():
    board = chess.Board()
    for san in ('f3', 'e5', 'g4'):
        board.push_san(san)
    return board


def demo_row():
    before = fool()
    after = before.copy()
    after.push_san('Qh4#')
    return {'color': 'black', 'move_number': 2, 'played_san': 'Qh4#',
            'best_san': 'Qh4#', 'fen_before': before.fen(), 'fen_after': after.fen()}


class TestTactics(unittest.TestCase):
    def test_unique_mate_not_unique_legal_move(self):
        result = position_tactics(fool())
        self.assertEqual(result['total_lances_legais'], 30)
        self.assertEqual(result['lances_de_mate_em_um'], ['Qh4#'])
        self.assertFalse(result['mate'])

    def test_mate_geometry_and_replies(self):
        before = fool()
        after = before.copy()
        after.push_san('Qh4#')
        result = move_tactics(before, after)['depois']
        self.assertTrue(result['mate'])
        self.assertEqual(result['total_lances_legais'], 0)
        details = result['detalhes_xeque']
        self.assertEqual(details['rei_em_xeque'], 'e1')
        self.assertEqual(details['atacantes_do_rei'], [
            {'casa': 'h4', 'peca': 'q', 'tipo': 'diagonal', 'casas_intermediarias': ['f2', 'g3']}])
        self.assertEqual(details['vizinhas_ocupadas_por_pecas_proprias'], ['d1', 'f1', 'd2', 'e2'])
        self.assertEqual(details['vizinhas_nao_proprias_sem_lance_legal_do_rei'], ['f2'])
        self.assertEqual(details['destinos_legais_do_rei'], [])
        self.assertTrue(all(not moves for moves in details['respostas_legais'].values()))

    def test_absolute_pin(self):
        board = chess.Board('4r1k1/8/8/8/8/8/4R3/4K3 w - - 0 1')
        self.assertEqual(absolute_pins(board), [
            {'cor': 'brancas', 'casa': 'e2', 'peca': 'R', 'rei': 'e1'}])

    def test_double_check_not_necessarily_mate(self):
        board = chess.Board('4k3/8/8/8/1b6/8/4r3/4K3 w - - 0 1')
        result = position_tactics(board)
        self.assertTrue(result['xeque'])
        self.assertFalse(result['mate'])
        self.assertTrue(result['detalhes_xeque']['xeque_duplo_ou_multiplo'])
        self.assertEqual(len(result['detalhes_xeque']['atacantes_do_rei']), 2)
        self.assertGreater(result['total_lances_legais'], 0)

    def test_stalemate_distinct_from_mate(self):
        board = chess.Board('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1')
        result = position_tactics(board)
        self.assertTrue(result['afogamento'])
        self.assertFalse(result['mate'])
        self.assertIsNone(result['detalhes_xeque'])

    def test_no_mutation(self):
        board = fool()
        original = board.fen(), list(board.move_stack)
        position_tactics(board)
        self.assertEqual((board.fen(), board.move_stack), original)

    def test_vision_and_agent_include_tactics(self):
        row = demo_row()
        self.assertEqual(vision_facts(row)['tatica']['antes']['lances_de_mate_em_um'], ['Qh4#'])
        context = json.loads(compact_context({'moves': [row]}, row))
        self.assertEqual(context['vision']['tatica']['depois']['total_lances_legais'], 0)

    def test_tool_read_only_no_engine(self):
        def engine():
            self.fail('Tactical analyzer must not open Stockfish')
        with ChessTools(demo_row(), engine_factory=engine) as tools:
            self.assertEqual(tools.run('get_tactics', {})['total_lances_legais'], 30)
            self.assertTrue(tools.run('get_tactics', {'position': 'after'})['mate'])
            self.assertTrue(tools.run('get_tactics', {'line': ['Qh4#']})['mate'])
            self.assertEqual(tools.run('get_tactics', {})['total_lances_legais'], 30)
