# ADR-0013: Arquitetura em camadas do backend

- **Status:** Proposta (em revisão na branch `refactor/arquitetura-camadas` do repositório studybuddy)
- **Origem:** [ADR-0010](0010-orquestracao-pelo-maestro.md), [ADR-0012](0012-autenticacao-e-isolamento.md); `AGENTS.md` e `api/README.md` do repositório studybuddy

## Contexto

O backend (`api/app`, FastAPI) cresceu por entregas semanais e por várias pessoas ao mesmo tempo. O `api/README.md` já anunciava o padrão `router/service/repository/schemas`, mas o código não o cumpria.

**Estudo: MVC numa API REST.** O MVC clássico foi pensado para interfaces com tela. Numa API:

- a *View* é a serialização: os schemas Pydantic que viram JSON;
- o *Controller* é o router: recebe a requisição, valida a entrada, chama o caso de uso e traduz erro em status HTTP;
- o *Model* não é a tabela: é o domínio (regras e entidades) somado ao acesso a dados.

No StudyBuddy, o "Model" junta coisas muito diferentes: agentes com LLM, Postgres e pgvector, Google Agenda, Ollama, MLflow. Só o MVC não diz como separá-las. Por isso o estudo partiu para a **arquitetura em camadas com regra de dependência** (*layered*, na versão leve da *clean* ou *hexagonal architecture*), organizada por módulo de negócio, como num monólito modular.

**Diagnóstico** (`develop` em `c3d5365`):

1. **Routers como container de injeção:** `fluxo/router.py` definia os providers `Depends`, e `assistente`, `conta` e `multimodal` importavam esses providers de lá, ou seja, um router importava outro.
2. **Ciclos entre módulos:**
   - `rag/llm.py` importava esquemas de `agentes` e `multimodal`;
   - `modules/guardrails` e `agentes/guardrails.py` se importavam mutuamente;
   - `agentes/orquestrador.py` importava `multimodal`.
3. **`agentes/research/banco.py`, com 1278 linhas, misturava quatro papéis:**
   - modelos de domínio;
   - DDL;
   - um repositório com um adaptador SQLite→Postgres que reescrevia o SQL por regex a cada query, em produção;
   - a fábrica que lia `settings`.

   Além disso, o repositório do estudante estava dentro do pacote de um agente.
4. **Arquivos mistos:**
   - `research/agenda.py` juntava o HTTP do Google, as regras de janela e um fake;
   - `core/rastreio.py` juntava SQLite, Postgres, MLflow e máscara de dados sensíveis;
   - a exclusão LGPD era orquestrada dentro de `conta/router.py`;
   - os extratores multimodais faziam HTTP ao Ollama no meio do parsing.
5. **Fakes no código de produção:** `multimodal/fake.py` e `AgendaFake`.

## Decisão

Quatro camadas, com a dependência apontando só para baixo:

[![Diagrama de pacotes com as quatro camadas do backend: apresentação usa aplicação, que usa o domínio; a infraestrutura implementa as interfaces do domínio e dependencias.py liga as portas às implementações](../assets/diagramas/componentes-backend.png)](../assets/diagramas/componentes-backend.png)

*As quatro camadas, as portas e a composição.*

| Camada | Onde fica | Responsabilidade |
| :-- | :-- | :-- |
| Apresentação | `router.py`, schemas HTTP, middlewares | recebe HTTP, valida, chama o service e traduz erro em status |
| Aplicação | `service.py` | casos de uso: orquestra domínio e repositórios |
| Domínio | `agentes/`, `guardrails/`, `estudante/modelos` | regras puras; não conhece HTTP, banco, LLM nem Google |
| Infraestrutura | `repositorio_pg.py`, `app/infra/` | Postgres/pgvector, Ollama, Google Agenda, MLflow |

**Regras:**

- O domínio não importa FastAPI, psycopg, `langchain_ollama` nem `app.infra`. Quando precisa de algo externo, usa uma **porta** em `app/core/` (`modelos_llm.py` para os LLMs e `busca_cientifica.py` para a busca no pgvector), e a infraestrutura se registra nela.
- O router não tem regra de negócio e não importa outro router.
- O service não escreve SQL nem faz HTTP.
- Toda dependência injetável mora em `app/dependencias.py`. É ali que se escolhe entre Postgres e memória, e onde Ollama e pgvector são ligados às portas.
- Cada repositório tem uma interface (`Protocol`), uma versão Postgres em SQL nativo e uma versão em memória. Um teste de contrato roda a mesma bateria nas duas.
- Fakes ficam em `api/tests/`.
- Mover código não deixa reexportação para trás.

As regras são verificadas no CI pelo `import-linter`, com os contratos em `api/.importlinter`:

- o domínio sem infraestrutura;
- nenhum router importado fora de `app.main`;
- os routers independentes entre si;
- core e infraestrutura sem FastAPI.

**Estrutura resultante:**

```text
api/app/
  main.py          middlewares e include_router
  dependencias.py  único container de injeção
  core/            config, cifra, rastreio e as portas do domínio
  infra/           llm.py, ollama_http.py, google_agenda.py, auditoria.py, observabilidade.py
  modules/
    estudante/     modelos, repositório (Postgres e memória)
    conta/         router, service, repositório (Postgres e memória)
    fluxo/ multimodal/ assistente/   router, service, schemas
    agentes/ guardrails/ rag/        domínio e núcleo do RAG
```

O SQLite saiu da API. O schema oficial são as migrações de `scripts/sql/` (`rag`, `app`, `auditoria`), e a API não cria tabelas em tempo de execução.

## Alternativas Consideradas

- **Manter só o MVC (router, service, repository) sem regra de dependência:** é o que o README já pedia e não se sustentou, porque nada impedia um agente de importar o banco ou um router de importar outro.
- **Hexagonal completa (portas e adaptadores para tudo, um pacote por camada):** daria mais isolamento, mas pede mais cerimônia do que o tamanho do grupo e o prazo comportam. A versão adotada usa portas só onde o domínio precisa de algo externo (LLM e busca).
- **ORM (SQLModel/SQLAlchemy) com migrações versionadas (Alembic):** fica como possibilidade futura (épico de referência #154 do repositório studybuddy). Agora, o SQL nativo do Postgres segue as migrações já existentes sem trocar a ferramenta.
- **Reescrever em outro framework (Django, Rails):** descartada; o problema era organização, não o FastAPI.

## Consequências

- **Positivas:**
    - o domínio é testado sem banco nem Ollama (repositórios em memória e portas trocadas nos testes), e o mesmo teste de contrato garante que a versão em memória se comporta como o Postgres;
    - acabam a tradução de SQL por regex e a DDL em tempo de execução: o código fala o mesmo SQL das migrações;
    - quem chega sabe onde cada coisa mora, e o CI acusa quando a regra é quebrada.
- **Negativas e custos:**
    - toda mudança de repositório é feita em duas implementações e no teste de contrato;
    - as portas usam registro em tempo de importação: um script que chame um agente com LLM sem importar `app.dependencias` (ou `app.infra.llm`) recebe um erro explícito pedindo o registro;
    - o `import-linter` depende de uma biblioteca nativa (`grimp`) que o Controle de Aplicativo do Windows pode bloquear; nesse caso, rodar no Docker ou confiar no CI.
- **Pendências:** o repositório vetorial dos materiais (`RepositorioMateriaisPgvector`) ainda não tem interface nem versão em memória; isso está registrado no épico 19 do repositório studybuddy.
