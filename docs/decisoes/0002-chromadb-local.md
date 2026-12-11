# ADR-0002: ChromaDB local embutido como banco vetorial

- **Status:** Substituída. A busca vetorial e toda a persistência da API foram para o PostgreSQL 17 com pgvector (schemas `rag`, `app` e `auditoria`), nos PRs #172 e #175 do repositório studybuddy. O estado atual está em [Arquitetura da Aplicação](../plataforma/arquitetura.md#schemas-do-postgres); esta ADR fica como registro da decisão anterior.
- **Origem:** [Arquitetura da Solução](../mecanismo-rag/arquitetura.md), decisão arquitetural registrada; [Chunking e Embeddings](../mecanismo-rag/chunking-e-embeddings.md)

## Contexto

O mecanismo RAG precisa de armazenamento e busca vetorial. Nesta etapa o objetivo é um pipeline reproduzível localmente, sem custos adicionais de infraestrutura.

## Decisão

Usar o ChromaDB embutido no processo Python, persistido em `./chroma_db`, na coleção `residencia_ia_semana2`. O índice é HNSW com busca por distância euclidiana ($L_2$), e a recuperação usa `similarity_search_with_score` com `k = 3`.

## Estado atual (dezembro de 2026)

- A recuperação usa `k = 5` (`TOP_K`) e um porteiro de distância: trechos acima do corte calibrado não entram no contexto.
- A coleção ativa não é mais fixa: `api/chroma_db/ativa.json` aponta a versão publicada pela ingestão, que pode ser trocada ou revertida sem reiniciar a API ([ADR-0011](0011-medalhao-no-databricks.md)).
- Os materiais enviados por cada estudante ficam numa coleção própria, apagada na exclusão da conta ([ADR-0012](0012-autenticacao-e-isolamento.md)). Isso responde à pergunta sobre [RNF04](../requisitos/requisitos-nao-funcionais.md#RNF04) deixada abaixo.
- O pgvector chegou com o Postgres da ingestão e depois assumiu a busca da API (ver o status acima).

## Alternativas Consideradas

- Servidores ou bancos vetoriais gerenciados em nuvem: descartados nesta etapa por exigirem infraestrutura e gerarem custo. Nenhum produto específico é citado na documentação.

## Consequências

- Execução totalmente local e sem custo de infraestrutura.
- Sem servidor separado, não há compartilhamento entre instâncias nem isolamento por usuário. A documentação não discute como isso se encaixaria em [RNF04](../requisitos/requisitos-nao-funcionais.md#RNF04) em um produto multiusuário.
- A reindexação é idempotente: o pipeline remove IDs já existentes antes de reinserir.
- O nome da coleção carrega o prefixo `semana2`; renomeá-la exige reindexar.
