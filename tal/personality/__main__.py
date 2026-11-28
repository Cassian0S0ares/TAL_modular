"""Inspect the local personality without calling an LLM."""
import argparse
import sys

from .loader import load_identity, load_examples
from .retriever import retrieve_examples
from .prompt_builder import build_system_prompt


def main():
    parser = argparse.ArgumentParser(description='TAL Personality — inspeção local')
    parser.add_argument('--question', default='')
    parser.add_argument('--prompt', action='store_true', help='Exibe identidade e exemplos selecionados.')
    args = parser.parse_args()
    try:
        identity, examples = load_identity(), load_examples()
        print(f"[OK] {identity['name']} | {identity['language']} | perfil v{identity['version']}")
        print(f'[OK] Dataset: {len(examples)} exemplos')
        if args.question:
            chosen = retrieve_examples(args.question, examples)
            print('Exemplos selecionados:', ', '.join(row['id'] for row in chosen) or 'nenhum')
        if args.prompt:
            print(build_system_prompt('', args.question, identity=identity, examples=examples))
        return 0
    except (ValueError, OSError) as exc:
        print(f'ERRO: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
