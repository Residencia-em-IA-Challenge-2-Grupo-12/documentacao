# Decisões de Arquitetura (ADR)

Registro das decisões técnicas relevantes do projeto, no formato ADR (*Architecture Decision Record*): contexto, decisão, alternativas e consequências.

As ADRs abaixo foram escritas a partir da documentação já existente (mecanismo RAG, requisitos e premissas do [pacote de definição](../definicao-do-projeto/index.md)). Nenhuma decisão foi inventada: quando a documentação não registra uma alternativa ou uma consequência, isso é dito na própria ADR.

## Índice

| ADR | Decisão | Status |
|:---|:---|:---|
| [ADR-0001](0001-rag-em-dois-pipelines.md) | RAG com ingestão offline separada da consulta online | Aceita |
| [ADR-0002](0002-chromadb-local.md) | ChromaDB local embutido como banco vetorial | Substituída: a persistência foi para PostgreSQL + pgvector (PRs #172 e #175 do studybuddy) |
| [ADR-0003](0003-chunking-recursivo-500-50.md) | Segmentação recursiva com `chunk_size=500` e `chunk_overlap=50` | Aceita |
| [ADR-0004](0004-embeddings-agnosticos-com-fallback.md) | Embeddings agnósticos a provedor, com fallback offline | Substituída em parte pela ADR-0009 |
| [ADR-0005](0005-grounding-estrito-e-rastreabilidade.md) | Respostas com grounding estrito e rastreabilidade de fontes | Aceita |
| [ADR-0006](0006-aplicacao-web-responsiva.md) | Aplicação web responsiva com Web Push | Aceita, com ponto em aberto |
| [ADR-0007](0007-google-calendar-somente-leitura.md) | Integração com Google Calendar somente leitura | Substituída em parte pela [ADR-0008](0008-escrita-agenda-writegate.md) |
| [ADR-0008](0008-escrita-agenda-writegate.md) | Escrita na agenda com WriteGate e aprovação do estudante | Aceita |
| [ADR-0009](0009-modelos-locais-no-ollama.md) | Modelos de linguagem e embeddings locais no Ollama | Aceita (com emenda para ProvedorLLM DI em dev/eval) |
| [ADR-0010](0010-orquestracao-pelo-maestro.md) | Orquestração multiagente pelo Maestro, em código | Aceita |
| [ADR-0011](0011-medalhao-no-databricks.md) | Ingestão em arquitetura medalhão no Databricks | Aceita |
| [ADR-0012](0012-autenticacao-e-isolamento.md) | Autenticação por sessão e isolamento por estudante | Aceita |
| [ADR-0013](0013-arquitetura-em-camadas.md) | Arquitetura em camadas do backend, com regra de dependência verificada no CI | Aceita |
| [ADR-0014](0014-sessao-e-agendador-do-maestro.md) | Sessão da conversa no Postgres e agendador no processo da API | Aceita |
| [ADR-0015](0015-corpus-equilibrado-de-teste.md) | Corpus de teste fixo e equilibrado, com 20 artigos por tema | Proposta |

## Status possíveis

- **Proposta:** em discussão, ainda não validada pelo grupo.
- **Aceita:** adotada e refletida na documentação ou no código.
- **Substituída:** trocada por outra ADR (indicar qual).

## Como criar uma nova ADR

1. Copie o [modelo](modelo.md) para `NNNN-titulo-curto.md`, com o próximo número da sequência.
2. Preencha todas as seções; use "não registrado" quando a informação não existir em vez de supor.
3. Inclua a ADR no índice acima e no `nav` do `mkdocs.yml`.
4. Não apague ADRs antigas: marque como **Substituída** e aponte a nova.

## Decisões ainda sem ADR

- hospedagem fora da máquina local (hoje a aplicação roda com `make up` numa máquina com o Ollama; há uma [proposta](../plataforma/producao-e-cicd.md#estratégia-de-deploy-proposta) e um [estudo de cenários](../plataforma/estudo-de-producao.md));
- notificações por Web Push ([RNF11](../requisitos/requisitos-nao-funcionais.md#RNF11)), ainda não implementadas;
- qual superfície HTTP fica: a web usa `/fluxo/*`, e `/api/v1/*` também está implementada.
