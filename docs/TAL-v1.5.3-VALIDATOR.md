# TAL v1.5.3 — Validator (contrato factual inicial)

O agente e o Coach com lance selecionado passam a pedir JSON com afirmações tipadas e uma lição de catálogo. O catálogo é reconstruído localmente a partir do FEN, Vision, Tactical Analyzer e relatório de engine. Cada valor selecionado é comparado exatamente, inclusive tipos, chaves e listas; fatos obrigatórios devem estar presentes. Chaves duplicadas, IDs desconhecidos, lições livres, JSON inválido e respostas não finalizadas normalmente são descartados.

O texto exibido é exclusivamente produzido por templates locais. Em caso de saída inválida, o TAL exibe um resumo determinístico de evidências, marcado como contingência do Validator. Não é necessário realizar outra chamada de LLM. A regra do agente de obter pelo menos uma consulta de ferramenta bem-sucedida permanece. Falhas anteriores à resposta (por exemplo API indisponível ou resposta totalmente vazia) ainda são erros.

Limites: o Validator não verifica prosa livre, não prova a qualidade do raciocínio do modelo e não valida afirmações fora do catálogo do lance selecionado. Os resultados de novas consultas dinâmicas não entram automaticamente nesse catálogo; o modelo só pode selecionar fatos da posição e relatório original. O modo geral do Coach continua em linguagem livre com aviso de que não foi validado. A personalidade fica limitada pela renderização controlada; a recuperação de liberdade de linguagem exige uma futura estratégia de validação semântica.

```bat
python -m unittest discover -s tests -v
python -m tal explain --move 2 --color black
python -m tal.agent --move 2 --color black --question "Era o unico lance legal?" --max-calls 3 --trace
```

Esperado: 30 lances legais antes de Qh4#, um mate imediato disponível, zero respostas legais após Qh4#. A saída deve indicar se as afirmações da LLM foram aprovadas ou se os fatos foram apresentados por contingência local.
