# ADR-0011: Ingestão em arquitetura medalhão no Databricks

- **Status:** Aceita
- **Origem:** [Ingestão](../plataforma/ingestao.md); [Medalhão no Databricks](../plataforma/medalhao-databricks.md); épico [7] do repositório da plataforma

## Contexto

A base curada da semana 2 tinha 20 artigos. A meta passou a milhares de PDFs científicos de acesso aberto, com licença verificada, deduplicação, linhagem e exclusão em cascata. Processar isso na máquina de cada pessoa do grupo não escala, e a API não pode depender de um serviço remoto para responder.

## Decisão

- **Bronze**, no repositório da plataforma: coleta nas APIs científicas, fila em Postgres local (serviço `db`, imagem `pgvector/pgvector:pg17`), download e validação do PDF, envio ao Volume e à tabela `studybuddy.bronze.documentos_brutos`.
- **Prata e ouro**, em notebooks no Databricks: extração com Docling, limpeza, chunking por seção e manifestos versionados, com portões de qualidade entre as camadas.
- **Publicação**: `python -m ingestao publicar` baixa a versão aprovada da ouro, gera os embeddings com `bge-m3` no Ollama e grava uma versão nova em `rag.chunks`, no Postgres com pgvector; um portão de regressão compara com a versão ativa antes de trocar o ponteiro `rag.publicacao_ativa`, com `rollback`.

## Alternativas Consideradas

- **Tudo local, em Parquet e DuckDB:** abandonado; o volume e a extração com Docling pesam demais em notebook pessoal.
- **API consultando o Databricks a cada pergunta:** latência e dependência de rede; a API lê só o índice local.
- **Vetores no ChromaDB:** foi a primeira versão desta decisão, com o ponteiro em um arquivo `ativa.json`. Os vetores passaram para o pgvector com a migração de banco (PRs #172 e #175), que substituiu a [ADR-0002](0002-chromadb-local.md).

## Consequências

- Linhagem e exclusão em cascata ficam no Unity Catalog.
- A API sobe sem Databricks; uma versão ruim da ouro não chega ao índice por causa do portão.
- O job da prata processa um lote limitado por noite, então a prata pode ficar atrás da bronze por alguns dias.
