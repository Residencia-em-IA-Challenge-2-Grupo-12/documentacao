# Custos e Construir ou Comprar

Quanto custa rodar o StudyBuddy com modelos locais, quanto custaria com uma API paga e por que cada parte foi construída ou comprada.

!!! info "Estado"
    - **Medido:** memória, velocidade, tempo de resposta e tokens por chamada.
    - **Estimado:** custo por mês. As premissas estão na página e podem ser trocadas.
    - **Preços de API:** consultados em 2026-12-11 nas páginas da OpenAI e do Google, que não mostram data de atualização. Confira antes de usar em orçamento.

## Resumo

- Em API, um estudante custaria de US$ 0,05 a US$ 0,20 por mês; cem estudantes, de US$ 5 a US$ 20.
- Com esse volume, **o modelo local não é mais barato**. Ele foi escolhido por privacidade e por não ter custo por chamada na avaliação ([ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md)).
- O limite da operação local é a memória: usar três modelos de texto diferentes faz o Ollama trocar de modelo no meio da resposta.

## Hardware

| Item | Valor |
| :-- | :-- |
| Memória mínima | 16 GB |
| Disco para todos os modelos | cerca de 31 GB |
| Máquina de referência dos experimentos | Apple M4, 24 GB de memória unificada |
| Também usadas | notebook com RTX 4050 de 6 GB e 15,7 GB de RAM (multimodal); Linux x86_64 (Maestro) |

### Memória por modelo {: #memoria-por-modelo }

Cada modelo carregado sozinho. Fonte: [`diversidade/velocidade.json`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/experimentos/modelos/diversidade/velocidade.json), que não registra o hardware.

| Modelo | Uso padrão | Memória (GB) | Tokens/s | Carga (s) |
| :-- | :-- | --: | --: | --: |
| `qwen3:4b-q8_0` | Maestro, guardrails | 5,1 | 48,0 | 4,1 |
| `qwen3:8b` | assistente, Triagem, Communication | 5,6 | 40,5 | 2,3 |
| `llama3.1:8b` | Analysis, Research | 5,3 | 42,3 | 3,3 |
| `qwen3.5:4b` | multimodal | 3,1 | 64,8 | 4,4 |
| `phi4-mini` | reserva dos guardrails | 3,1 | 77,4 | 3,1 |
| `gemma4:e4b` | áudio, reserva do multimodal | 0,3 (a) | 83,9 | 5,4 |
| `gemma3:12b` | juiz dos experimentos | 8,1 | 11,8 | 6,6 |

(a) O Ollama informa 0,3 a 0,4 GB em duas máquinas e 11 GB no Apple M4. O arquivo tem 6,6 GB em disco. Para dimensionar, use 11 GB.

A memória do `bge-m3` não foi registrada nos experimentos.

### Quantos modelos carregar

Tempo de uma pergunta e de um plano, conforme a quantidade de modelos de texto. Mesma fonte.

| Combinação | Pergunta (s) | Plano (s) | Tempo só de carga (s) | Cargas |
| :-- | --: | --: | --: | --: |
| Atual: três modelos | 31,9 | 36,3 | 25,2 | 21 |
| `qwen3:4b-q8` e `qwen3:8b` | 29,2 | 34,4 | 19,0 | 18 |
| Só `qwen3:8b` | 18,7 | 29,2 | 0 | 2 |
| Só `llama3.1:8b` | 17,5 | 27,2 | 0 | 2 |
| Só `qwen3.5:4b` | 11,1 | 17,3 | 0 | 2 |
| Só `gemma4:e4b` | 9,3 | 13,0 | 0 | 2 |

Padronizar em um modelo cortaria de 20% a 71% do tempo. Essa medição é só de velocidade. A qualidade de cada agente com o modelo único precisa ser medida antes da troca ([Escolha de Modelos](../pesquisa/escolha-de-modelos.md)).

## Tokens por operação

Média das 62 chamadas gravadas em `auditoria.chamadas_llm` em uma sessão de uso local, em 2026-12-10. É uma amostra pequena e serve como ordem de grandeza.

| Agente | Chamadas | Tokens de entrada | Tokens de saída |
| :-- | --: | --: | --: |
| Guardrails | 10 | 2.069 | 62 |
| Triagem | 9 | 494 | 136 |
| Gerador (resposta do assistente) | 9 | 1.669 | 477 |
| Analysis (por material) | 25 | 991 | 155 |
| Communication | 9 | 1.590 | 101 |

| Operação | Composição | Entrada | Saída |
| :-- | :-- | --: | --: |
| Pergunta ao assistente | guardrails, Triagem e gerador | 4.232 | 675 |
| Plano sem texto livre | 2,78 chamadas do Analysis e uma do Communication | 4.345 | 532 |

A classificação de intenção do Maestro, mais nova que essa amostra, não está somada.

## Custo com API paga

```text
custo = (tokens de entrada x preço de entrada + tokens de saída x preço de saída) / 1.000.000
```

Premissa de uso por estudante: 60 perguntas e 8 planos por mês, a validar no piloto.

| Modelo | Preço por 1 mi de tokens (entrada / saída) | Por pergunta | Por plano | 1 estudante/mês | 100 estudantes/mês |
| :-- | :-- | --: | --: | --: | --: |
| Gemini 2.5 Flash-Lite | US$ 0,10 / 0,40 | US$ 0,0007 | US$ 0,0007 | US$ 0,05 | US$ 4,68 |
| GPT-4o mini | US$ 0,15 / 0,60 | US$ 0,0010 | US$ 0,0010 | US$ 0,07 | US$ 7,02 |
| Gemini 3.5 Flash-Lite | US$ 0,30 / 2,50 | US$ 0,0030 | US$ 0,0026 | US$ 0,20 | US$ 19,85 |

Preços: [OpenAI](https://platform.openai.com/docs/pricing) e [Google](https://ai.google.dev/gemini-api/docs/pricing), sem impostos, câmbio, cache ou lote.

A [avaliação da Semana 3 com o Gemini](../pesquisa/semana3/comparacao-api-gemini.md) registrou menos de US$ 0,0003 por consulta. O número era menor porque cada consulta usava cerca de 826 tokens, com uma única chamada. O pipeline atual faz três chamadas e usa cerca de 4.900.

## Custo local

```text
custo mensal = preço da máquina / meses de uso + energia (kWh x tarifa)
```

| Medida | 1 estudante | 100 estudantes |
| :-- | --: | --: |
| Tempo de geração por mês (60 x 41,7 s e 8 x 36,3 s) | 47 min | 78 h |
| Energia, supondo 100 W durante a geração | 0,08 kWh | 7,8 kWh |
| Parte do mês com a máquina gerando | 0,1% | 11% |

- **A máquina domina o custo.** Amortizada em 36 meses, ela só empata com a API, para 100 estudantes, se custar entre US$ 168 e US$ 715.
- **O limite é o pico, não a média.** Se vários estudantes perguntam ao mesmo tempo, as gerações entram em fila e a espera se soma.
- O preço da máquina e a tarifa de energia não estão fixados aqui. A potência de 100 W é uma hipótese; não foi medida.

## Databricks

| | Free Edition (usada) | Paga |
| :-- | :-- | :-- |
| Custo | zero | por DBU consumida |
| Prata, com Docling | 28 a 42 min por 100 PDFs | o mesmo tempo, sem a cota diária |
| Ouro | cerca de 3 s por 100 PDFs | o mesmo |
| Limite diário configurado | 50 PDFs, de 14 a 21 min | não se aplica |
| Embeddings | fora do Databricks, no Ollama, zero DBU | a mesma escolha vale |

Com 50 PDFs por dia, a meta de 10 mil artigos levaria cerca de 200 dias só na prata. Esse é o motivo mais provável para pagar. O preço da DBU não pôde ser confirmado nesta consulta e fica como **não registrado**. As medições estão em [Medalhão no Databricks](medalhao-databricks.md).

## Construir ou comprar

| Parte | Decisão | Motivo | O que mudaria a decisão |
| :-- | :-- | :-- | :-- |
| LLM | modelo aberto, rodando localmente | sono, humor e rotina não saem do ambiente; avaliação em lote sem custo por chamada | muitos usuários simultâneos, ou consentimento e contrato que permitam a API |
| Embeddings | `bge-m3` local | Hit@3 de 1,00 no gabarito; o corte do porteiro depende dele | outro modelo vencer no gabarito, com recalibração |
| Banco vetorial | Postgres com pgvector, de código aberto | um banco só para dados e vetores; isolamento por linha | milhões de trechos ou latência acima da meta |
| Orquestração dos agentes | construída, em código | ordem, limites e aprovação do plano precisam ser previsíveis ([ADR-0010](../decisoes/0010-orquestracao-pelo-maestro.md)) | fluxos que mudem com frequência |
| Regras do plano (Analysis e Validation) | construídas | é o diferencial do produto e não pode depender de LLM | nada previsto |
| Guardrails | regras próprias e modelo local | os modelos prontos (Llama Guard 3) falharam nos casos sutis em português | um serviço que passe no mesmo conjunto de testes |
| Leitura de PDF e imagem | `pypdf` e modelo local | o arquivo do estudante não sai do ambiente | a meta de 15 s no p95 continuar sem ser atingida |
| Extração dos artigos | Docling no Databricks | mais que o dobro de tabelas do GROBID; roda sem servidor extra | cota insuficiente |
| Autenticação | construída, com login Google opcional | escopo pequeno; consentimento e exclusão ligados à conta | recuperação de senha, segundo fator ou login institucional |
| Hospedagem | máquina local; VM com GPU proposta | fase de projeto | início do piloto ([Produção e CI/CD](producao-e-cicd.md)) |

## Limitações

- Os tokens vêm de uma sessão de uso, e não de estudantes reais.
- O volume por estudante é uma premissa.
- Nenhum modelo de API foi avaliado com o gabarito de 28 perguntas. A comparação é de custo, e não de qualidade.
- Os tempos vêm de máquinas diferentes: 41,7 s por pergunta no Apple M4 e 36,3 s por plano em outra máquina.
