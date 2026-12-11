# Mecanismo RAG — Base de Conhecimento

!!! note "Estado atual (dezembro de 2026)"
    Os modelos são locais no Ollama (`bge-m3` e `qwen3:8b`), ver [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md), e os vetores ficam no PostgreSQL com pgvector. A lista de componentes abaixo traz o estado atual e, entre parênteses, o da semana 2. A visão da aplicação inteira está em [Arquitetura](../plataforma/arquitetura.md).

Esta secao documenta a especificacao tecnica, a arquitetura e as estrategias adotadas no desenvolvimento do primeiro mecanismo de **Retrieval-Augmented Generation (RAG)** do projeto Challenge 2 (Residencia em IA - Grupo 12).

---

## Objetivo da Entrega

Desenvolver um pipeline modular, funcional e auditavel de recuperacao e geracao fundamentada voltado para orientacao de estudos, combate a procrastinacao e preparacao tecnica por editais e trilhas autodidatas.

O foco central desta etapa consiste na **qualidade da recuperacao da informacao**, na **fundamentacao estrita das respostas (*grounding*)** e na **rastreabilidade das fontes citadas**, sem priorizacao de interfaces graficas de usuario nesta fase.

---

## Estado Geral da Implementacao

!!! info "Estado dos Componentes"
    - **Base de Conhecimento:** Implementado. A base padrao de `make indice` tem os 20 artigos curados; a base ampliada vem da [Ingestao](../plataforma/ingestao.md).
    - **Pipeline de Ingestao ETL:** Implementado em `make indice` e no medalhao do Databricks (semana 2: notebook de referencia).
    - **Segmentacao de Texto (Chunking):** Implementado e calibrado (`chunk_size=500`, `chunk_overlap=50`).
    - **Modelos de Embeddings:** `bge-m3` local no Ollama (semana 2: Google Gemini, OpenAI e fallback offline).
    - **Banco Vetorial:** PostgreSQL 17 com pgvector, tabela `rag.chunks`, versao padrao `residencia_ia_semana2` (semana 2: ChromaDB local).
    - **RAG Chain e Grounding:** Implementado, com prompt restritivo, porteiro de distancia e conferencia das citacoes. Testado com as 3 personas e com o gabarito de 28 perguntas ([resultados](../pesquisa/index.md)).

---

## Sumario da Secao

A documentacao do mecanismo RAG esta dividida nos seguintes topicos:

1. [Arquitetura da Solucao](arquitetura.md): Visao geral dos fluxos de ingestao e inferencia, diagrama do sistema e especificacao de cada componente.
2. [Pipeline de Ingestao de Dados](pipeline-ingestao.md): Diagrama de sequencia do ETL, tratamento de excecoes por arquivo e indexacao idempotente.
3. [Estrategias de Chunking e Embeddings](chunking-e-embeddings.md): Justificativas tecnicas dos parametros de segmentacao, modelos vetoriais suportados, metricas de similaridade e validacao pratica com as personas.
