"""Load trusted, repository-owned identity and example files."""
import json
from pathlib import Path

IDENTITY_PATH = Path(__file__).with_name('identity.json')
EXAMPLES_PATH = Path(__file__).resolve().parents[2] / 'datasets' / 'personality' / 'examples.jsonl'


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _strings(value):
    return isinstance(value, list) and bool(value) and all(_nonempty(item) for item in value)


def load_identity(path=IDENTITY_PATH):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if (not isinstance(data, dict) or data.get('version') != 1
            or not all(_nonempty(data.get(k)) for k in ('name', 'role', 'language'))
            or not all(_strings(data.get(k)) for k in ('traits', 'principles'))):
        raise ValueError('Identidade TAL inválida.')
    return data


def load_examples(path=EXAMPLES_PATH):
    examples, seen = [], set()
    for number, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if (not isinstance(row, dict)
                    or not all(_nonempty(row.get(k)) for k in ('id', 'input', 'output'))
                    or not _strings(row.get('tags')) or row['id'] in seen):
                raise ValueError('registro inválido ou ID duplicado')
        except ValueError as exc:
            raise ValueError(f'Dataset de personalidade inválido na linha {number}.') from exc
        seen.add(row['id'])
        examples.append(row)
    if not examples:
        raise ValueError('Dataset de personalidade vazio.')
    return examples
