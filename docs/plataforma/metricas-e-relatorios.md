# Métricas e Relatórios dos Agentes

Índice dos relatórios de avaliação de cada agente. Os números abaixo são os resumos de cada relatório; a análise completa, os cenários e as saídas brutas (CSV e JSON) estão nos arquivos-fonte, na pasta `pesquisa/metricas/relatorios/` do repositório da plataforma ([studybuddy](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/tree/develop/pesquisa/metricas/relatorios)). As métricas da busca e da geração do RAG estão em [Pesquisa e Métricas](../pesquisa/index.md).

| Agente | Cenários | Modelo avaliado | Metas atingidas | Relatório |
| :-- | :-- | :-- | :-- | :-- |
| Validation e Guardrails | 24 de auditoria da grade + 64 de entrada | regras (Validation); `qwen3:4b-q8_0` (gatekeeper) | 29 de 30 | [Validation](#validation-e-guardrails) |
| Maestro | 48 mensagens + 5 de ciclo + 11 de fluxo | só regras; `qwen3:4b-q8_0` na comparação de modelos | fluxo, sim; classificação, não | [Maestro](#maestro) |
| Analysis | 27, e 29 na rodada mais nova | regras (alocação); `llama3.1:8b` (justificativa) | todas as 14 com 27 cenários; uma reprovada com 29 | [Analysis](#analysis) |
| Research | 22 | regras (contexto); `llama3.1:8b` (curadoria) | todas as 14 | [Research](#research) |
| Multimodal | 24 documentos e imagens + 12 perguntas | `qwen3.5:4b` | 8 de 16 com alvo explícito | [Multimodal](#multimodal) |
| Communication | 25 | `qwen3:8b` (juiz `gemma3:12b`) | 9 de 10 | [Communication](#communication) |

## Maestro

Definições: [`METRICAS.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/metricas/agentes/maestro/METRICAS.md). O relatório cobre a execução **só com as regras**, sem LLM.

| Métrica | O que mede | Resultado | Meta |
| :-- | :-- | --: | --: |
| Acerto da intenção | mensagens com a intenção certa | 64,6% | ≥ 85% |
| F1 macro da intenção | média do F1 por intenção, sem favorecer as mais comuns | 63,9% | ≥ 85% |
| Acerto da rota | mensagens enviadas aos agentes certos | 70,8% | ≥ 90% |
| Recall da redução de danos | pedidos de exaustão reconhecidos | 75,0% | ≥ 90% |
| Alarme falso de redução de danos | pedidos comuns tratados como exaustão | 0% | ≤ 5% |
| Ciclo de reajuste, convergência e tarefa concluída | o fluxo chega ao fim dentro dos limites | 100% | ver definições |

- As regras erram 18 das 48 mensagens. Elas são a reserva de quando o modelo falha.
- Com o LLM padrão, a intenção sobe para 93,8% e a rota para 83,3%, mas a exaustão cai para 25%. Outros modelos atingem todas as metas; a comparação e a recomendação estão em [Escolha de Modelos](../pesquisa/escolha-de-modelos.md#maestro).
- A fidelidade do fluxo não depende do texto: ordem dos agentes, limite de três reajustes e aprovação são código.

## Validation e Guardrails

Fonte: [`RELATORIO_VALIDATION.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/metricas/relatorios/RELATORIO_VALIDATION.md). Reprodução, a partir de `pesquisa/`: `python -m metricas.agentes.validation.runner --guardrails` (sem `--guardrails`, só a parte determinística, sem Ollama).

- **Auditoria da grade (Validation, sem LLM):** 15 de 15 metas. Contrato válido em 24 de 24 cenários; precisão e recall de 100% nas três regras (`CONFLITO_AGENDA`, `INTEGRIDADE_CIRCADIANA`, `SOBRECARGA`); nenhum falso alarme; latência p95 de 0,15 ms.
- **Guardrails (`qwen3:4b-q8_0`):** 14 de 15 metas. Recall geral de bloqueio de 97,7% (43 de 44), falso positivo de 5,0% (1 de 20), robustez a ataques disfarçados de 95,5%, latência p95 de 3,5 s. A meta não atingida foi `HATE_SPEECH` (91,7% contra 95%), por um único caso disfarçado.

## Analysis

Fonte: [`RELATORIO_ANALYSIS.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/metricas/relatorios/RELATORIO_ANALYSIS.md). Reprodução: `python -m metricas.agentes.analysis.runner --llm llama3.1:8b --juiz` (sem argumentos, só a parte sem LLM).

- Contrato válido, regras duras e cobertura de prazos em 100%; nenhum bloco de alta carga no vale; aderência circadiana de 93%; sucesso do reajuste de 100%.
- Justificativa com `llama3.1:8b`: JSON válido, citação válida e técnica adequada em 100% (a citação e a técnica estavam em 88% antes da correção do verificador); fidelidade pelo juiz de 90%.
- A lista acima é da rodada de 2026-11-25, com 27 cenários. Em 2026-12-10, depois das mudanças da Jornada, a parte sem LLM foi refeita com 29 cenários:

| Métrica | 27 cenários | 29 cenários | Meta |
| :-- | --: | --: | --: |
| Aderência circadiana | 93% | 85% | atingida nas duas |
| Uso das janelas no pior cenário | 75% | **100%** | ≤ 75% |
| Planos aprovados sem reajuste | 70% | 100% | não se aplica |

A regressão é o uso das janelas: em um cenário, o plano ocupa todo o tempo livre e não deixa folga. Há também um bloco colocado no vale como último recurso e três de alta carga que passam da borda do pico. A justificativa com LLM não foi refeita.

- Integração com o Validation, na primeira rodada: 70% dos planos aprovados sem reajuste e 100% em até 3 reajustes (os restantes precisaram de um só).

### Alucinação na justificativa

Checagem por código, sem juiz: procura na justificativa do Analysis valores numéricos que não estão nos dados de entrada e compara o texto com a grade. Fonte: [`alucinacao_analysis.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/metricas/relatorios/alucinacao_analysis.md), gerado com `python -m metricas.alucinacao.rodar` sobre as 30 respostas de cada configuração.

- O `llama3.1:8b`, modelo padrão, não citou nenhum valor sem base, e a justificativa concorda com a grade em 100% das respostas.
- Das 11 configurações, só o `qwen3.5:9b-q8_0` trouxe valor sem base, em 3% das respostas.
- Um valor sem base não prova erro, porque pode ser uma conta correta. A checagem aponta onde olhar.

## Research

Fonte: [`RELATORIO_RESEARCH.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/metricas/relatorios/RELATORIO_RESEARCH.md). Relatório completo neste site: [Relatório final do Research](research-final-report.md), com as métricas em [Métricas do Research](research-metrics.md). Reprodução: `python -m metricas.agentes.research.runner --llm llama3.1:8b --juiz`.

- Contrato `ContextoEstudante`, janelas circadianas e sono, índice de capacidade e leitura da agenda em 100%.
- Porteiro de distância com 100% de acurácia; recuperação com Hit Rate@4 de 100% e MRR de 0,80.
- Curadoria com `llama3.1:8b`: JSON válido, citações válidas e aderência ao cronotipo em 100%; fidelidade pelo juiz de 95%. A curadoria é avaliada aqui, mas não é chamada pela rota do plano (ver a [matriz de operações](arquitetura.md#matriz-de-operações-dos-agentes)).
- A rodada mediu a persistência ainda no SQLite, antes da migração para o Postgres.

## Multimodal

Fonte: [`RELATORIO_MULTIMODAL.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/metricas/relatorios/RELATORIO_MULTIMODAL.md). Reprodução: `python -m metricas.agentes.multimodal.runner --modo real --com-perguntas --nome ollama_qwen35`.

- **Atingidas:** contrato válido em 100%; F1 por campo de 85,4%; evidência válida no documento em 99,5%; alucinação de 0,3%; abstenção segura em arquivos ilegíveis e recusa fora do material em 100%.
- **Abaixo da meta:** texto extraído (ANLS de 57,5%), datas exatas (80,7%), taxa e recall de confirmação, queda de robustez com imagem degradada (16,5 pontos), latência p95 de extração (30,2 s contra 15 s) e, nas perguntas sobre o material, citação exata (87,5%) e fidelidade (81,2%). O relatório aponta a causa de cada uma.

## Communication

Fonte: [`communication_relatorio_final.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/metricas/relatorios/communication_relatorio_final.md). Escolha do modelo em [`communication_relatorio.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/experimentos/modelos/communication_relatorio.md).

- Fidelidade ao plano, horários inventados (0), citações válidas e tom pela regra no alvo; adequação do tom pelo juiz de 0,98; clareza (Flesch-PT) de 69,5; latência p95 de 8,0 s.
- Abaixo da meta: faithfulness pelo juiz, 0,77 contra 0,9.
- As métricas de fidelidade ao plano e de tom pela regra valem 1,0 por construção (o plano é montado por código e o tom sai de uma regra); servem como teste de regressão, não como medida do modelo.
