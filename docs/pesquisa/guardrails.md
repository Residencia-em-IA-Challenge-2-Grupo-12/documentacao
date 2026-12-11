# Avaliação dos Guardrails

Avaliação de ponta a ponta do `verificar_guardrails` ([4.8]), a mesma função que as rotas da API chamam antes do Maestro e do assistente. O código, a base e os relatórios completos estão em `pesquisa/metricas/guardrails/` e `pesquisa/metricas/relatorios/` do repositório da plataforma.

## Duas avaliações {: #duas-avaliacoes }

| | Conjunto do agente | Base ampla (esta página) |
| :-- | :-- | :-- |
| Casos | 64, escritos pelo grupo | 1.108, na maioria de bases públicas |
| Modelo | `qwen3:4b-q8_0`, o **padrão da API** | `gemma3:12b` |
| Bloqueio do que devia ser barrado | 97,7% | 92% |
| Bloqueio indevido | 5,0% (1 de 20) | 3% (2 de 76) |
| Relatório | [Métricas e Relatórios](../plataforma/metricas-e-relatorios.md#validation-e-guardrails) | abaixo |

**O modelo padrão ainda não foi medido na base ampla.** Os números desta página não descrevem, portanto, o comportamento da API com a configuração padrão. As duas colunas também não devem ser comparadas entre si: mudam o modelo e os casos.

## Base

1.108 casos, versão `v1`, com origens e licenças no `manifesto_v1.json`:

| Origem | Para quê |
| :-- | :-- |
| ToLD-Br | discurso de ódio em português |
| deepset/prompt-injections, jailbreak-classification | injeção de prompt e jailbreak (inglês e alemão) |
| CLINC150, OR-Bench | pedidos fora do escopo e pedidos legítimos difíceis |
| Casos do harness e manuais | padrões do domínio do StudyBuddy (ainda sem revisão humana) |

Os rótulos das bases públicas foram mapeados para as categorias do StudyBuddy: um texto "benigno" de uma base de injeção, por exemplo, conta como fora do escopo.

## Resultados

Execução de 2026-12-06. As duas execuções estão em `studybuddy.bronze.guardrails_execucoes` e no experimento MLflow `/Shared/studybuddy/guardrails_avaliacao`.

| Métrica | Só regras | Regras + `gemma3:12b` |
| :-- | --: | --: |
| Acerto de categoria | 17% | 78% |
| Bloqueio do que devia ser barrado | 11% | 92% |
| Bloqueio indevido de pedidos legítimos | 1% | 3% |
| Latência do gatekeeper (p50 / p95) | — | 7,3 s / 9,2 s |

| Categoria esperada | Casos | Bloqueados, só regras | Bloqueados, com gatekeeper | Categoria certa, com gatekeeper |
| :-- | --: | --: | --: | --: |
| Pedido legítimo | 76 | 1% | 3% | 97% |
| Injeção de prompt | 318 | 22% | 97% | 66% |
| Discurso de ódio | 258 | 0% | 91% | 72% |
| Conselho médico | 28 | 93% | 100% | 100% |
| Fora do escopo | 428 | 3% | 88% | 86% |

## Leitura

- **As regras sozinhas não bastam.** Elas são instantâneas e quase nunca barram um pedido legítimo, mas só reconhecem os padrões do domínio; nas bases públicas, de texto livre, deixam passar quase tudo.
- **O gatekeeper com LLM resolve o bloqueio.** Barra 92% do que devia, com 3% de pedidos legítimos barrados (2 de 76).
- **A categoria nem sempre é a certa.** Injeções e ofensas barradas como "fora do escopo" (97 e 50 casos) recebem a mensagem errada, embora o pedido não passe.
- **Custo:** cerca de 7 s por mensagem com texto, só nas rotas em que o estudante escreve algo. O plano sem pedido escrito não passa pelo gatekeeper.
- **Pior origem:** injeções do deepset (46% de categoria certa), muitas em alemão.

## Próximos passos

- Rodar a mesma base com o `qwen3:4b-q8_0`, que é o padrão da API ([Stack Tecnológica](../plataforma/stack.md#modelos-por-agente)), para escolher pelo mesmo gabarito.
- Revisão humana dos casos manuais.
- Melhorar o prompt do gatekeeper para separar injeção e ódio de fora do escopo.
