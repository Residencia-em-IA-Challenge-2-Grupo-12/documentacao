# Arquitetura da Aplicação

Visão de alto nível do StudyBuddy como está no repositório da plataforma ([studybuddy](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy)): a `develop`, com a persistência em PostgreSQL 17 + pgvector (PRs #172 e #175), e a reorganização do backend em camadas da branch `refactor/arquitetura-camadas` ([ADR-0013](../decisoes/0013-arquitetura-em-camadas.md)). Atende à issue [1.8]. Todas as chamadas a modelos de linguagem vão para modelos locais no Ollama; nenhuma parte do sistema chama serviço externo de IA.

!!! info "Migração em andamento"
    O épico [13] (Study Atlas, branch `feat/migracao-study-atlas`) propôs um contrato `/api/v1/*`, gravação na agenda com aprovação do estudante e outro alocador circadiano. As rotas [`/api/v1/*`](contrato-http-api-v1.md) e a gravação na agenda (PR #228) já estão na `develop`; a web usa as rotas `/fluxo/*`. Esta página descreve o que roda na `develop`.

## Contexto

```mermaid
flowchart LR
    E(["Estudante"]) -->|navegador| W["StudyBuddy Web<br/>Next.js"]
    W -->|HTTP + Bearer| A["StudyBuddy API<br/>FastAPI"]
    A -->|modelos locais| O["Ollama<br/>(host)"]
    A -->|SQL + busca vetorial| P[("PostgreSQL 17<br/>+ pgvector")]
    A -.->|leitura; escrita só com aprovação<br/>opcional| G["Google Calendar"]
    I["Ingestão<br/>(CLI)"] -->|bronze| D["Databricks<br/>bronze, prata, ouro"]
    I -->|publicar em rag.*| P
    F["APIs científicas<br/>Europe PMC, OpenAlex, DOAJ,<br/>Semantic Scholar, Unpaywall"] --> I
```

- O estudante só fala com a web; a web só fala com a API.
- A API nunca consulta o Databricks para responder: ela lê a base científica publicada pela ingestão no schema `rag` do Postgres ([Ingestão](ingestao.md)).
- Os agentes só leem o Google Calendar ([ADR-0007](../decisoes/0007-google-calendar-somente-leitura.md)). A API grava nele apenas o plano que o estudante confirmou e pediu para sincronizar ([ADR-0008](../decisoes/0008-escrita-agenda-writegate.md)).

## Containers

```mermaid
flowchart TB
    subgraph host["Máquina de execução"]
        subgraph compose["docker compose"]
            WEB["web :3000<br/>Next.js 15 / React 19"]
            API["api :8000<br/>FastAPI + Uvicorn"]
            DB[("db :5433<br/>Postgres 17 + pgvector<br/>schemas rag, app,<br/>auditoria, bronze")]
            ING["ingestao<br/>(perfil próprio)"]
        end
        OLL["Ollama :11434<br/>fora do Docker"]
    end
    DBX["Databricks<br/>Unity Catalog"]
    WEB --> API
    API --> OLL
    API --> DB
    ING --> DB
    ING --> DBX
```

| Container | Responsabilidade | Dados |
| :-- | :-- | :-- |
| `web` | Telas da jornada, sessão no navegador, modo mock para desenvolvimento | nenhum dado persistido além do token da sessão |
| `api` | Rotas da jornada, guardrails, agentes, RAG, upload multimodal, conta e LGPD | nenhum dado em disco: tudo no Postgres |
| `db` | Banco único da aplicação (`pgvector/pgvector:pg17`, volume `ingestao-db`) | schemas `rag`, `app`, `auditoria` e `bronze` |
| Ollama | Embeddings (`bge-m3`) e todos os LLMs | modelos em disco |
| `ingestao` | Coleta, download, sincronização com o Databricks, publicação no `rag` | — |
| Databricks | Camadas prata e ouro em notebooks ([Medalhão](medalhao-databricks.md)) | Unity Catalog `studybuddy.*` |

### Schemas do Postgres

O schema oficial são as migrações em `scripts/sql/`, aplicadas por `make migrate` (na ordem `bronze`, `rag`, `app`, `auditoria`). A API não cria tabelas em tempo de execução.

| Schema | Migrações | Tabelas principais | Quem escreve |
| :-- | :-- | :-- | :-- |
| `rag` | `scripts/sql/rag/` | `rag.chunks` (trechos com `embedding vector(1024)`, índice HNSW por L2), `rag.publicacao_ativa` (ponteiro da versão publicada, `tau`, relatório do portão, histórico) | `make indice` e `python -m ingestao publicar` |
| `app` | `scripts/sql/app/` | `estudantes`, `contas`, `sessoes`, `materiais`, `metas_estudo`, `checkins`, `historico_estudo`, `compromissos_fixos`, `contextos_snapshot`, `credenciais_agenda`, `planos_confirmados`, `fluxo_agenda_registros`, `jornada_*`, `maestro_sessoes`, `maestro_mensagens`, `notificacoes`, `documentos`, `documento_materiais`, `material_trechos` (pgvector dos materiais enviados) | API |
| `auditoria` | `scripts/sql/auditoria/` | `chamadas_llm` (chamadas a LLM com dados mascarados), `parametros` (sal da pseudonimização) | API |
| `bronze` | `scripts/sql/bronze/` | fila de candidatos, cursores, documentos brutos e execuções da ingestão | `ingestao` |

Sem `DATABASE_URL`, a API sobe com repositórios em memória. Isso serve só para desenvolvimento e para os testes; a demonstração usa o Postgres.

## Camadas do backend

O backend (`api/app`) é organizado em camadas, por módulo de negócio. As regras e o estudo que levou a elas estão na [ADR-0013](../decisoes/0013-arquitetura-em-camadas.md), no `AGENTS.md` (seção "Arquitetura do backend") e no `api/README.md` do repositório da plataforma.

```text
apresentação   router.py, schemas HTTP, middlewares       recebe HTTP, valida, chama o service, traduz erro em status
     ↓
aplicação      service.py                                 casos de uso: orquestra domínio e repositórios
     ↓
domínio        agentes/, contratos, regras, validation    regras puras; não conhece HTTP, banco, LLM nem Google
     ↑ (implementa as interfaces do domínio)
infraestrutura repositorio_pg.py, app/infra/              Postgres/pgvector, Ollama, Google Agenda, MLflow, cifra
```

- A dependência só aponta para baixo. O domínio pede o LLM e a busca às portas de `app/core/` (`modelos_llm.py`, `busca_cientifica.py`); quem liga essas portas ao Ollama e ao pgvector é `app/dependencias.py`, o único lugar que escolhe implementações concretas.
- Os repositórios têm uma versão Postgres (`repositorio_pg.py`) e uma em memória (`repositorio_memoria.py`), com o mesmo teste de contrato.
- As regras de import são verificadas no CI pelo `lint-imports` (contratos em `api/.importlinter`).

## Módulos da API

| Módulo (`api/app/modules/`) | Papel |
| :-- | :-- |
| `conta` | Cadastro com consentimento, login, sessão Bearer, exclusão de conta ([8.2], [8.3]) |
| `estudante` | Modelos de domínio e repositório do estudante (Postgres e memória) |
| `fluxo` | Rotas da jornada: perfil, check-in, materiais, compromissos, prazos, agenda, plano, recálculo, confirmação |
| `guardrails` | Pipeline de barreiras: injection, limite clínico e escopo por regras, depois o gatekeeper com LLM |
| `agentes` | Maestro, Research, Analysis, Validation, Communication, contratos; Triagem e Planejador do assistente |
| `maestro` | Sessão da conversa, classificação da mensagem no assistente, notificações e agendador do check-in matinal ([1.1], [1.4]) |
| `assistente` | Perguntas do estudante (pipeline clássico ou de agentes), sobre os artigos ou os materiais enviados |
| `multimodal` | Guardrails de arquivo, leitura de PDF, imagem, DOCX, PPTX e texto, extração dos materiais, revisão e confirmação |
| `rag` | Busca no pgvector (`rag.chunks`), porteiro de distância, verificador de citações, pipeline clássico, `make indice` |

Fora dos módulos: `app/core/` (configuração, cifra, rastreio e as portas do domínio) e `app/infra/` (`llm.py`, `ollama_http.py`, `google_agenda.py`, `auditoria.py`, `observabilidade.py`).

## Fluxo do plano

O pedido de plano (`POST /fluxo/plano`) passa pelo Maestro, que substitui o pipeline Triagem + Planejador no planejamento. A orquestração é código ([ADR-0010](../decisoes/0010-orquestracao-pelo-maestro.md)): a ordem dos agentes, o limite do loop e o que pode ser entregue não dependem de LLM. Um modelo pequeno só classifica o texto do pedido, quando há um, e as regras assumem se ele falhar. O plano só vira compromisso quando o estudante confirma, e a confirmação grava apenas no StudyBuddy.

```mermaid
flowchart TD
    P(["Pedido de plano<br/>POST /fluxo/plano"]) --> T{"Pedido com<br/>texto livre?"}
    T -->|sim| G["Guardrails<br/>regras + gatekeeper"]
    T -->|não| R
    G -->|bloqueado| B(["Veredito com a<br/>resposta fixa da categoria"])
    G -->|permitido| CL["Maestro<br/>classifica intenção e rota<br/>(LLM pequeno ou regras)"]
    CL --> R["Research<br/>monta o ContextoEstudante"]
    R --> M["Maestro<br/>diretiva: planejar, reajustar<br/>ou reducao_danos"]
    M --> AN["Analysis<br/>propõe a PropostaGrade"]
    AN --> V["Validation<br/>CONFLITO_AGENDA, INTEGRIDADE_CIRCADIANA,<br/>SOBRECARGA"]
    V -->|reprovado e ainda há reajuste| AJ["Analysis<br/>reajusta só o que foi apontado"]
    AJ --> V
    V -->|aprovado| J["Analysis<br/>justifica as técnicas (LLM)"]
    V -->|reprovado após MAESTRO_MAX_REAJUSTES| C
    J --> C["Communication<br/>MensagemFinal com tom pelo check-in"]
    C --> W["Web mostra a grade<br/>para revisão"]
    W --> CF["Estudante confirma<br/>POST /fluxo/confirmar"]
    CF --> S[("app.planos_confirmados")]
    S -.->|"se o estudante pediu<br/>para sincronizar"| WG["WriteGate<br/>grava na agenda"]
```

- Montar ou recalcular o plano nunca escreve na agenda. A confirmação grava primeiro no StudyBuddy e só escreve no Google Calendar se o estudante conectou a agenda para escrita e marcou a sincronização, que vem desmarcada ([ADR-0008](../decisoes/0008-escrita-agenda-writegate.md), WriteGate).
- A sincronização só acontece se a agenda e a proposta forem as mesmas da prévia, que vale 30 minutos. Se algo mudou, o plano fica salvo no StudyBuddy e a resposta traz `conflito_versao`. As sessões passadas mantidas no plano não são apagadas da agenda, nem criadas nela.
- Um plano que termina o loop reprovado volta com `aprovado = false` e uma mensagem honesta, sem LLM, com as violações; nunca é apresentado como aprovado.
- Se o Communication falhar (Ollama fora), a mensagem sai só com a grade e a rota não cai.
- `MAESTRO_LLM=false` desliga todas as partes com LLM (gatekeeper, classificação do pedido, justificativa e abertura da mensagem) e o plano sai só com regras.
- Plano pedido no meio da semana só usa o tempo que ainda falta. Ao trocar um plano já confirmado, as sessões dos dias passados ficam no plano, e o que já foi estudado é descontado.
- O check-in manda mais que o texto: exaustão no check-in leva a `reducao_danos` mesmo que o pedido seja um plano normal.
- O recálculo (`POST /fluxo/plano/recalcular`) usa o mesmo Maestro com a rota `reajustar` e devolve uma proposta com a lista de mudanças; nada é gravado sem confirmação.

### Sequência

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
        M->>M: classificar intenção e rota
    end
    M->>R: montar_contexto
    R-->>M: ContextoEstudante
    Note over M: diretiva: planejar, reajustar ou reducao_danos (exaustão)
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

## Check-in matinal

```mermaid
sequenceDiagram
    autonumber
    participant AG as Agendador (API)
    participant M as Maestro
    participant DB as app.notificacoes
    participant W as Web
    actor E as Estudante
    loop a cada minuto
        AG->>AG: quem acordou agora, no próprio fuso?
        AG->>M: evento de sistema
        M-->>AG: DiretivaMaestro(intencao = "check-in")
        AG->>DB: cria o aviso (um por dia)
    end
    W->>DB: GET /estudantes/{id}/notificacoes (pela API)
    W-->>E: "Como você está hoje?"
    alt responde
        E->>W: check-in: o aviso some e o plano pode ser recalculado
    else não responde
        Note over E,W: o plano do dia segue como estava
    end
```

O horário é o de acordar do perfil. O aviso sai até quatro horas depois, caso a API estivesse fora do ar, e não sai para quem já fez o check-in do dia. Ele aparece com a web aberta; não há Web Push. Decisão em [ADR-0014](../decisoes/0014-sessao-e-agendador-do-maestro.md).

## Matriz de operações dos agentes

O que cada agente faz no código atual (`api/app/modules/agentes/`, `guardrails/` e `multimodal/`). "Na rota" indica se a parte é chamada pela API hoje ou só existe como módulo avaliado nas métricas.

| Agente | Entradas | Processamento | Saídas | LLM |
| :-- | :-- | :-- | :-- | :-- |
| Guardrails (`guardrails/pipeline.py`) | texto livre do estudante (pedido do plano ou pergunta ao assistente) | da barreira mais barata para a mais cara, parando no primeiro bloqueio: injection (regex), limite clínico (regex), escopo (regex) e uma chamada ao gatekeeper para ódio, saúde e escopo; em falha do classificador, `GUARDRAILS_EM_FALHA=bloquear` (padrão) ou `liberar` | `Veredito` (`permitido`, `categoria` entre `OK`, `PROMPT_INJECTION`, `HATE_SPEECH`, `MEDICAL_ADVICE`, `OUT_OF_SCOPE`, `resposta_bloqueio` fixa); motivo interno só no log e no rastro | gatekeeper `qwen3:4b-q8_0` (reserva `phi4-mini`); `GUARDRAILS_LLM=false` deixa só as regras |
| Maestro (`maestro.py`) | estudante, semana, pedido opcional, escalas do check-in | roda os guardrails se há texto e classifica a intenção (`intencao.py`); pede o contexto ao Research; escolhe a rota (`reducao_danos` com fadiga 5/5 ou índice de capacidade abaixo de `MAESTRO_INDICE_REDUCAO_DANOS` = 0,2; senão `planejar` ou `reajustar`); conduz o loop Analysis e Validation até `MAESTRO_MAX_REAJUSTES` = 3; pede a justificativa só se aprovado; chama o Communication ou a mensagem padrão | `DiretivaMaestro`, `ResultadoPlano` (veredito, contexto, proposta, validação, mensagem, iterações) e o `rastro` | só para classificar o texto do pedido (`OLLAMA_MAESTRO_MODEL`); regras se falhar |
| Research (`research/`) | perfil, check-in, materiais e compromissos do repositório; `ProvedorAgenda` (Google Calendar somente leitura ou `AgendaLocal`) | expande sono e refeições sem cruzar a meia-noite; deriva picos e vales pelo cronotipo; calcula o índice de capacidade pelo check-in; deriva as janelas livres; na rota do plano, não chama LLM | `ContextoEstudante` (livres, ocupados, picos, vales, sono, refeições, materiais, check-in, `indice_capacidade`) | a curadoria de evidências (`curar_recomendacao`, `llama3.1:8b`) existe e é avaliada nas métricas, mas não é chamada pela rota do plano |
| Analysis (`analysis/`) | `ContextoEstudante`, `DiretivaMaestro`; no reajuste, as `Violacao` | ritmo do Pomodoro pelo índice de capacidade (50/10 com energia alta, 25/5 normal, 25/10 em fadiga); prioridade por prazo (até 3 dias é urgente) e dificuldade; aloca alta carga no pico ou em horário neutro, nunca no vale, e baixa carga de preferência no vale, só antes do prazo; na redução de danos, só baixa carga, pausas de 15 min e até 3 blocos por dia; reajuste refaz só os blocos e dias apontados | `PropostaGrade` (blocos, `fora_da_grade`, `modo`, `iteracao`) | só a justificativa da técnica, depois da aprovação (`llama3.1:8b`), citando trechos da base; em falha fica a técnica padrão |
| Validation (`validation.py`) | `PropostaGrade`, `ContextoEstudante`, opcionalmente um `ProvedorAgenda` | `CONFLITO_AGENDA` (sobreposição com ocupados), `INTEGRIDADE_CIRCADIANA` (sono, margem de higiene do sono de 60 min, refeições, vales para alta carga), `SOBRECARGA` (240 min por dia, bloco contínuo de 90 min, corte de até 30% com estresse ≥ 4 ou sono < 6 h) | `ResultadoValidacao` (`APROVADO` ou `REPROVADO` com `Violacao`: regra, dia, bloco, mensagem, `excesso_min`) | não |
| Communication (`communication.py`) | grade aprovada, check-in em escalas, evidências citáveis | tom por regra (`acolhedor`, `equilibrado`, `desafiador`); o LLM escreve só a abertura; o plano é montado por código e as citações passam pelo verificador | `MensagemFinal` (markdown, tom, links) | abertura com `qwen3:8b`; sem LLM, `mensagem_padrao` |
| Multimodal (`multimodal/`) | PDF, imagem, DOCX, PPTX ou texto enviado (`POST /multimodal/extrair`) | guardrails de arquivo antes de qualquer modelo (tipo pelo conteúdo, tamanho, páginas, pixels, macros, zip-bomb); extração estruturada; verificador de evidência descarta campo cujo trecho não existe na página e prazo sem evidência; nada entra no acervo antes de `POST /multimodal/confirmar`, que grava os materiais e indexa os trechos em `app.material_trechos` | `ResultadoExtracao` (`MaterialExtraido` com evidência por página, `JanelaExtraida`, avisos, `requer_confirmacao`) | `qwen3.5:4b` (reserva `gemma4:e4b`); o check-in por áudio (`checkin_audio.py`, `gemma4:e4b`) existe como módulo, sem rota |
| Assistente (`assistente/`, `rag/`, Triagem e Planejador) | pergunta (3 a 1000 caracteres) | guardrails; escolhe a base (artigos ou materiais do estudante); busca k = 5 no pgvector com porteiro de distância; gera com grounding estrito; o verificador remove citação de fonte que o LLM não recebeu | resposta, fontes, verificação e rastro; Ollama fora vira 503 e lentidão vira 504 | `qwen3:8b` (Triagem e geração) |

Cada etapa registra um evento no `rastro` (agente, ação, detalhe, duração). Cada chamada a LLM é auditada em `auditoria.chamadas_llm` com o estudante pseudonimizado e os dados pessoais mascarados (`app/core/rastreio.py`, `app/infra/auditoria.py`); a exclusão da conta apaga essas linhas.

## Contratos e donos

Os contratos ficam em `api/app/modules/agentes/contratos.py` (Pydantic, `extra="forbid"`). A comunicação entre os agentes é só JSON validado. Cada contrato tem um dono ([0.1]); mudanças entram só por PR, com o aval do dono e de quem consome. A tabela de referência está no `api/README.md` do repositório da plataforma, seção "Contratos entre os agentes":

| Modelo | Dono (produz) | Quem consome |
| :-- | :-- | :-- |
| `Veredito` | Validation (guardrails) | Maestro |
| `DiretivaMaestro` | Maestro | todos |
| `ContextoEstudante` | Research | Analysis, Validation, Communication |
| `PropostaGrade`, `BlocoEstudo` | Analysis | Validation, Communication |
| `ResultadoValidacao`, `Violacao` | Validation | Maestro, Analysis |
| `MensagemFinal` | Communication | Maestro, web |
| `ProvedorAgenda` (interface) | Research | Maestro |

Os contratos do multimodal (`DocumentoEnviado`, `Evidencia`, `MaterialExtraido`, `JanelaExtraida`, `ResultadoExtracao`, `CheckInExtraido`) ficam no mesmo arquivo. Fixtures de exemplo ficam em `api/tests/fixtures/<contrato>/`, e `tests/test_contratos.py` valida todas. Detalhes do contrato HTTP em [Contrato da jornada](contrato-jornada.md).

## Jornada da pergunta

```mermaid
sequenceDiagram
    autonumber
    actor E as Estudante
    participant A as API /assistente/perguntar
    participant G as Guardrails
    participant T as Triagem
    participant P as Planejador
    participant RAG as pgvector
    participant S as Sessão
    participant VF as Verificador
    E->>A: pergunta (sessao_id)
    A->>S: última pergunta, se esta for continuação
    A->>G: verificar(pergunta)
    A->>RAG: busca k=5 + porteiro (rag.chunks ou app.material_trechos do estudante)
    A->>T: diagnóstico (pipeline de agentes)
    A->>P: resposta com citações [Fonte: ...]
    P-->>A: texto
    A->>VF: confere as citações (regras)
    A->>A: classifica a intenção (Maestro)
    A->>S: guarda pergunta, resposta e intenção
    A-->>E: resposta, fontes, rastro
```

A conversa volta quando o estudante reabre a página. Mensagem bloqueada pelos guardrails não é guardada. Pergunta sobre o que o estudante cadastrou ("quais materiais eu tenho e qual vence primeiro?") é respondida direto do banco, sem LLM.

No pipeline clássico (`PIPELINE=classico`) a Triagem e o Planejador são substituídos por uma única geração com o mesmo prompt de grounding ([ADR-0005](../decisoes/0005-grounding-estrito-e-rastreabilidade.md)). O `docker-compose.yml` sobe a API com `PIPELINE=agentes`.

## Dados do estudante

| Onde | O quê | Apagado na exclusão da conta |
| :-- | :-- | :-- |
| `app.*` (repositório do estudante) | perfil, check-ins, materiais, metas, histórico, compromissos, snapshots do contexto, credencial cifrada da agenda, planos confirmados | sim |
| `app.fluxo_agenda_registros`, `app.jornada_credenciais_escrita`, `app.jornada_claims_escrita` | prévias e confirmações da sincronização, credencial cifrada de escrita e registro do que foi aprovado e enviado à agenda | sim |
| `app.maestro_sessoes`, `app.maestro_mensagens`, `app.notificacoes` | conversa com o assistente, último plano aprovado e avisos de check-in | sim |
| `app.contas`, `app.sessoes` | conta (e-mail, hash scrypt da senha, versão do termo), sessões (hash do token) | sim |
| `app.documentos`, `app.material_trechos` | documentos enviados e trechos dos materiais com embedding | sim |
| `auditoria.chamadas_llm` | modelo, latência, prompt e resposta mascarados | sim, pelo pseudônimo |

## Observabilidade, erros e métricas de produto

Entregue no épico 11 (issues [11.1], [11.2] e [11.4]).

- **Logs em JSON:** todo log da API é uma linha JSON (`app/core/logs.py`) com o `request_id` da requisição (o mesmo do header `X-Request-ID`) e o estudante pseudonimizado.
    - Há uma linha por requisição, uma por etapa do Maestro e uma por chamada de LLM.
    - Mensagens e campos passam pela máscara de e-mail, CPF, telefone e tokens.
    - Campos como `senha`, `token`, `email` e `nome` nunca são gravados.
    - O nível vem de `LOG_LEVEL`.
- **Formato único de erro:** `{"codigo", "mensagem", "detail", "request_id"}` (`app/erros.py`).

    | Situação | Status | `codigo` |
    |:---|:---|:---|
    | Ollama fora do ar ou modelo não baixado | 503 | `modelo_indisponivel` |
    | Tempo esgotado | 504 | `tempo_esgotado` |
    | Postgres fora do ar | 503 | `banco_indisponivel` |
    | Entrada inválida (sem ecoar o que foi digitado) | 422 | `entrada_invalida` |
    | Qualquer outro erro | 500 | `erro_interno` |

    Nenhum stack trace chega ao usuário.
- **`GET /health`:** informa `ollama`, `postgres` e `indice` e lista o que está fora em `fora_do_ar`.
- **Métricas de produto:** `GET /metricas/resumo` resume, para o estudante da sessão, as métricas abaixo ([métricas de sucesso](../definicao-do-projeto/metricas-de-sucesso.md)):
    - M-01: sessões planejadas e concluídas;
    - M-02: blocos de alta carga no pico do cronotipo;
    - M-P01: blocos na janela de sono;
    - M-P02: check-ins exibidos e enviados;
    - M-04: tempo de processamento dos uploads.

    Os eventos ficam em `app.eventos_produto` e saem na exclusão da conta.

## Decisões por épico

| Tema | Decisão | Onde está registrada |
| :-- | :-- | :-- |
| Armazenamento ([18]) | Postgres 17 + pgvector como banco único: base científica em `rag`, dados do estudante em `app`, auditoria em `auditoria`, fila da ingestão em `bronze`; migrações versionadas em `scripts/sql/`. Substituiu o ChromaDB e o SQLite (PRs #172 e #175 do studybuddy) | [ADR-0002](../decisoes/0002-chromadb-local.md) (substituída), [ADR-0011](../decisoes/0011-medalhao-no-databricks.md), [ADR-0013](../decisoes/0013-arquitetura-em-camadas.md) |
| Camadas do backend | router, service, domínio e infraestrutura, com a regra de dependência verificada pelo `lint-imports` no CI | [ADR-0013](../decisoes/0013-arquitetura-em-camadas.md) |
| Modelos | todos locais no Ollama; embeddings `bge-m3`; geração `qwen3:8b`; Analysis e Research `llama3.1:8b`; multimodal `qwen3.5:4b` | [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md), [Stack](stack.md#modelos-por-agente) |
| Moderação ([4]) | regras primeiro (injection, limite clínico, escopo) e uma chamada ao gatekeeper `qwen3:4b-q8_0`, que substituiu a quantização Q4 por bloquear pedidos válidos demais; em falha, bloqueia | [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md), [Avaliação dos Guardrails](../pesquisa/guardrails.md) |
| Porteiro de distância | pergunta longe da base é recusada sem chamar o LLM; o corte τ vem da publicação ativa (`rag.publicacao_ativa.tau`, recalibrado pelo portão; 1,026 na base legada) e pode ser trocado por `PORTEIRO_TAU` | [ADR-0005](../decisoes/0005-grounding-estrito-e-rastreabilidade.md), [Decisão da Semana 3](../pesquisa/semana3/03-decisao.md) |
| Orquestração e limite do loop ([1]) | Maestro em código; no máximo `MAESTRO_MAX_REAJUSTES` = 3 reajustes; redução de danos abaixo de `MAESTRO_INDICE_REDUCAO_DANOS` = 0,2 ou com fadiga 5/5; LLM só depois da aprovação | [ADR-0010](../decisoes/0010-orquestracao-pelo-maestro.md) |
| Limiares do Validation ([4]) | `VALIDATION_CARGA_MAX_DIARIA_MIN` = 240, `VALIDATION_BLOCO_CONTINUO_MAX_MIN` = 90, `VALIDATION_PERCENTUAL_CORTE` = 0,30, `VALIDATION_MARGEM_SONO_MIN` = 60 | `api/app/core/config.py`, [ADR-0010](../decisoes/0010-orquestracao-pelo-maestro.md) |
| Agenda | os agentes leem o Google Calendar (`calendar.readonly`); sem agenda conectada, a `AgendaLocal` deriva as janelas do perfil e dos compromissos; a confirmação grava no produto e, se o estudante pedir, na agenda, com outra credencial (`calendar.events`) | [ADR-0007](../decisoes/0007-google-calendar-somente-leitura.md) (leitura), [ADR-0008](../decisoes/0008-escrita-agenda-writegate.md) (escrita) |
| Sessão e check-in matinal ([1.1], [1.4]) | conversa em `app.maestro_*`; agendador no processo da API, uma conferência por minuto e um aviso por dia; sem Web Push | [ADR-0014](../decisoes/0014-sessao-e-agendador-do-maestro.md) |
| Multimodal ([6]) | guardrails de arquivo antes de qualquer modelo; nada entra no acervo sem confirmação do estudante; campo sem evidência no documento é descartado ou marcado para confirmação | [Contrato da jornada](contrato-jornada.md) |
| Conta e isolamento ([8]) | sessão Bearer, consentimento versionado, exclusão total da conta | [ADR-0012](../decisoes/0012-autenticacao-e-isolamento.md) |
| Ingestão ([7]) | medalhão no Databricks; a publicação grava uma versão nova em `rag.chunks`, passa pelo portão de regressão e troca o ponteiro `rag.publicacao_ativa`; rollback é um `UPDATE` | [ADR-0011](../decisoes/0011-medalhao-no-databricks.md), [Ingestão](ingestao.md) |

## Como rodar

O passo a passo completo, com pré-requisitos e problemas comuns, está em [Execução e Implantação](execucao.md). Resumo dos três modos:

**Só com fakes (sem Ollama, sem Postgres).** Os testes da API rodam em memória e trocam os agentes com LLM por fakes (`api/tests/fakes.py`, `fakes_multimodal.py`, `fakes_pg.py`):

```bash
cd api && python -m pytest -q
```

Os testes que precisam de Postgres de verdade só rodam com `RAG_TEST_DATABASE_URL` definida (o CI define). As demonstrações `python demo_validation.py` e `python demo_multimodal.py` também rodam sem LLM.

**Aplicação completa, sem Google Calendar.** É o modo da demonstração. Sem agenda conectada, a API usa a `AgendaLocal`, que deriva as janelas livres do expediente, do sono, das refeições e dos compromissos fixos cadastrados no perfil:

```bash
cp api/.env.example api/.env
make up          # api, web e db
make migrate     # schemas bronze, rag, app e auditoria
make indice      # base científica de demonstração em rag.chunks
make smoke       # jornada inteira contra a API, com o Ollama
```

**Com Google Calendar real.** Crie um cliente OAuth no Google Cloud com o escopo `calendar.readonly` e preencha no `api/.env`:

| Variável | Valor |
| :-- | :-- |
| `GOOGLE_CALENDAR_CLIENT_ID`, `GOOGLE_CALENDAR_CLIENT_SECRET` | credenciais do cliente OAuth |
| `GOOGLE_CALENDAR_REDIRECT_URI` | `http://localhost:8000/fluxo/agenda/callback` (precisa estar cadastrada no cliente) |
| `GOOGLE_CALENDAR_ID` | `primary` ou o id de outra agenda |
| `CREDENCIAIS_CHAVE` | chave de cifragem das credenciais; sem ela (ou `AUDITORIA_SAL`), conectar a agenda responde 503 |

O estudante conecta a agenda pela web (`GET /fluxo/agenda/oauth-url`, consentimento no Google, `GET /fluxo/agenda/callback`); a credencial fica cifrada em `app.credenciais_agenda` e `GET /fluxo/agenda/status` mostra o estado. Para testes rápidos, `GOOGLE_CALENDAR_ACCESS_TOKEN` aceita um token único, que só vale com `AUTH_OBRIGATORIA=false`.

**Para gravar o plano no Google Calendar.** A escrita usa uma autorização separada, com o escopo `calendar.events`:

| Variável | Valor |
| :-- | :-- |
| `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` | credenciais do cliente OAuth |
| `GOOGLE_CALENDAR_RW_REDIRECT_URI` | endereço da API; o fluxo da web troca o caminho por `/fluxo/agenda/escrita/oauth-callback` |

A URL `http://localhost:8000/fluxo/agenda/escrita/oauth-callback` precisa estar cadastrada no cliente OAuth. O estudante conecta a escrita em Conta ou no cadastro inicial, e `GET /fluxo/agenda/escrita/status` mostra o estado. Para testar sem conta Google, o `docker-compose.yml` tem o perfil `calendarpit`, com dados fictícios.

## Métricas

Os relatórios de avaliação de cada agente estão indexados em [Métricas e Relatórios](metricas-e-relatorios.md).
