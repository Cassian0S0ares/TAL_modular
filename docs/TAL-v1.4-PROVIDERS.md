# TAL Modular v1.4 — Provider System (primeira etapa)

O Core chama uma interface LLMProvider com chat() e complete(). O adaptador normaliza a resposta no contrato choices/message/tool_calls usado pelo agente. Apenas o adaptador llama_cpp acrescenta campos locais de thinking. O provedor é escolhido por create_provider().

## Configuração

Mantenha seu .env existente e acrescente as variáveis necessárias. Nunca publique a chave.

Local: LLM_PROVIDER=llama_cpp, LLM_BASE_URL=http://127.0.0.1:8080/v1, LLM_MODEL=tal-base.

API: LLM_PROVIDER=openai_compatible, LLM_BASE_URL=<base HTTPS do provedor incluindo versão se necessário>, LLM_MODEL=<identificador do modelo>, LLM_API_KEY=<chave>. O endpoint precisa implementar Chat Completions, suporte a ferramentas para tal.agent e, para doctor, listar o modelo em /models. Alguns modelos exigem LLM_TOKEN_FIELD=max_completion_tokens e LLM_TEMPERATURE vazia; verifique a documentação do provedor. Não há garantia de compatibilidade com todo modelo. Adaptadores nativos de outras APIs serão implementados separadamente.

## Verificação

```bat
python -m unittest discover -s tests -v
python -m tal doctor --only llm
python -m tal pgn examples/demo.pgn --depth 14 --player DemoWhite
python -m tal.agent --move 2 --color black --question "Por que Qh4# encerrou a partida?" --trace
```

O teste de conexão e o agente podem enviar dados ao provedor externo configurado; o agente envia contexto da partida e resultados das ferramentas. Use apenas um provedor de confiança. O Stockfish e Vision permanecem locais. A chave é enviada apenas no cabeçalho de autenticação; redirects são recusados e mensagens de erro não exibem a chave.

Ainda não há RAG, dataset de personalidade, memória persistente ou validação semântica. Os testes de provedores usam mocks, não comprovam a compatibilidade com APIs reais.
