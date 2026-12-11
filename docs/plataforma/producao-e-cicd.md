# Produção e CI/CD

O que o CI verifica, como a aplicação é empacotada e qual é a estratégia de deploy proposta. O passo a passo para subir na sua máquina está em [Execução e Implantação](execucao.md); as regras de branch e pull request, em [Fluxo de Desenvolvimento](../engenharia/fluxo-de-desenvolvimento.md).

!!! info "Estado"
    - **Implementado:** CI com quatro jobs e conferência de origem na `main`, imagens Docker, `docker-compose.yml` com healthchecks, publicação automática deste site.
    - **Planejado:** entrega contínua (CD), registro de imagens, ambiente de homologação e hospedagem. A aplicação roda hoje em uma máquina local.

## Visão geral

[![Diagrama de implantação: o pull request dispara os quatro jobs do GitHub Actions e a máquina local é atualizada à mão; o registro de imagens e a máquina virtual com GPU aparecem tracejados porque ainda não existem](../assets/diagramas/implantacao-cicd.png)](../assets/diagramas/implantacao-cicd.png)

*Do commit à produção. Tracejado é o que ainda não existe.*

## Integração contínua

O [workflow](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/.github/workflows/ci.yml) roda em todo pull request e push para `main` e `develop`. Um push novo na mesma branch cancela a execução anterior. O token do workflow só tem permissão de leitura.

| Job | O que verifica | Duração |
| :-- | :-- | --: |
| `Backend (FastAPI)` | aplica as migrações `rag`, `app` e `auditoria` em um Postgres 17 real; ChromaDB ausente; sintaxe e imports; `lint-imports`; testes unitários e de integração; mocks da web contra os contratos da API | 55 a 113 s |
| `Ingestão (dados e imagens Docker)` | aplica todas as migrações; `ruff`; testes; `docker compose config`; build das imagens da ingestão, da API e da web | 84 a 100 s |
| `Pesquisa (métricas e modelos)` | os 103 testes de `pesquisa/`: fórmulas das métricas, agentes e harness de modelos | 23 a 24 s |
| `Frontend (Next.js)` | `npm ci`, mocks em sincronia com as fixtures, `tsc --noEmit` e `next build` | 39 a 56 s |

Nas 90 execuções registradas até 2026-12-11, 89 terminaram com sucesso. Nenhum job chama um LLM: os testes usam modelos falsos.

### Checks obrigatórios {: #checks-obrigatorios }

| Job | Roda no PR | Bloqueia o merge |
| :-- | :-: | :-: |
| `Backend (FastAPI)` | sim | sim |
| `Frontend (Next.js)` | sim | sim |
| `Ingestão (dados e imagens Docker)` | sim | sim |
| `Pesquisa (métricas e modelos)` | sim | sim |
| `Origem (só a develop entra na main)` | só em PR para a `main` | sim, na `main` |

Os quatro primeiros valem para a `develop` e a `main`, desde 2026-12-11. Até essa data, só `Backend` e `Frontend` bloqueavam o merge.

O job `Origem` fica em um workflow separado, `main.yml`, e reprova o PR se:

- a origem não for a `develop` deste repositório;
- a `main`, depois do merge, ficar com algum conteúdo diferente da `develop`.

Quem decide o que bloqueia é a proteção da branch, no GitHub, e não o `ci.yml`. Ela identifica o check pelo nome do job. Ao criar ou renomear um job, é preciso atualizar a proteção: sem isso, o job novo não bloqueia o merge, e um job renomeado deixa os PRs à espera de um check que não existe mais.

### CI/CD desta documentação

O repositório da documentação tem CI e CD:

1. toda branch passa por `lint` (markdownlint) e `build` (`mkdocs build --strict`, que falha com link quebrado);
2. o merge na `main` roda os dois de novo e publica o site no GitHub Pages.

## Containers

| Serviço | Imagem | Porta | Verificação de saúde |
| :-- | :-- | :-- | :-- |
| `web` | Node 22 Alpine, três estágios, saída *standalone*, usuário sem privilégio | 3000 | não tem |
| `api` | Python 3.12 slim | 8000 | `GET /health` a cada 10 s |
| `db` | `pgvector/pgvector:pg17` | 5433, só em `127.0.0.1` | `pg_isready` a cada 2 s |
| `ingestao` | Python 3.12 slim | nenhuma | não tem |
| Ollama | no host, fora do Docker | 11434 | campo `ollama` do `/health` |

- A `api` só sobe depois do `db` saudável, e a `web`, depois da `api`.
- O Ollama fica no host para usar a GPU; no macOS, um container não a enxerga.
- Os dados ficam no volume `ingestao-db`. `make down` não o apaga.
- A API conecta como `studybuddy_app`, papel sem privilégio de administrador; as migrações usam o usuário mantenedor.

## Estratégia de deploy proposta

!!! warning "Planejado"
    Nada desta seção está em operação. A escolha parte do que o código já exige: modelos locais ([ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md)), um banco só e tráfego pequeno no piloto.

    O [Estudo de Produção](estudo-de-producao.md) compara esta proposta com outros quatro cenários e recomenda uma máquina sem GPU com LLM remoto. Enquanto o grupo não decidir, vale o ADR-0009 e a proposta abaixo.

**Onde:** uma máquina virtual com GPU, com o mesmo `docker-compose.yml` e o Ollama instalado no host. A memória vem dos modelos carregados juntos ([Custos](custos.md#memoria-por-modelo)).

| Etapa | Como |
| :-- | :-- |
| 1. Versão | pull request da `develop` para a `main`, com tag `vX.Y.Z` |
| 2. Imagens | o CI constrói e envia ao GitHub Container Registry com a tag da versão |
| 3. Homologação | mesma composição, com banco próprio e dados fictícios; roda `make smoke` |
| 4. Backup | `pg_dump` antes de qualquer migração |
| 5. Migração | `make migrate`, com scripts que só acrescentam |
| 6. Troca | `docker compose up -d --wait` com a tag nova |
| 7. Conferência | `/health` com `status: ok` e `make smoke` |
| 8. Volta | subir a tag anterior; a base científica volta com `python -m ingestao rollback` |

**Segredos.** Ficam no `.env` do servidor, fora do Git. Antes de publicar, é preciso trocar os valores de desenvolvimento que estão no repositório: `CREDENCIAIS_CHAVE`, a senha do Postgres e a do papel `studybuddy_app`.

**Rede.** Um proxy com TLS na frente de `web` e `api`, com `CORS_ORIGINS` e `NEXT_PUBLIC_API_URL` no domínio final. A `web` embute o endereço da API no build, então cada ambiente precisa da própria imagem ou de um domínio único com a API em um caminho. Banco e Ollama não ficam expostos.

**Dados.** Backup diário do Postgres, guardado em outra máquina, com teste de restauração. A cópia também contém dado pessoal e precisa de prazo de retenção.

**Ingestão.** O serviço `ingestao` coleta continuamente, e o job do Databricks processa prata e ouro todo dia às 03:00. Publicar na base da API continua sendo um comando manual, que passa pelo portão.

### Escala

| Gargalo | Sinal | Saída |
| :-- | :-- | :-- |
| Ollama atende poucas gerações por vez | p95 por agente sobe com mais usuários simultâneos | fila, modelo único por máquina ou mais GPUs |
| Agendador do check-in roda dentro da API | várias réplicas repetem a conferência | a restrição única por dia em `app.notificacoes` já impede aviso repetido |
| `WriteGate` vale por processo | duas réplicas não dividem a fila de escrita na agenda | já coberto: com Postgres, uma trava no banco (*advisory lock*) serializa as escritas entre processos |

## O que não existe

| Falta | Consequência | Próximo passo |
| :-- | :-- | :-- |
| CD | publicar depende de alguém rodar os comandos | workflow disparado pela tag |
| Registro de imagens | o CI constrói as imagens e descarta | publicar no GitHub Container Registry |
| Homologação | o primeiro ambiente parecido com produção é a produção | segunda composição com dados fictícios |
| Tags e releases | não há como dizer qual versão está rodando | tag a cada publicação na `main` |
| Teste com modelo real no CI | regressão de prompt só aparece na harness manual | executor próprio com GPU, rodando à noite |
| Análise de vulnerabilidades | dependência insegura passa despercebida | Dependabot e análise das imagens |
| Backup automático | perda do volume é perda total | rotina diária de `pg_dump` |
