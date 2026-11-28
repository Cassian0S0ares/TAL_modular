"""Deterministic tactical evidence for standard chess, without LLM or Stockfish."""
import chess


def _squares(squares):
    return [chess.square_name(square) for square in squares]


def _line(checker, king):
    df = abs(chess.square_file(checker) - chess.square_file(king))
    dr = abs(chess.square_rank(checker) - chess.square_rank(king))
    if df == 0:
        kind = 'coluna'
    elif dr == 0:
        kind = 'fileira'
    elif df == dr:
        kind = 'diagonal'
    else:
        return {'tipo': 'sem_linha', 'casas_intermediarias': []}
    return {'tipo': kind, 'casas_intermediarias': _squares(chess.SquareSet(chess.between(checker, king)))}


def absolute_pins(board):
    """Only king-relative pins; no inference about material or relative pins."""
    pins = []
    for color in (chess.WHITE, chess.BLACK):
        for square in chess.SquareSet(board.occupied_co[color]):
            if board.is_pinned(color, square):
                pins.append({'cor': 'brancas' if color else 'pretas',
                             'casa': chess.square_name(square),
                             'peca': board.piece_at(square).symbol(),
                             'rei': chess.square_name(board.king(color))})
    return pins


def check_details(board, legal=None):
    """Explain an existing check through legal replies and geometric facts."""
    if not board.is_check():
        return None
    legal = list(board.legal_moves) if legal is None else legal
    king = board.king(board.turn)
    checkers = list(board.checkers())
    attackers = []
    for square in checkers:
        piece = board.piece_at(square)
        line = (_line(square, king) if piece.piece_type in
                (chess.BISHOP, chess.ROOK, chess.QUEEN)
                else {'tipo': 'sem_linha', 'casas_intermediarias': []})
        attackers.append({'casa': chess.square_name(square), 'peca': piece.symbol(), **line})
    replies = {'rei_sem_capturar': [], 'rei_capturando': [], 'capturas_do_atacante_sem_rei': [],
               'outras_defesas_legais': []}
    for move in legal:
        san = board.san(move)
        if move.from_square == king:
            key = 'rei_capturando' if board.is_capture(move) else 'rei_sem_capturar'
        else:
            captured_square = move.to_square
            if board.is_en_passant(move):
                captured_square += -8 if board.turn else 8
            key = ('capturas_do_atacante_sem_rei' if board.is_capture(move)
                   and captured_square in checkers else 'outras_defesas_legais')
        replies[key].append(san)
    neighbors = chess.SquareSet(chess.BB_KING_ATTACKS[king])
    occupied = neighbors & chess.SquareSet(board.occupied_co[board.turn])
    legal_king_targets = {m.to_square for m in legal if m.from_square == king}
    # These are disjoint categories of neighboring squares; do not equate attacks
    # in the current position with king safety after moving.
    illegal_unoccupied = neighbors - occupied - chess.SquareSet(legal_king_targets)
    return {'rei_em_xeque': chess.square_name(king),
            'atacantes_do_rei': attackers,
            'xeque_duplo_ou_multiplo': len(checkers) > 1,
            'respostas_legais': replies,
            'vizinhas_ocupadas_por_pecas_proprias': _squares(occupied),
            'destinos_legais_do_rei': _squares(chess.SquareSet(legal_king_targets)),
            'vizinhas_nao_proprias_sem_lance_legal_do_rei': _squares(illegal_unoccupied)}


def position_tactics(board):
    """Enumerate one-ply facts. No speculative tactics or forced multi-move mate."""
    legal = list(board.legal_moves)
    mates = []
    # gives_check uses push/pop internally; use a copy to preserve input even on error.
    work = board.copy(stack=False)
    for move in legal:
        if not work.gives_check(move):
            continue
        san = work.san(move)
        work.push(move)
        try:
            if work.is_checkmate():
                mates.append(san)
        finally:
            work.pop()
    return {'vez': 'brancas' if board.turn else 'pretas',
            'total_lances_legais': len(legal),
            'lances_de_mate_em_um': sorted(mates),
            'xeque': board.is_check(),
            'mate': board.is_checkmate(),
            'afogamento': board.is_stalemate(),
            'cravadas_absolutas': absolute_pins(board),
            'detalhes_xeque': check_details(board, legal)}


def move_tactics(before, after):
    return {'antes': position_tactics(before), 'depois': position_tactics(after)}


def main(argv=None):
    import argparse
    import json
    import sys
    from .context import load_report, find_move, facts
    parser = argparse.ArgumentParser(description='TAL Tactical Analyzer (sem LLM)')
    parser.add_argument('--report')
    parser.add_argument('--move', type=int, required=True)
    parser.add_argument('--color', choices=('white', 'black'), required=True)
    args = parser.parse_args(argv)
    try:
        _, report = load_report(args.report)
        result = facts(find_move(report, args.move, args.color))['vision'].get('tatica')
        if result is None:
            raise ValueError('Relatório sem FEN; gere uma nova análise.')
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f'ERRO: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
