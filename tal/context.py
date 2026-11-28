"""Select compact factual evidence from a TAL v1 report."""
import json
from pathlib import Path
from .settings import DATA


def load_report(path=None):
    if path is None:
        paths = sorted((DATA / 'reports').glob('*.json'), key=lambda p: (p.stat().st_mtime_ns, p.name))
        if not paths:
            raise ValueError('Nenhum relatório encontrado. Execute python -m tal analyze primeiro.')
        path = paths[-1]
    path = Path(path)
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('schema_version') != 1 or not data.get('moves'):
        raise ValueError('Relatório TAL v1 inválido ou sem lances.')
    return path, data


def find_move(report, number, color):
    for row in report['moves']:
        if row['move_number'] == number and row['color'] == color:
            return row
    raise ValueError(f'Lance {number} ({color}) não encontrado.')


def critical_moves(report, limit=3):
    rows = report['moves']
    if report.get('player_color'):
        rows = [r for r in rows if r.get('is_player')]
    def severity(r):
        return (r.get('classification') in ('permite_mate', 'perde_mate_forcado'), r.get('centipawn_loss') or 0)
    return sorted(rows, key=severity, reverse=True)[:limit]


def facts(row):
    # FEN plus legal engine lines are evidence, not proof of a natural-language explanation.
    keys = ('move_number', 'color', 'played_san', 'best_san', 'before_mover_pov', 'after_mover_pov', 'centipawn_loss', 'classification', 'fen_before', 'best_line_san', 'reply_line_san')
    result = {k: row.get(k) for k in keys}
    if row.get('fen_before'):
        from .vision import vision_facts
        result['vision'] = vision_facts(row)
    else:
        result['vision'] = {'status': 'indisponível: relatório sem FEN'}
    return result


def side_summary(report, color):
    """Summarize only the recorded moves of the requested side, not report.player_color."""
    if color not in ('white', 'black'):
        raise ValueError('Cor inválida para o resumo.')
    rows = [row for row in report.get('moves', []) if row.get('color') == color]
    classified = {}
    for row in rows:
        category = row.get('classification') or 'nao_classificado'
        classified[category] = classified.get(category, 0) + 1
    comparable = [row for row in rows if row.get('best_san') and row.get('played_san')]
    return {
        'cor': color,
        'lances_registrados': len(rows),
        'classificacoes': classified,
        'lances_com_alternativa_do_motor': len(comparable),
        'lances_iguais_ao_melhor_do_motor': sum(
            row['played_san'] == row['best_san'] for row in comparable),
    }


def context(report, selected=None):
    h = report.get('headers', {})
    obj = {'white': str(h.get('White', ''))[:80], 'black': str(h.get('Black', ''))[:80],
           'result': h.get('Result'), 'player_color': report.get('player_color'),
           'engine': report.get('engine'), 'depth': report.get('depth'), 'summary': report.get('summary')}
    obj['escopo_consulta'] = 'lance selecionado' if selected is not None else 'resumo da partida e lances críticos selecionados'
    obj['escopo_resumo_original'] = report.get('player_color') or 'ambos'
    if selected is not None:
        obj['resumo_cor_selecionada'] = side_summary(report, selected['color'])
    obj['moves'] = [facts(selected)] if selected is not None else [facts(r) for r in critical_moves(report, 2)]
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
