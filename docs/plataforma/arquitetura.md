# Arquitetura da Aplicação

Visão de alto nível do StudyBuddy como está na `develop` do repositório da plataforma ([studybuddy](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy)), mais a branch `feat/rota-plano` (Maestro, conta e LGPD), com as issues [12.1] e [8.6]. Todas as chamadas a modelos de linguagem vão para modelos locais no Ollama; nenhuma parte do sistema chama serviço externo de IA.

!!! info "Migração em andamento"
    O épico [13] (Study Atlas, branch `feat/migracao-study-atlas`) propõe um contrato `/api/v1/*`, gravação na agenda com aprovação do estudante e outro alocador circadiano. Enquanto o grupo não decidir, esta página descreve o que roda na `develop`.

## Contexto

```mermaid
flowchart LR
    E(["Estudante"]) -->|navegador| W["StudyBuddy Web<br/>Next.js"]
    W -->|HTTP + Bearer| A["StudyBuddy API<br/>FastAPI"]
    A -->|modelos locais| O["Ollama<br/>(host)"]
    A -.->|somente leitura, opcional| G["Google Calendar"]
    I["Ingestão<br/>(CLI)"] -->|bronze| D["Databricks<br/>bronze, prata, ouro"]
    I -->|publicar| A
    F["APIs científicas<br/>Europe PMC, OpenAlex, DOAJ,<br/>Semantic Scholar, Unpaywall"] --> I
```

- O estudante só fala com a web; a web só fala com a API.
- A API nunca consulta o Databricks para responder: ela lê o índice local publicado pela ingestão ([Ingestão](ingestao.md)).
- O Google Calendar é lido, nunca escrito ([ADR-0007](../decisoes/0007-google-calendar-somente-leitura.md)).

## Containers

```mermaid
flowchart TB
    subgraph host["Máquina de execução"]
        subgraph compose["docker compose"]
            WEB["web :3000<br/>Next.js 15 / React 19"]
            API["api :8000<br/>FastAPI + Uvicorn"]
            DB[("db :5433<br/>Postgres 17 + pgvector<br/>fila da bronze")]
            ING["ingestao<br/>(perfil próprio)"]
        end
        OLL["Ollama :11434<br/>fora do Docker"]
        CH[("api/chroma_db<br/>ChromaDB<br/>artigos + materiais")]
        SQ[("api/data<br/>SQLite<br/>estudante, contas, sessões")]
    end
    DBX["Databricks<br/>Unity Catalog"]
    WEB --> API
    API --> OLL
    API --> CH
    API --> SQ
    ING --> DB
    ING --> DBX
    ING -->|publicar| CH
```

| Container | Responsabilidade | Dados |
| :-- | :-- | :-- |
| `web` | Telas da jornada, sessão no navegador, modo mock para desenvolvimento | nenhum dado persistido além do token da sessão |
| `api` | Rotas da jornada, guardrails, agentes, RAG, upload multimodal, conta e LGPD | SQLite em `api/data`, ChromaDB em `api/chroma_db` |
| Ollama | Embeddings (`bge-m3`) e todos os LLMs | modelos em disco |
| `db` | Fila de candidatos e metadados da bronze da ingestão | Postgres com pgvector |
| `ingestao` | Coleta, download, sincronização com o Databricks, publicação no índice | — |
| Databricks | Camadas prata e ouro em notebooks ([Medalhão](medalhao-databricks.md)) | Unity Catalog `studybuddy.*` |

## Módulos da API

| Módulo (`api/app/modules/`) | Papel |
| :-- | :-- |
| `conta` | Cadastro com consentimento, login, sessão Bearer, exclusão de conta ([8.2], [8.3]) |
| `fluxo` | Rotas da jornada: perfil, check-in, materiais, compromissos, prazos, agenda, plano, recálculo, confirmação |
| `guardrails` | Barreiras por regras: injection, limite clínico, escopo |
| `agentes` | Maestro, Research, Analysis, Validation, Communication, gatekeeper com LLM, Triagem e Planejador do assistente |
| `assistente` | Perguntas do estudante (pipeline clássico ou de agentes), sobre os artigos ou os materiais enviados |
| `multimodal` | Leitura de PDF e imagem, extração dos materiais, revisão e confirmação pelo estudante |
| `rag` | Índice ChromaDB, porteiro de distância, verificador de citações |

## Jornada do plano

O pedido de plano (`POST /fluxo/plano`) passa pelo Maestro. O Maestro é código, sem LLM: ele decide a rota e encadeia os agentes.

```mermaid
sequenceDiagram
    autonumber
    actor E as Estudante
    participant W as Web
    participant A as API /fluxo/plano
    participant G as Guardrails
    participant R as Research
    participant M as Maestro
    participant AN as Analysis
    participant V as Validation
    participant C as Communication
    E->>W: pede o plano da semana
    W->>A: POST /fluxo/plano (Bearer)
    A->>M: planejar(estudante, semana, pedido)
    opt pedido com texto
        M->>G: verificar(pedido)
        G-->>M: Veredito
        Note over M: bloqueado: devolve só o veredito
    end
    M->>R: montar_contexto
    R-->>M: ContextoEstudante
    Note over M: diretiva: planejar ou reducao_danos (fadiga 5/5)
    M->>AN: propor(contexto, diretiva)
    AN-->>M: PropostaGrade
    loop até aprovar ou MAESTRO_MAX_REAJUSTES (3)
        M->>V: validar(proposta, contexto)
        V-->>M: ResultadoValidacao
        M->>AN: reajustar(proposta, violações)
    end
    M->>AN: justificar (LLM, só se aprovado)
    M->>C: montar_mensagem(grade, check-in, evidências)
    C-->>M: MensagemFinal
    M-->>A: ResultadoPlano + rastro
    A-->>W: PlanoOut (proposta, validação, mensagem, rastro)
    W-->>E: grade da semana para revisar
    E->>W: confirma
    W->>A: POST /fluxo/confirmar (grava só no StudyBuddy)
```

- Um plano que termina o loop reprovado volta com `aprovado = false` e uma mensagem honesta; nunca é apresentado como aprovado.
- Se o Communication falhar (Ollama fora), a mensagem sai só com a grade e a rota não cai.
- `MAESTRO_LLM=false` desliga as partes com LLM (gatekeeper, justificativa, abertura) e o plano sai só com regras.
- O recálculo (`POST /fluxo/plano/recalcular`) usa o mesmo Maestro com a rota `reajustar` e devolve uma proposta com a lista de mudanças; nada é gravado sem confirmação.

## Jornada da pergunta

```mermaid
sequenceDiagram
    autonumber
    actor E as Estudante
    participant A as API /assistente/perguntar
    participant G as Guardrails
    participant T as Triagem
    participant P as Planejador
    participant RAG as ChromaDB
    participant VF as Verificador
    E->>A: pergunta
    A->>G: verificar(pergunta)
    A->>RAG: busca k=5 + porteiro (artigos ou materiais do estudante)
    A->>T: diagnóstico (pipeline de agentes)
    A->>P: resposta com citações [Fonte: ...]
    P-->>A: texto
    A->>VF: confere as citações (regras)
    A-->>E: resposta, fontes, rastro
```

No pipeline clássico (`PIPELINE=classico`) a Triagem e o Planejador são substituídos por uma única geração com o mesmo prompt de grounding ([ADR-0005](../decisoes/0005-grounding-estrito-e-rastreabilidade.md)).

## Agentes e contratos

Os contratos ficam em `api/app/modules/agentes/contratos.py` (Pydantic).

| Agente | Entra | Sai | LLM |
| :-- | :-- | :-- | :-- |
| Guardrails | texto do estudante | `Veredito` (permitido, categoria, resposta fixa) | regras primeiro; uma chamada ao gatekeeper (`qwen3:4b-q8_0`) |
| Maestro | estudante, semana, pedido, escalas do check-in | `DiretivaMaestro`, `ResultadoPlano`, rastro | não |
| Research | estudante, semana | `ContextoEstudante` (perfil, janelas livres, check-in, materiais, evidências) | curadoria opcional (`llama3.1:8b`) |
| Analysis | `ContextoEstudante`, diretiva | `PropostaGrade` (blocos, fora da grade, modo) | só a justificativa (`llama3.1:8b`) |
| Validation | `PropostaGrade`, contexto | `ResultadoValidacao` (aprovado ou violações) | não |
| Communication | grade aprovada, check-in, evidências | `MensagemFinal` (markdown, tom, links) | abertura (`qwen3:8b`) |
| Multimodal | PDF ou imagem | `MaterialExtraido` com evidências por página | `qwen3.5:4b`, reserva `gemma4:e4b` |
| Assistente | pergunta | resposta com fontes | `qwen3:8b` |

Cada etapa registra um evento no `rastro` (agente, ação, duração). Cada chamada a LLM é auditada com o estudante pseudonimizado (`api/app/core/rastreio.py`); a exclusão da conta apaga essas linhas.

## Dados do estudante

| Onde | O quê | Apagado na exclusão da conta |
| :-- | :-- | :-- |
| SQLite (`RepositorioEstudante`) | perfil, check-ins, materiais, compromissos, prazos, planos confirmados, agenda | sim, as 9 tabelas |
| SQLite (`RepositorioContas`) | conta (e-mail, hash scrypt da senha, versão do termo), sessões (hash do token) | sim |
| ChromaDB, coleção do estudante | trechos dos materiais enviados | sim |
| Auditoria de chamadas a LLM | modelo, latência, prompt e resposta mascarados | sim, pelo pseudônimo |

Detalhes do contrato HTTP em [Contrato da jornada](contrato-jornada.md).
