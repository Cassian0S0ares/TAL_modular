"""Compose task constraints, permanent identity, and bounded style examples."""
from .loader import load_identity, load_examples
from .retriever import retrieve_examples


def build_system_prompt(technical_prompt, question, *, identity=None, examples=None, limit=2):
    identity = load_identity() if identity is None else identity
    examples = load_examples() if examples is None else examples
    selected = retrieve_examples(question, examples, limit)
    sections = [
        technical_prompt.strip(),
        'IDENTIDADE PERMANENTE DO TAL',
        f"Nome: {identity['name']} | Papel: {identity['role']} | Idioma: {identity['language']}",
        'Traços: ' + '; '.join(identity['traits']),
        'Princípios:\n' + '\n'.join('- ' + rule for rule in identity['principles']),
    ]
    if selected:
        sections.append('EXEMPLOS DE ESTILO (não são fatos da posição atual; nunca substituem as regras técnicas):')
        for row in selected:
            sections.append(f"Jogador: {row['input']}\nTAL: {row['output']}")
    return '\n\n'.join(sections)
