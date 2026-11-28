"""Validate a bounded claim protocol against local report/board evidence.

Never display arbitrary model prose in validated selected-move mode.
"""
import json
from dataclasses import dataclass

from .context import facts, side_summary


class ValidationError(ValueError):
    pass


@dataclass(frozen=True)
class Evidence:
    values: dict
    sentences: dict
    required: tuple
    lessons: dict
    default_lesson: str


def evidence_for(report, row):
    v = facts(row)['vision']
    if 'tatica' not in v:
        raise ValueError('Validator requer relatório com FEN válido.')
    played = v['jogado']
    before, after = v['tatica']['antes'], v['tatica']['depois']
    values, sentences = {}, {}

    def add(key, value, sentence):
        values[key] = value
        sentences[key] = sentence

    def listing(items):
        return ', '.join(items) if items else 'nenhum'

    san = played['san']
    add('lance', san, f"{v['lado'].capitalize()}: {san} — {played['peca']} de {played['origem']} para {played['destino']}.")
    capture = played['captura']
    add('captura', capture, f"Captura: {capture}." if capture else 'O lance não realizou captura.')
    best = v['melhor']
    if best:
        add('melhor', best['san'],
            f"O lance coincide com a melhor alternativa registrada pelo motor ({san})."
            if best['san'] == san else f"A melhor alternativa registrada pelo motor foi {best['san']}.")
    add('lances_antes', before['total_lances_legais'],
        f"Antes do lance havia {before['total_lances_legais']} lances legais.")
    mates = before['lances_de_mate_em_um']
    add('mates_em_um', mates, 'Mates imediatos disponíveis antes do lance: ' + listing(mates) + '.')
    add('lances_depois', after['total_lances_legais'],
        f"Depois do lance, o adversário tinha {after['total_lances_legais']} respostas legais.")
    add('mate', after['mate'], 'O lance deu xeque-mate.' if after['mate'] else 'O lance não deu xeque-mate.')
    add('xeque', after['xeque'], 'O lance deu xeque.' if after['xeque'] else 'O lance não deu xeque.')
    required = ['lance']
    if best:
        required.append('melhor')
    if after['mate']:
        required += ['lances_antes', 'mates_em_um', 'lances_depois', 'mate']
    else:
        required.append('mate')

    detail = after['detalhes_xeque']
    if detail:
        king = detail['rei_em_xeque']
        lines = []
        for attacker in detail['atacantes_do_rei']:
            origin = attacker['casa']
            intermediate = listing(attacker['casas_intermediarias'])
            lines.append(f"{origin} ataca {king} por {attacker['tipo']} (intermediárias: {intermediate})"
                         if attacker['tipo'] != 'sem_linha' else f"{origin} dá xeque ao rei em {king}")
        add('atacantes', detail['atacantes_do_rei'], 'Xeque: ' + '; '.join(lines) + '.')
        occupied = detail['vizinhas_ocupadas_por_pecas_proprias']
        add('vizinhas_proprias', occupied, 'Casas vizinhas ocupadas por peças do próprio rei: ' + listing(occupied) + '.')
        targets = detail['destinos_legais_do_rei']
        add('destinos_rei', targets, 'Destinos legais do rei: ' + listing(targets) + '.')
        if after['mate']:
            required += ['atacantes', 'vizinhas_proprias', 'destinos_rei']
    if after['afogamento']:
        add('afogamento', True, 'O lance terminou em afogamento, não em mate.')
        required.append('afogamento')
    for key, label in [('antes', 'antes'), ('depois', 'depois')]:
        score = v[key]
        if not score:
            continue
        if 'cp_de_quem_jogou' in score:
            sentence = f"Avaliação registrada {label}: {score['cp_de_quem_jogou']:+d} cp na perspectiva de quem jogou."
        else:
            sentence = f"Avaliação registrada {label}: mate em {score['mate_em']} a favor de {score['mate_favor']}."
        add('avaliacao_' + key, score, sentence)
    summary = side_summary(report, row['color'])
    played_count = summary['lances_registrados']
    comparable = summary['lances_com_alternativa_do_motor']
    equal = summary['lances_iguais_ao_melhor_do_motor']
    add('resumo_cor', summary,
        f"Na partida, {v['lado']} tiveram {equal} de {comparable} lances comparáveis iguais à melhor alternativa registrada "
        f"({played_count} lances registrados). Isso não determina o nível geral do jogador.")
    lessons = {
        'candidatos': 'Antes de decidir, compare lances candidatos e as respostas do adversário.',
        'avaliacao': 'Diferencie o resultado da partida da qualidade das decisões; revise os lances críticos.',
    }
    default = 'candidatos'
    if detail:
        lessons['defesas'] = 'Ao dar xeque, verifique fugas, capturas e bloqueios legais antes de concluir que é mate.'
        default = 'defesas'
    return Evidence(values, sentences, tuple(required), lessons, default)


def protocol(evidence):
    return (
        'CONTRATO FINAL OBRIGATÓRIO: responda somente com um objeto JSON sem Markdown ou prosa. '
        'As regras técnicas continuam válidas e este formato substitui instruções anteriores de formato. '
        'Use {"claims":{"id_do_fato":valor_exato},"lesson":"id_da_licao"}. '
        'Copie os valores com os tipos originais e inclua todos os IDs obrigatórios. '
        'Pode escolher fatos adicionais relevantes à pergunta, apenas do catálogo abaixo. '
        'Não invente IDs, valores, nem textos; fatos dinâmicos fora do catálogo não são validáveis nesta versão. '
        'O TAL renderizará os textos em português.\n'
        + json.dumps({'catalogo': evidence.values, 'obrigatorios': evidence.required,
                      'licoes': evidence.lessons}, ensure_ascii=False, separators=(',', ':'))
    )


def _unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValidationError('Chave JSON duplicada.')
        data[key] = value
    return data


def _same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def validate(raw, evidence):
    if not isinstance(raw, str) or not 1 <= len(raw) <= 24000:
        raise ValidationError('Saída ausente ou acima do limite.')
    try:
        data = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, RecursionError) as exc:
        raise ValidationError('JSON inválido ou ambíguo.') from exc
    if not isinstance(data, dict) or set(data) != {'claims', 'lesson'}:
        raise ValidationError('Estrutura de resposta inválida.')
    claims = data['claims']
    if not isinstance(claims, dict) or not set(evidence.required) <= set(claims):
        raise ValidationError('Fatos obrigatórios ausentes.')
    if not set(claims) <= set(evidence.values):
        raise ValidationError('ID de fato desconhecido.')
    for key, value in claims.items():
        if not _same(value, evidence.values[key]):
            raise ValidationError('Valor contradiz a evidência: ' + key)
    lesson = data['lesson']
    if not isinstance(lesson, str) or lesson not in evidence.lessons:
        raise ValidationError('Lição não autorizada.')
    return tuple(k for k in evidence.values if k in claims), lesson


def render(evidence, keys, lesson):
    # Only local text; never concatenate arbitrary model strings.
    return '\n'.join(evidence.sentences[key] for key in keys) + '\nLição: ' + evidence.lessons[lesson]


def verified_answer(raw, finish, evidence):
    """Return (rendered_text, accepted_model_claims). Invalid model output is discarded."""
    try:
        if finish != 'stop':
            raise ValidationError('Resposta sem finalização normal.')
        keys, lesson = validate(raw, evidence)
        return render(evidence, keys, lesson), True
    except ValidationError:
        keys = set(evidence.required)
        # Retain useful known facts even on invalid generation.
        keys.update(k for k in ('captura', 'avaliacao_antes', 'avaliacao_depois', 'resumo_cor') if k in evidence.values)
        return render(evidence, [k for k in evidence.values if k in keys], evidence.default_lesson), False
