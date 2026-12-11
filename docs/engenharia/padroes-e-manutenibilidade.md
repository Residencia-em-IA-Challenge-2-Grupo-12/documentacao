# Padrões e Manutenibilidade

O que mantém o código do StudyBuddy fácil de mudar: onde cada coisa fica, quais regras uma máquina confere, como os testes são organizados e quais dívidas já são conhecidas. As camadas do backend estão em [Arquitetura](../plataforma/arquitetura.md#camadas-do-backend); branches e pull requests, em [Fluxo de Desenvolvimento](fluxo-de-desenvolvimento.md).

!!! info "Estado"
    Números medidos em 2026-12-11, na `develop` (commit `6fdfe67`).

## Mapa do repositório

[![Diagrama de pacotes: web chama a api por HTTP, pesquisa importa a api e a ingestao, api e ingestao usam as tabelas de scripts/sql e o CI aplica as migrações](../assets/diagramas/pacotes-repositorio.png)](../assets/diagramas/pacotes-repositorio.png)

*Pacotes do repositório e as dependências entre eles.*

| Pasta | Conteúdo | Arquivos | Linhas |
| :-- | :-- | --: | --: |
| `api/app` | backend FastAPI | 133 | 25.019 |
| `api/tests` | testes da API | 64 | 19.047 |
| `web/src` | frontend Next.js | 80 | 13.128 |
| `pesquisa` | métricas, experimentos e notebooks | 84 | 14.195 |
| `ingestao` | coleta, bronze, portão e publicação | 51 | 6.554 |

A dependência tem um sentido só: `pesquisa` importa `api` e `ingestao` para avaliar o mesmo código que roda no produto, e nenhuma das duas importa `pesquisa`. A `ingestao` não importa a `api`; as duas se encontram nas tabelas do Postgres.

## Onde mexer

| Para mudar | Comece por | E confira |
| :-- | :-- | :-- |
| Uma rota | `api/app/modules/<modulo>/router.py` e `schemas.py` | os tipos e mocks em `web/src` |
| Uma regra do plano | `api/app/modules/agentes/analysis/` ou `validation.py` | `pesquisa/metricas/agentes/` |
| Um prompt ou modelo | o agente e `api/app/core/config.py` | a harness de [Escolha de Modelos](../pesquisa/escolha-de-modelos.md) |
| Uma tabela | arquivo novo em `scripts/sql/<schema>/` | a versão Postgres e em memória do repositório e a exclusão da conta |
| Uma integração externa | `api/app/infra/` | a ligação em `api/app/dependencias.py` |
| Uma tela | `web/src/modules/<modulo>/` | `npx tsc --noEmit` e o modo mock |
| A base científica | `ingestao/` | o [portão de regressão](../plataforma/monitoramento-e-drift.md#portao-de-regressao) |

## Regras conferidas por máquina

Uma regra que o CI verifica não depende de alguém lembrar dela na revisão.

| Regra | Ferramenta | Job |
| :-- | :-- | :-- |
| Domínio não importa FastAPI, banco, Ollama nem infraestrutura | `lint-imports` | Backend |
| Nenhum módulo importa um router, exceto `app.main` | `lint-imports` | Backend |
| Routers não importam uns aos outros | `lint-imports` | Backend |
| `app.core` e `app.infra` não importam FastAPI nem o container de dependências | `lint-imports` | Backend |
| ChromaDB não volta para a API nem para a ingestão | `grep` | Backend, Ingestão |
| Migrações aplicam do zero em um Postgres 17 | `psql` com `ON_ERROR_STOP` | Backend, Ingestão |
| Sem erro de sintaxe ou nome indefinido na ingestão | `ruff` (`E9`, `F`) | Ingestão |
| As três imagens constroem | `docker build` e `docker compose build` | Ingestão |
| Mocks da web seguem os contratos da API | `validar-mocks.py`, `sincronizar-mocks.mjs` | Backend, Frontend |
| Só a `develop` entra na `main`, e as duas ficam com o mesmo conteúdo | `main.yml` | Origem |
| Tipos do frontend corretos e build de produção | `tsc`, `next build` | Frontend |

Os quatro contratos de import ficam em `api/.importlinter`. Regra nova entra como contrato novo.

### Só por convenção

- O router não tem regra de negócio, e o service não escreve SQL nem faz HTTP.
- Dublês de teste ficam em `api/tests/`, nunca em `app/`.
- Mover código não deixa reexportação para trás.
- O Python da API não passa por `ruff`, e o frontend não tem ESLint.

## Padrões que reduzem o custo de mudar

**Portas e injeção.** O domínio pede o LLM e a busca a interfaces em `app/core/`. A implementação concreta é escolhida em um único arquivo, `app/dependencias.py`. Trocar o Ollama por outro servidor não muda nenhum agente.

**Repositório duplo.** Cada repositório tem uma versão Postgres e uma em memória, e o mesmo teste de contrato roda nas duas. Os testes unitários não precisam de banco, e a versão em memória não se afasta da real sem que um teste falhe.

**Contratos entre agentes.** Os agentes trocam modelos Pydantic com `extra="forbid"`. Um campo novo ou errado quebra na hora, e não três etapas depois. Cada contrato tem um dono ([Contratos e donos](../plataforma/arquitetura.md#contratos-e-donos)).

**Configuração por ambiente.** Modelos, limites e prazos ficam em `api/app/core/config.py`, com valor padrão e comentário. Mudar um modelo é mudar uma variável.

**Base versionada.** A base científica é publicada como versão nova e ativada por um ponteiro. Voltar atrás é um `UPDATE`, sem novo deploy.

## Estratégia de testes

| Camada | O que roda | Precisa de | No CI |
| :-- | :-- | :-- | :-- |
| Unidade e rotas | repositórios em memória e LLM falso | nada | sim |
| Integração | Postgres com pgvector: isolamento, exclusão, migrações | Postgres | sim |
| Métricas | fórmulas e cenários determinísticos dos agentes | nada | sim |
| Frontend | tipos e build | Node | sim |
| Jornada inteira | `make smoke`, com modelos reais | Ollama, Postgres, API | não |
| Qualidade dos agentes | runners de `pesquisa/metricas` com LLM e juiz | Ollama | não |

Última execução da `develop`:

| Suíte | Passaram | Pulados |
| :-- | --: | --: |
| API | 918 | 25 |
| Ingestão | 171 | não registrado |
| Pesquisa | 103 | não registrado |

O que exige modelo real fica fora do CI, porque o executor do GitHub não tem GPU. Por isso, trocar um prompt ou modelo exige rodar a harness à mão e registrar o relatório. A cobertura de linhas não é medida, e o frontend não tem teste automatizado de componente nem de navegação.

## Dependências

- `api/requirements.txt` e `ingestao/requirements.txt` fixam versões exatas; a web usa `package-lock.json` com `npm ci`.
- O CI instala Python 3.12 e Node 22, as mesmas versões dos Dockerfiles.
- A atualização é manual: não há Dependabot nem Renovate, e o CI não procura vulnerabilidades conhecidas.

## Dívidas conhecidas

| Dívida | Onde | Por que importa | Sugestão |
| :-- | :-- | :-- | :-- |
| Arquivos muito grandes | `jornada/service.py` (53 KB), `fluxo/service.py` (51 KB), `jornada/repositorio.py` (47 KB), `PlanoSemana.tsx` (44 KB) | mudança pequena exige ler muito código, e dois PRs colidem fácil | separar por caso de uso |
| Duas superfícies HTTP | `/fluxo/*` (usada pela web) e `/api/v1/*` (`jornada`) | a mesma regra precisa ser mantida em dois lugares | decidir qual fica |
| Duas migrações `007` | `scripts/sql/app/007_fluxo_agenda.sql` e `007_maestro.sql` | a ordem depende do nome, não do número | renumerar a próxima e conferir no CI |
| Migrações sem registro | `make migrate` reaplica todos os arquivos | depende de cada script ser idempotente, e não há como saber o que já rodou | tabela de versões |
| `httpx` em versões diferentes | 0.29.0 na API, 0.28.1 na ingestão | as duas não instalam no mesmo ambiente | alinhar |
| Duas implementações de cifra | `core/cifra.py` e `jornada/criptografia.py` | ver [Segurança e Privacidade](../plataforma/seguranca-e-privacidade.md#cifra-das-credenciais) | manter só a AES-256-GCM |
| `core/rastreio.py` importa `app.infra` | `api/app/core/` | inverte a direção das camadas, e nenhum contrato cobre isso | porta de auditoria em `core` |
