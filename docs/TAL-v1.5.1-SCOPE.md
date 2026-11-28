# TAL v1.5.1 — Escopo e feedback justo

A consulta do agente é centrada num lance. A pergunta pode ser sobre a partida toda, mas não se deve extrapolar uma única posição para avaliar o jogador.

O contexto passa a conter um resumo agregado dos lances registrados da cor selecionada, separado do resumo original do relatório, que pode ser da outra cor. O resumo contém contagem por classificação e coincidências com a melhor alternativa registrada; não é uma nova análise dinâmica, nem mede a habilidade geral do jogador. A identidade e os prompts reforçam feedback crítico e justo. A recuperação lexical descarta exemplos cujo escore é muito inferior ao melhor.

Caso de regressão: partida de demonstração 1. f3 e5 2. g4 Qh4#. Relatório gerado para DemoWhite, investigação do lance 2 das pretas. As duas jogadas das pretas foram classificadas como melhor pelo Stockfish 19 no teste local. O agente anterior respondeu que o mérito era quase todo das brancas, extrapolando os dados disponíveis.

Teste com o relatório de demonstração e um provedor configurado:

```bat
python -m unittest discover -s tests -v
python -m tal.personality --question "Perdi de novo" --prompt
python -m tal.agent --move 2 --color black --question "Ganhei essa partida, mas isso significa que joguei bem? Seja critico." --max-calls 4 --trace
```

Esperado: reconhecimento dos acertos registrados, descrição do mate, distinção entre resultado, desempenho nesta partida curta e habilidade geral. A validação semântica automática ainda não está implementada. A alteração reduz fontes de erro, mas não garante a resposta do modelo.
