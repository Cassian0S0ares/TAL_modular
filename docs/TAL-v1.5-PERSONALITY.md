# TAL Personality — primeiro incremento

A identidade é compartilhada pelo Coach e pelo Agent, independentemente do provedor. Ela é carregada de arquivos versionados e incluída no system prompt de cada nova conversa/consulta. Durante as rodadas de ferramenta do Agent, a mesma mensagem de sistema permanece no contexto.

- tal/personality/identity.json: identidade permanente e princípios.
- datasets/personality/examples.jsonl: 18 exemplos autorais iniciais, sem partidas pessoais.
- loader.py: valida formato, campos obrigatórios e IDs únicos.
- retriever.py: busca lexical normalizada por acentos, com peso maior para tags.
- prompt_builder.py: mantém as regras técnicas e inclui até dois exemplos relevantes.

JSON foi escolhido para evitar uma dependência YAML nesta fase. Os exemplos são referências de comunicação, não dados do tabuleiro. Não há treinamento, embeddings, banco vetorial ou memória persistente. O modelo pode ainda não seguir o perfil, e a precisão factual requer validação própria.

## Testar sem API

```bat
python -m tal.personality --question "Perdi de novo" --prompt
python -m unittest discover -s tests -v
```

## Testar com o provedor configurado

```bat
python -m tal explain --move 2 --color black
python -m tal.agent --move 2 --color black --question "Por que esse mate foi decisivo?" --max-calls 4 --trace
```

Os dados da partida e os exemplos selecionados podem ser enviados ao provedor externo. Não inclua segredos nem informações pessoais nos datasets. Para comparar modelos ou versões de personalidade, use um modelo fixo e preserve o mesmo relatório e perguntas.
