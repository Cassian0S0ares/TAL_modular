# TAL v1.5.2 — Tactical Analyzer

Camada determinística integrada ao Vision, ao Coach e ao Agent. A função position_tactics enumera todos os lances legais do lado a jogar e os que resultam em mate imediato. Detecta cravadas absolutas, xeque, mate, afogamento, atacantes do rei e linhas de ataque de peças deslizantes. Em xeque, classifica respostas legais do rei e das demais peças, e distingue casas vizinhas ocupadas por peças próprias das demais casas sem lance legal do rei.

O campo vision.tatica passa a acompanhar o lance real antes/depois. A nona ferramenta, get_tactics, consulta uma posição derivada sem abrir Stockfish. Não há chamadas de API adicionais para os fatos calculados automaticamente. Os dados são evidências, não uma validação da prosa final. Não detecta cravadas relativas, garfos, sobrecargas ou mate forçado em múltiplos lances nesta versão.

## Caso de regressão

Partida fictícia 1. f3 e5 2. g4 Qh4#. Antes de Qh4#: 30 lances legais, um mate em um. Depois: zero lances legais, rei e1 em xeque pela dama h4 pela diagonal h4–g3–f2–e1; d1, f1, d2, e2 ocupadas por peças brancas, f2 sem lance legal do rei.

```bat
python -m unittest discover -s tests -v
python -m tal pgn examples/demo.pgn --depth 14 --player DemoWhite
python -m tal.tactics --move 2 --color black
python -m tal explain --move 2 --color black
python -m tal.agent --move 2 --color black --question "Por que Qh4# foi mate? Era o unico lance legal?" --max-calls 3 --trace
```

Os dois últimos comandos utilizam o provedor configurado. A análise tática local não consome tokens. O Validator, que deverá rejeitar afirmações inválidas antes da exibição, é a próxima etapa.
