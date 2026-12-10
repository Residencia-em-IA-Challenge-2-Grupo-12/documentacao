# Arquitetura da Solucao — Pipeline RAG

!!! note "Estado atual (dezembro de 2026)"
    Embeddings com `bge-m3` e geração com `qwen3:8b`, ambos locais no Ollama ([ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md)); recuperação com `k = 5` e porteiro de distância. A persistência vetorial saiu do ChromaDB e foi para o PostgreSQL 17 com pgvector (`rag.chunks`, índice HNSW por L2; [ADR-0002](../decisoes/0002-chromadb-local.md), substituída). A base vem da ingestão em medalhão ([Ingestão](../plataforma/ingestao.md)). O RAG agora é uma parte da aplicação: ver [Arquitetura da Aplicação](../plataforma/arquitetura.md).

Esta pagina descreve a arquitetura tecnica do mecanismo RAG (*Retrieval-Augmented Generation*) desenvolvido para a orientacao de rotinas de estudo e preparacao técnica.

---

## 1. Visao Geral

O sistema desacopla o processo de indexacao e preparacao de dados do processo de consulta e sintese em tempo real:

1. **Pipeline de Ingestao (Offline / Batch):** Leitura de documentos brutos, normalizacao de texto, particionamento semantico (*chunking*), enriquecimento de metadados, calculo de vetores densos (*embeddings*) e gravacao indexada no banco vetorial. [implementado]
2. **Pipeline de Recuperacao e Inferencia (Online / Real-time):** Conversao da pergunta do usuario em vetor denso, recuperacao dos fragmentos mais proximos via distancia Euclidiana ($L_2$), montagem de prompt contextualizado com regras estritas de *grounding*, e geracao de resposta auditavel via LLM. [implementado e testado]

---

## 2. Diagrama de Arquitetura

O diagrama abaixo ilustra o fluxo de dados entre os componentes do sistema:

```mermaid
flowchart TD
    subgraph Ingestao ["1. Pipeline de Ingestao e Indexacao (Batch)"]
        A["20 Artigos Cientificos em ./data"] --> B["Carregadores TextLoader e PyPDFLoader"]
        B --> C["RecursiveCharacterTextSplitter (chunk_size=500, overlap=50)"]
        C --> D["Enriquecimento de Metadados (source, chunk_id, topic)"]
        D --> E["Modelo de Embeddings (bge-m3 no Ollama)"]
        E --> F[("PostgreSQL + pgvector (rag.chunks)")]
    end

    subgraph Recuperacao ["2. Recuperacao e Geracao Fundamentada (Online)"]
        G["Consulta da Persona (Lucas, Lisa, Bob)"] --> H["Geracao de Embedding da Consulta"]
        H --> I["Retriever Top-K=3 (Similaridade L2)"]
        F -.->|Busca Vetorial| I
        I --> J["Chunks Relevantes + Metadados de Origem"]
        J --> K["Prompt Estruturado com Restricao Estrita"]
        G --> K
        K --> L["LLM local (qwen3:8b no Ollama, temp=0.0)"]
        L --> M["Resposta Sintetizada Fundamentada"]
    end

    subgraph Auditoria ["3. Camada de Rastreabilidade"]
        I -.->|Extracao de Fontes| N["Evidencias: Artigos Citados e Chunks Auditados"]
        M -.-> N
    end
```

---

## 3. Especificacao dos Componentes

### 3.1. Base de Conhecimento Curada

- **Status:** Implementado.
- **Localizacao:** Diretorio `./data/` do projeto principal.
- **Composicao:** 20 artigos cientificos em formato `.txt`, organizados em 4 blocos tematicos:
  1. *Retencao e Neurociencia:* Karpicke & Roediger (2008), Cepeda et al. (2006), Rohrer & Taylor (2007), Sweller (2005) e Walker (2009).
  2. *Foco e Produtividade:* Newport (2016), Leroy (2009), Gollwitzer (1999), Allen & Pozen (2012) e Cirillo (2006).
  3. *Comportamento e Procrastinacao:* Steel (2007), Flett & Hewitt (2002), Wood & Rünger (2016), Baumeister et al. (1998) e Bandura (1977).
  4. *Planejamento Autodidata e Editais:* Box et al. (1987), Meirelles & Perez (2015), Thomas (2000), Martins & Silveira (2020) e Gleick & Goodstein (1992).

### 3.2. Camada de Ingestao e Segmentacao

- **Status:** Implementado.
- **Carregadores:** `TextLoader` com decodificacao UTF-8 tolerante a erros e `PyPDFLoader` para suporte a documentos complementares em PDF.
- **Segmentador:** `RecursiveCharacterTextSplitter` configurado com `chunk_size = 500` caracteres e `chunk_overlap = 50` caracteres (10% de margem).

### 3.3. Persistencia Vetorial (PostgreSQL + pgvector)

- **Status:** Implementado.
- **Engine:** PostgreSQL 17 com a extensao pgvector, tabela `rag.chunks` (migracao `scripts/sql/rag/001_schema_rag.sql`), versao padrao `residencia_ia_semana2`. A versao em uso e apontada por `rag.publicacao_ativa`.
- **Indice Vetorial:** HNSW (*Hierarchical Navigable Small World*) com `vector_l2_ops`; a busca usa a distancia Euclidiana ao quadrado, na mesma escala do `tau` do porteiro.
- **Idempotencia:** `make indice` grava com IDs deterministicos e remove os trechos que sairam da base, evitando fragmentos duplicados em execucoes repetidas.
- **Historico:** nas semanas 2 e 3 a persistencia era o ChromaDB local em `./chroma_db`; os experimentos dessas paginas foram feitos nele.

### 3.4. Camada de Recuperacao e Chain RAG

- **Status:** Implementado e testado.
- **Orquestracao:** LangChain Expression Language (LCEL) com execucao paralela (`RunnableParallel`) para manter os documentos recuperados e a pergunta no dicionario de saida.
- **Retriever:** Configuracao de `similarity_search_with_score` com parametro `k = 5` (`TOP_K`), seguida do porteiro de distancia.
- **Politica de Grounding:** Prompt restritivo de sistema com temperatura `0.0`. Caso o contexto seja insuficiente, o modelo emite a recusa padrao: *"Nao encontrei informacoes suficientes na base de conhecimento para responder a essa pergunta."*

### 3.5. Auditoria e Rastreabilidade

- **Status:** Implementado e verificado.
- A formatacao de contexto injeta explicitamente `[Fonte: <arquivo> | Chunk ID: <id>]`, permitindo verificar diretamente o documento e o paragrafo exato de onde o LLM derivou cada afirmacao.

---

!!! info "Decisao Arquitetural: de ChromaDB para pgvector"
    Nas semanas 2 e 3 optou-se pelo ChromaDB embutido no processo Python, por dispensar servidores e manter a execucao reproduzivel localmente ([ADR-0002](../decisoes/0002-chromadb-local.md)). Com a aplicacao multiusuario, a base cientifica, os materiais de cada estudante e a auditoria passaram para o PostgreSQL com pgvector, ja usado pela ingestao (PRs #172 e #175 do repositorio da plataforma). A ADR-0002 esta marcada como substituida.
