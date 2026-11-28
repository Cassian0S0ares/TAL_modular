"""Deterministic lexical retrieval; no embeddings, network or extra dependency."""
import re
import unicodedata

STOP = set('a o os as de da do das dos e em um uma que por para com se eu meu minha esse essa este esta qual como voce jogo jogar nao muito mais foi ser isso tenho posso'.split())


def terms(text):
    text = unicodedata.normalize('NFKD', text.casefold())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return {word for word in re.findall(r'[a-z0-9]+', text)
            if len(word) > 2 and word not in STOP}


def retrieve_examples(question, examples, limit=2):
    if not 0 <= limit <= 3:
        raise ValueError('Limite de exemplos deve estar entre 0 e 3.')
    query = terms(question)
    ranked = []
    for row in examples:
        tags = terms(' '.join(row['tags']))
        inputs = terms(row['input'])
        score = 3 * len(query & tags) + len(query & inputs)
        if score:
            ranked.append((score, row['id'], row))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    # A weak word overlap should not compete with a clearly relevant example.
    if not ranked:
        return []
    minimum = max(1, (ranked[0][0] + 1) // 2)
    return [row for score, _, row in ranked if score >= minimum][:limit]
