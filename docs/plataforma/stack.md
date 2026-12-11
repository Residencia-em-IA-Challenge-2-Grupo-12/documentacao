# Stack Tecnológica

Componentes do StudyBuddy, com as versões fixadas no repositório da plataforma ([12.2]). As versões vêm de `api/requirements.txt`, `web/package.json`, dos `Dockerfile` e do `docker-compose.yml`.

## Componentes

| Camada | Tecnologia | Versão | Onde |
| :-- | :-- | :-- | :-- |
| Web | Next.js, React, TypeScript | 15, 19, 5.5 | `web/` (Node 22 no Docker) |
| API | FastAPI, Uvicorn, Pydantic Settings | 0.163.1, 0.54.0, 2.16.2 | `api/` (Python 3.12) |
| Orquestração de LLM | LangChain Core, LangChain Ollama, cliente `ollama` | 1.7.6, 1.1.0, 0.6.4 | `api/app/modules/agentes`, `rag` |
| Modelos | Ollama, no host, fora do Docker | — | `OLLAMA_BASE_URL` |
| Banco da aplicação e vetorial | PostgreSQL 17 com pgvector (base científica `rag`, dados do estudante `app`, auditoria `auditoria`, fila da ingestão `bronze`) | `pgvector/pgvector:pg17` | serviço `db` do compose; migrações em `scripts/sql/` |
| Driver do Postgres | psycopg | 3.3.9 | `api/app/modules/*/repositorio_pg.py`, `app/infra/auditoria.py` |
| PDF e imagem | pypdf, Pillow | 7.2.0, 13.0.0 | `api/app/modules/multimodal` |
| Rastreio | MLflow Tracing (opcional, Databricks) | 3.18.0 | `api/app/core/rastreio.py`, `app/infra/observabilidade.py` |
| Regras de camadas | import-linter (`lint-imports`) | do CI | `api/.importlinter` |
| Camadas prata e ouro | Databricks (Unity Catalog, notebooks, Docling) | — | [Medalhão no Databricks](medalhao-databricks.md) |
| Empacotamento | Docker Compose, Makefile | — | raiz do repositório |
| Documentação | MkDocs Material | 9.x | este site |

## Modelos por agente

Todos locais, no Ollama. Os padrões estão em `api/app/core/config.py` e podem ser trocados pelo `.env`.

| Uso | Variável | Modelo padrão | Por quê |
| :-- | :-- | :-- | :-- |
| Embeddings (artigos e materiais) | `OLLAMA_EMBEDDING_MODEL` | `bge-m3` | Multilíngue, bom em português técnico; ver [Resultados de embeddings](../pesquisa/05-resultados.md) |
| Assistente e Triagem | `OLLAMA_LLM_MODEL`, `OLLAMA_TRIAGEM_MODEL` | `qwen3:8b` | Modelo da geração desde a Semana 3, avaliado com a técnica T3 + porteiro ([decisão](../pesquisa/semana3/03-decisao.md)) |
| Gatekeeper dos guardrails e moderação | `OLLAMA_GUARDRAILS_MODEL`, `OLLAMA_MODERACAO_MODEL` | `qwen3:4b-q8_0` (reserva `phi4-mini`) | A quantização Q4 bloqueava 68,8% dos pedidos válidos; a Q8 não ([guardrails.md](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/experimentos/modelos/guardrails.md)) |
| Research | `OLLAMA_RESEARCH_MODEL` | `llama3.1:8b` | Melhor nos 10 casos de curadoria ([research_escolha.md](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/experimentos/modelos/research_escolha.md)) |
| Analysis (justificativa) | `OLLAMA_ANALYSIS_MODEL` | `llama3.1:8b` (leve: `qwen3.5:4b`) | [analysis_escolha.md](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/experimentos/modelos/analysis_escolha.md) |
| Communication | `OLLAMA_COMMUNICATION_MODEL` | `qwen3:8b` | Incumbente; o relatório aponta `llama3.1:8b` como alternativa mais barata ([communication_relatorio.md](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/experimentos/modelos/communication_relatorio.md)) |
| Multimodal (PDF, imagem) | `OLLAMA_MULTIMODAL_MODEL` | `qwen3.5:4b` (reserva `gemma4:e4b`) | 100% de acerto nos 8 documentos de teste com 3,1 GB ([multimodal.md](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/pesquisa/experimentos/modelos/multimodal.md)) |
| Áudio | `OLLAMA_AUDIO_MODEL` | `gemma4:e4b` | Único da lista com entrada de áudio |
| Maestro (intenção e rota) | `OLLAMA_MAESTRO_MODEL` | `qwen3:4b-q8_0` | Escolha sem relatório; na comparação, perde 6 de 8 mensagens de exaustão ([números](../pesquisa/escolha-de-modelos.md#maestro)) |

A orquestração do Maestro é código: o modelo só classifica o texto do pedido, e as regras assumem se ele falhar. O Validation não usa LLM. Os números de cada escolha estão em [Escolha de Modelos](../pesquisa/escolha-de-modelos.md).

## Portas

| Serviço | Porta | Observação |
| :-- | :-- | :-- |
| Web | 3000 | |
| API | 8000 | documentação interativa em `/docs` |
| API clássica e de agentes, lado a lado | 8001, 8002 | perfil `comparacao` do compose |
| Ollama | 11434 | no host |
| Postgres (aplicação e ingestão) | 5433 | só em `127.0.0.1`; dentro do compose, `db:5432` |

## Variáveis de ambiente principais

O arquivo de referência é `api/.env.example`. Segredos (tokens do Databricks e do Google) ficam só no `.env`, que não vai para o git.

| Variável | Padrão | Para quê |
| :-- | :-- | :-- |
| `DATABASE_URL` | `postgresql://studybuddy:studybuddy@localhost:5433/studybuddy` | Banco da aplicação (no compose, `db:5432`); vazio sobe com repositórios em memória, só para desenvolvimento |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Endereço do Ollama (no compose, `host.docker.internal`) |
| `PIPELINE` | `classico` (compose: `agentes`) | Pipeline do assistente |
| `TOP_K` | `5` | Trechos recuperados por pergunta |
| `AUTH_OBRIGATORIA` | `true` | Rotas da jornada exigem sessão; `false` só em desenvolvimento |
| `SESSAO_HORAS` | `12` | Validade da sessão |
| `MAESTRO_MAX_REAJUSTES` | `3` | Voltas do loop Analysis e Validation |
| `MAESTRO_LLM` | `true` | `false` monta o plano só com regras, sem Ollama |
| `GUARDRAILS_LLM` | `true` | `false` deixa os guardrails só com as regras, sem o gatekeeper |
| `GUARDRAILS_EM_FALHA` | `bloquear` | O que fazer se o gatekeeper falhar |
| `PORTEIRO_TAU` | vazio | Corte do porteiro: vazio usa o `tau` da publicação ativa; número fixa o corte; `desligado` desliga |
| `CREDENCIAIS_CHAVE` | vazio | Cifragem das credenciais OAuth da agenda |
| `ARQUIVO_PDF_MAX_PAGINAS` | `50` | Limite do upload |
| `AUDITORIA_RETENCAO_DIAS` | `90` | Retenção da auditoria das chamadas a LLM |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Endereço da API visto pelo navegador |
| `NEXT_PUBLIC_API_MODE` | `real` | `real` chama a API; `mock` usa as fixtures |
| `OLLAMA_MAESTRO_MODEL` | `qwen3:4b-q8_0` | Classificação da mensagem |
