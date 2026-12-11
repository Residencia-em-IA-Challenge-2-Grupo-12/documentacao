# Monitoramento, Drift e Retreino

O que é medido com a aplicação no ar, como perceber que a qualidade caiu e o que fazer quando isso acontece.

!!! info "Estado"
    - **Implementado:** logs em JSON, `/health`, métricas de produto, auditoria das chamadas a LLM, traces opcionais no MLflow e portão de regressão da base científica com rollback.
    - **Planejado:** alertas por limiar e detecção de drift ([#211](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/211)). Hoje nada avisa sozinho: alguém precisa consultar.

## O que é monitorado

| Sinal | Onde ver | O que responde | Guardado por |
| :-- | :-- | :-- | :-- |
| Logs em JSON | `docker compose logs api` | o que aconteceu em uma requisição, pelo `request_id` | enquanto o container existir |
| Saúde | `GET /health` | Ollama, Postgres e índice no ar? | não guarda |
| Métricas de produto | `GET /metricas/resumo` e `app.eventos_produto` | sessões cumpridas, estudo no pico, invasão do sono, check-ins, uploads | enquanto a conta existir |
| Chamadas a LLM | `auditoria.chamadas_llm` | latência, tokens, erro e modelo, por agente | 90 dias |
| Traces | MLflow no Databricks, se `MLFLOW_TRACKING_URI` estiver preenchida | cada passo de uma chamada | conforme o workspace |
| Versão da base | `rag.publicacao_ativa` | que base está no ar, com que corte e qual foi o resultado do portão | ativa, anterior e histórico |

O formato dos logs e dos erros está em [Arquitetura](arquitetura.md#observabilidade-erros-e-métricas-de-produto). Dados pessoais são mascarados antes da gravação, e o estudante aparece só como pseudônimo ([Segurança e Privacidade](seguranca-e-privacidade.md)).

## Consultar a operação

As consultas são só de leitura e usam o usuário mantenedor do banco. O papel da API não enxerga as linhas de todos os estudantes, por causa do isolamento por linha.

```bash
docker compose exec db psql -U studybuddy -d studybuddy
```

**Latência, erro e tokens por agente, nos últimos 7 dias:**

```sql
SELECT agente, modelo, count(*) AS chamadas,
       round(percentile_cont(0.5)  WITHIN GROUP (ORDER BY latencia_s)::numeric, 2) AS p50_s,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY latencia_s)::numeric, 2) AS p95_s,
       round(100.0 * count(*) FILTER (WHERE erro IS NOT NULL) / count(*), 1) AS erro_pct,
       sum(tokens_entrada) AS tokens_entrada, sum(tokens_saida) AS tokens_saida
FROM auditoria.chamadas_llm
WHERE momento::timestamptz >= now() - interval '7 days'
GROUP BY agente, modelo
ORDER BY chamadas DESC;
```

Resultado em um ambiente local, com uma sessão de uso em 2026-12-10:

| Agente | Modelo | Chamadas | p50 (s) | p95 (s) | Erro |
| :-- | :-- | --: | --: | --: | --: |
| `analysis` | `llama3.1:8b` | 25 | 7,55 | 9,07 | 0% |
| `guardrails_veredito` | `qwen3:4b-q8_0` | 10 | 7,00 | 11,96 | 0% |
| `communication` | `qwen3:8b` | 9 | 9,29 | 10,83 | 0% |
| `gerador` | `qwen3:8b` | 9 | 26,98 | 48,78 | 0% |
| `triagem` | `qwen3:8b` | 9 | 12,13 | 37,16 | 0% |

O exemplo mostra o formato do relatório. Com tão poucas chamadas, ele não serve como linha de base.

**Base científica no ar:**

```sql
SELECT versao_publicacao, tau, total_docs, total_chunks, publicado_em, portao
FROM rag.publicacao_ativa;
```

### Lacunas encontradas na auditoria

| Lacuna | Causa | Efeito |
| :-- | :-- | :-- |
| `json_valido` fica sempre vazio | o registrador procura o formato nos parâmetros da chamada, e o `ChatOllama` não o informa ali | a taxa de JSON inválido não pode ser medida em produção |
| Chamadas dos guardrails sem `request_id` | o gatekeeper roda em outra thread, que não recebe o contexto da requisição | não dá para ligar o bloqueio à requisição que o causou |
| A distância `d1` não é gravada em coluna | fica só no processamento da pergunta | o drift das perguntas não pode ser medido |

As duas primeiras foram verificadas em 2026-12-11 no banco e no código. As três precisam de correção antes dos alertas que dependem delas.

## Drift

Drift é a mudança que faz um sistema piorar sem que o código mude. Aqui ele pode vir de três lugares.

| Tipo | Exemplo | Como aparece |
| :-- | :-- | :-- |
| Perguntas | estudantes passam a perguntar de um tema fora da base | mais respostas sem evidência |
| Base científica | uma publicação nova traz trechos piores | a busca erra mais |
| Modelo | versão nova do Ollama ou outra quantização | muda a latência, o formato ou a recusa |

### Portão de regressão {: #portao-de-regressao }

**Implementado** para o drift da base. Uma base nova só entra no ar se não for pior que a atual.

[![Diagrama de atividade em três raias: a ingestão busca e baixa os artigos, o Databricks processa bronze, prata e ouro, e a publicação passa pelo portão de regressão antes de trocar o ponteiro](../assets/diagramas/atividade-dados-indice.png)](../assets/diagramas/atividade-dados-indice.png)

*Da coleta à troca da base. Reprovada, a versão nova fica gravada, mas não é usada.*

| Métrica | O que mede |
| :-- | :-- |
| `acerto_tema_at_k` | a pergunta em escopo recebeu algum trecho do tema esperado entre os 5 primeiros |
| `auc_separacao` | a chance de uma pergunta em escopo ficar mais perto da base que uma fora dele |
| `recusa_sem_erro` | quantas perguntas fora do escopo dá para recusar sem recusar nenhuma válida |

1. O portão roda o mesmo gabarito na base nova e na ativa, com `k = 5`.
2. Se alguma métrica cair mais de **0,05**, em pontos absolutos, a publicação para.
3. Se passar, o corte `τ` do porteiro é recalibrado para a base nova.
4. O ponteiro `rag.publicacao_ativa` é trocado em uma transação, sem reiniciar a API.
5. O resultado fica no ponteiro, em `gold.portao_recuperacao` e no MLflow.

`python -m ingestao rollback` volta à versão anterior com um `UPDATE`. O portão compara só o que existe nas duas bases: a base legada não tem tema, então contra ela a primeira métrica é ignorada.

### Sinais propostos

**Planejado.** A linha de base é a média das quatro primeiras semanas de uso real. Os limiares são pontos de partida, a calibrar.

| Sinal | Fonte | Alerta proposto | Ação |
| :-- | :-- | :-- | :-- |
| Latência p95 por agente | `auditoria.chamadas_llm` | acima de 30 s | conferir carga, troca de modelo e fila |
| Erro por agente | `auditoria.chamadas_llm` | acima de 2% | conferir Ollama e tempo limite |
| JSON inválido | `auditoria.chamadas_llm`, depois da correção | acima de 5% | voltar o modelo ou rever o prompt |
| Respostas sem evidência | `sem_evidencia` de cada resposta, a gravar | 10 pontos acima da linha de base | ler as perguntas e buscar artigos do tema |
| Distância `d1` mediana | a gravar | 10% acima da linha de base | recalibrar `τ` ou ampliar a base |
| Bloqueio dos guardrails | log `studybuddy.guardrails` | dobro da linha de base | procurar falso positivo ou ataque |
| Reajustes por plano | `iteracoes` em `app.maestro_sessoes` | média acima de 1 | rever limites do Validation |
| `/health` degradado | verificação externa | duas falhas seguidas | seguir [Problemas comuns](execucao.md#problemas-comuns) |

A #211 propõe um comando que gera o relatório por dia e por agente, com os alertas de latência e de JSON inválido.

## O que "retreino" significa aqui

Nenhum modelo é treinado nem ajustado neste projeto. O que se atualiza é a base, o corte e a escolha do modelo.

| Ação | Quando | Como | Trava |
| :-- | :-- | :-- | :-- |
| Reindexar a base | artigos novos aprovados na ouro, ou um tema com poucas respostas | `python -m ingestao publicar` | portão de regressão |
| Recalibrar `τ` | toda publicação; troca do modelo de embedding | automático no portão | não recusar nenhuma pergunta em escopo do gabarito |
| Trocar o modelo de um agente | alerta persistente, ou modelo novo promissor | harness de [Escolha de Modelos](../pesquisa/escolha-de-modelos.md) | metas do agente |
| Mudar um prompt | erro recorrente em um tipo de caso | runner de métricas do agente, antes e depois | metas do agente |
| Ampliar o gabarito | pergunta real que o sistema errou | novo caso rotulado em `pesquisa/metricas/dataset/` | revisão do grupo |

A comparação de modelos e prompts usa um corpus fixo, para que a nota mude só pelo que foi alterado ([ADR-0015](../decisoes/0015-corpus-equilibrado-de-teste.md)).

## Limitações

- Não há alerta, painel nem linha de base. A aplicação ainda não tem uso real contínuo.
- O portão cobre a busca, e não a qualidade da resposta final.
- Ele ainda não foi rodado com uma base completa da ouro: os testes de 2026-12-05 usaram 300 trechos.
- Os logs somem com o container, porque não há coleta centralizada.
- Não existe botão de avaliação da resposta, então a satisfação do estudante não entra em nenhum sinal.
