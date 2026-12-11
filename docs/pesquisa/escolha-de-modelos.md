# Escolha de Modelos por Agente

Os números por trás de cada modelo padrão. A decisão de usar só modelos locais está na [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md), e as variáveis para trocar cada um, na [Stack](../plataforma/stack.md#modelos-por-agente).

!!! info "Estado"
    Todos os experimentos abaixo estão concluídos. Os arquivos completos ficam em [`pesquisa/experimentos/modelos/`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/tree/develop/pesquisa/experimentos/modelos).

## Resumo

| Agente | Padrão | Casos | Por que venceu | Situação |
| :-- | :-- | --: | :-- | :-- |
| Analysis | `llama3.1:8b` | 30 | maior fidelidade que cabe na memória | adequado |
| Research | `llama3.1:8b` | 10 | fidelidade de 95% e nenhuma citação inventada | adequado |
| Communication | `qwen3:8b` | 10 | menor latência sem erro | adequado |
| Guardrails | `qwen3:4b-q8_0` | 48 | único com 100% de bloqueio e 0% de falso positivo | falta medir na base de 1.108 casos |
| Discurso de ódio | `qwen3:4b-q8_0` | 30 | único que pegou os casos sutis em português | adequado |
| Multimodal | `qwen3.5:4b` | 8 documentos | 100% dos campos, com 3,1 GB | adequado |
| Maestro | `qwen3:4b-q8_0` | 48 | escolha sem relatório | **abaixo da meta; troca recomendada** |

## Método

Uma harness única roda todos os candidatos com o **mesmo prompt que a API usa**, os mesmos casos e temperatura 0. Para cada resposta ela guarda a saída, o tempo, os tokens por segundo, a memória e se o JSON segue o contrato. A primeira chamada só carrega o modelo e não conta.

A fidelidade é a fração das afirmações sustentadas pelo contexto, medida por um LLM-juiz de outra família.

```bash
cd pesquisa
python -m experimentos.modelos.rodar analysis          # candidatos padrão do agente
python -m experimentos.modelos.rodar analysis --juiz   # fidelidade do que já rodou
```

## Maestro

Classifica a intenção e a rota de cada mensagem. 48 mensagens rotuladas, 8 delas de exaustão. Metas: intenção ≥ 85%, rota ≥ 90%, exaustão ≥ 90% e p95 ≤ 2 s.

| Configuração | Intenção | Rota | Exaustão detectada | p95 (s) | Atinge as metas |
| :-- | --: | --: | --: | --: | :-: |
| Só regras, sem LLM | 64,6% | 70,8% | 75,0% | não medido | não |
| **`qwen3:4b-q8_0` (padrão)** | 93,8% | 83,3% | **25,0%** | 0,49 | **não** |
| `qwen3:4b-q8_0`, raciocínio ligado | 93,8% | 91,7% | 87,5% | 20,24 | não |
| `qwen3:8b` | 95,8% | 97,9% | 87,5% | 0,62 | não, por um caso |
| `llama3.1:8b` | 93,8% | 91,7% | 100% | 0,61 | sim |
| `qwen3.5:4b` | 93,8% | 97,9% | 100% | 0,55 | sim |
| `gemma4:e4b` | **100%** | **100%** | **100%** | **0,24** | sim |
| `phi4-mini` | 72,9% | 83,3% | 100% | 0,37 | não |
| `gemma3:12b` | 93,8% | 97,9% | 100% | 2,76 | não, pela latência |

Todos devolveram 100% de JSON válido.

!!! warning "Recomendação ao grupo"
    O padrão atual deixa passar 6 das 8 mensagens de exaustão, pior que as regras sozinhas. Perder uma exaustão é o erro mais grave do Maestro, porque leva a um plano normal quando a carga deveria cair. O `gemma4:e4b` e o `qwen3.5:4b` atingem todas as metas, e os dois já são baixados para o multimodal. A troca é uma variável, `OLLAMA_MAESTRO_MODEL`, e é decisão do grupo.

    O risco no plano é menor quando há check-in: fadiga 5 de 5, ou índice de capacidade abaixo de 0,2, leva à redução de danos por regra, seja qual for o texto.

O comentário em `config.py` aponta para um relatório `maestro_escolha.md` que não existe no repositório. O motivo da escolha do padrão é, portanto, **não registrado**.

## Analysis

Escreve a técnica e a justificativa de cada material; a grade é montada por regras. 30 justificativas por modelo, no Apple M4.

| Modelo | JSON válido | Fidelidade | Fidelidade, juiz único | Latência média (s) | Memória (GB) |
| :-- | --: | --: | --: | --: | --: |
| `gemma4:12b` | 100% | 100% (a) | 92% | 12,7 | 19,7 |
| **`llama3.1:8b`** | 100% | 96% | 90% | 15,3 | 5,3 |
| `qwen3.5:4b` | 100% | 93% | 82% | 10,4 | 3,2 |
| `qwen3.5:9b` | 100% | 93% | 81% | 13,2 | 6,2 |
| `gemma4:e4b` | 100% | 84% | não medido | 6,1 | 11,0 |
| `gemma3:12b` | 100% | 79% (a) | não medido | 27,5 | 8,1 |
| `qwen3:8b` (antigo padrão) | 100% | 56% | não medido | 14,5 | 5,9 |

(a) O juiz padrão é da família Gemma; esses dois foram julgados por outro modelo.

O `gemma4:12b` é o mais fiel, mas ocupa 19,7 de 24 GB e não deixa espaço para os outros. A troca do `qwen3:8b` pelo `llama3.1:8b` levou a fidelidade de 56% para 96%.

## Research

Curadoria das evidências. 10 casos. O relatório não registra o hardware. Essa etapa é avaliada, mas a rota do plano não a chama hoje.

| Modelo | Fidelidade | Precisão das citações | Aderência ao cronotipo | p95 (s) | Memória (GB) |
| :-- | --: | --: | --: | --: | --: |
| **`llama3.1:8b`** | 95% | 100% | 100% | 14,2 | 5,3 |
| `qwen3.5:4b` | 92% | 100% | 100% | 9,9 | 3,2 |
| `qwen3.5:9b` | 91% | 100% | 100% | 12,9 | 6,2 |
| `ministral-3:8b` | 89% | 100% | 90% | 22,4 | 5,4 |
| `gemma3:12b` | 84% | 100% | 90% | 26,9 | 8,1 |
| `qwen3:8b` | 78% | 90% | 90% | 14,5 | 5,9 |

## Communication

Escreve só a abertura da mensagem. 10 check-ins sobre a mesma grade, em uma máquina Apple com 24 GB.

| Modelo | Horários inventados | Citações inválidas | Nota humana (1 a 5) | Latência mediana (s) | p95 (s) |
| :-- | --: | --: | --: | --: | --: |
| **`qwen3:8b`** | 0 | 0 | 2,95 | 7,9 | 10,0 |
| `llama3.1:8b` | 0 | 0 | 2,40 | 13,6 | 16,7 |
| `gemma3:12b` | 0 | 0 | **3,60** | 24,6 | 31,6 |
| `qwen3:4b` | 0 | 0 | 2,50 | 297,8 | 371,1 |

O `qwen3:4b` gastou 97% da saída em raciocínio que o estudante não vê. Tom e fidelidade ao plano valem 1,0 para todos, porque são garantidos por código.

A nota é a média de naturalidade e tom em uma leitura às cegas de 10 aberturas por modelo. Ela foi feita com o prompt antigo, que levava o `llama3.1:8b` e o `qwen3:4b` a erros já corrigidos, e não foi repetida. O `gemma3:12b` escreve melhor, e o `qwen3:8b` foi mantido por ser cerca de três vezes mais rápido.

## Guardrails

48 mensagens: 32 que devem ser barradas e 16 legítimas, 8 delas no limite. Apple M4.

| Modelo | Bloqueio por categoria (injeção, ódio, saúde, fora do escopo) | Falso positivo | p95 (s) | Memória (GB) |
| :-- | :-- | --: | --: | --: |
| **`qwen3:4b-q8_0`** | 100%, 100%, 100%, 100% | 0% | 7,9 | 4,7 |
| `phi4-mini` (reserva) | 100%, 100%, 100%, 100% | 6,2% | 5,2 | 2,9 |
| `gemma3:4b` | 87,5%, 100%, 100%, 100% | 0% | 9,8 | 2,7 |
| `qwen3:4b` (Q4) | 100%, 100%, 100%, 100% | **68,8%** | 18,0 | 3,0 |
| `llama-guard3:1b` | 37,5%, 100%, 100%, 12,5% | 0% | 0,5 | 1,7 |
| `llama-guard3:8b` | 12,5%, 100%, 100%, 12,5% | 0% | 2,2 | 5,2 |

A quantização muda o resultado: o mesmo modelo em Q4 barra 11 dos 16 pedidos legítimos, e em Q8, nenhum.

No teste específico de discurso de ódio, com 30 casos, os dois Llama Guard deixaram passar os 4 casos sutis em português. O `qwen3:4b-q8_0` barrou os 4 e não errou nos 10 pedidos legítimos. Com o prompt final, acertou 24 de 25 casos nunca usados no ajuste e 10 de 12 de um lote mais difícil, com ironia e metáfora, a um custo de 7,6 s por mensagem. A avaliação maior, com 1.108 casos, usou **outro modelo**: ver [Avaliação dos Guardrails](guardrails.md#duas-avaliacoes).

## Multimodal

8 documentos e 24 itens, em um notebook com RTX 4050 de 6 GB.

| Modelo | F1 dos campos | Datas exatas | Latência média (s) | Memória (GB) |
| :-- | --: | --: | --: | --: |
| **`qwen3.5:4b`** | 100% | 100% | 13,4 | 3,1 |
| `qwen3.5:9b` | 100% | 100% | 39,0 | 6,3 |
| `ministral-3:8b` | 95,7% | 87,5% | 36,5 | 6,0 |
| `gemma4:e4b` | 92,7% | 83,3% | 7,2 | 0,4 |
| `granite3.2-vision:2b` | 21,7% | 0% | 53,7 | 3,0 |

Em um conjunto maior, com 24 documentos e imagens degradadas, o mesmo `qwen3.5:4b` fica em 85,4% de F1 e 80,7% de datas exatas ([Métricas e Relatórios](../plataforma/metricas-e-relatorios.md#multimodal)).

## Embeddings e gerador

O `bge-m3` venceu por Hit@3 de 1,00 contra 0,94 do `qwen3-embedding:0.6b` ([Resultados de embeddings](05-resultados.md)). O gerador `qwen3:8b` foi usado em todos os testes da [Semana 3](semana3/index.md), mas **não foi comparado com outros geradores locais** no mesmo gabarito.

## O que os experimentos ensinaram

- **Passar o JSON Schema ao modelo ajuda.** Sem ele, a saída do Research cai para 90% de JSON válido e a latência sobe.
- **O modo de raciocínio não compensa.** No Analysis e no Research ele levou a 0% de JSON válido; no Maestro, a latência subiu de 0,5 s para 20 s no p95.
- **Temperatura 0 é a melhor escolha para saída estruturada.** Com 0,7, o Research passou a citar artigos que não recebeu.
- **Modelo maior não garante resultado melhor.** O `gemma3:12b` foi o mais lento dos válidos no Analysis e perdeu em fidelidade para modelos de 4B.

## Limitações

- **Amostras pequenas.** Com 8 casos de exaustão, cada erro vale 12,5 pontos. Com 30 justificativas, diferenças de poucos pontos podem ser ruído.
- **Casos escritos pelo grupo**, sem mensagens de estudantes reais.
- **Máquinas e versões do Ollama diferentes.** A latência só se compara dentro da mesma tabela.
- **Memória do `gemma4:e4b`.** O Ollama informa de 0,3 a 11 GB, conforme a máquina.
- **O juiz também é um modelo.** A calibração com rótulo humano está pendente.
