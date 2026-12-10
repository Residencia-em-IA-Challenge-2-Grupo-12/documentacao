# Próximos passos e propostas em discussão

Esta página consolida o resumo executivo para decisão do grupo após a entrega funcional do épico [13] (`feat/migracao-study-atlas`), conectando as decisões em aberto aos documentos detalhados em duas camadas (resumo para decisão humana e playbook técnico para agentes de desenvolvimento) reunidos nesta documentação.

- **Índice executivo e checklist de consultas:** [Decisões e próximos passos](propostas/README.md)
- **Checklist de alinhamento:** [Issue `studybuddy#174`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/174)
- **ADRs relacionados:** [ADR-0007](../decisoes/0007-google-calendar-somente-leitura.md), [ADR-0008](../decisoes/0008-escrita-agenda-writegate.md) e [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md)

## Mapa das cinco propostas

| Proposta | Foco principal | Quem consultar | Encaminhamento recomendado |
| --- | --- | --- | --- |
| [01 · Postgres e tabelas](propostas/01-reconciliacao-postgres-e-tabelas.md) | Reconciliar `feat/migracao-study-atlas` com `develop` ([PR #172](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/172), [PR #175](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/175) e [PR #176](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/176)), remover sobras de Chroma, unificar AES-256-GCM em `BYTEA`, portar a imutabilidade do `#145`, trocar travas locais por `SELECT ... FOR UPDATE`, estender a exclusão LGPD (resolvendo o conflito de auditoria SQLite -> Postgres de `rastreio.py`) e testar tudo no PG17 real em vez de `fakes_pg.py`. | Luísa e `@redjsun` | Primeira frente após o aceite da Bancada (`#146`). |
| [02 · Autenticação e OAuth](propostas/02-autenticacao-cookie-e-google-oauth.md) | Adotar cookie `HttpOnly; SameSite=Lax; Secure` no FastAPI (com CORS explícito, CSRF e callback `303`) para viabilizar Google Calendar OAuth real no navegador sem adicionar `Better Auth`, além do checklist de `Test Users` no Google Cloud Console (`#154`). | `@redjsun` e grupo | Executar depois da Proposta 01 se a banca exigir contas Google reais; **CalendarPit** já cobre a demo reprodutível do `#146`. |
| [03 · Frontend e protótipo](propostas/03-frontend-146-e-prototipo-e8a9982.md) | Alinhar `#146` ao protótipo `origin/feat/prototipo @ e8a9982` mantendo três adaptações para o contrato real (sincronização opt-in conforme ADR-0008, acesso direto a `/materiais` e `/compromissos` + atalho `+`, e restauração de `"Exportar meus dados"`) e registrando os seis fluxos adiados. | Eliane e grupo | Validar a Bancada `#146` ([PR `studybuddy#179`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/179)) agora e deliberar cada fluxo extra individualmente. |
| [04 · LLM ao vivo, Vault, ORM e PDFs](propostas/04-spikes-llm-vault-orm-e-pdfs.md) | Guiar os três checkpoints de teste com LLM real (`pesquisa/` hoje, `ProvedorLLM` DI `#153` sem travas de banco — complementado pelos perfis configuráveis do [PR `studybuddy#200`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/200) — e RAG da Jornada em `app.material_trechos`), os gatilhos objetivos para `#148` (SQLite + FTS5) e SQLAlchemy/Alembic, e a separação de PDFs de planejamento vs. perguntas livres. | Grupo e Luísa | Avaliações offline com LLM podem rodar já; persistência RAG e spikes dependem da reconciliação. |
| [05 · Métricas e rotas legadas](propostas/05-metricas-e-limpeza-legado.md) | Esclarecer que `ocupacao_max <= 75%` é meta de relatório (explicando cenários de sobrecarga como `sem_espaco` em 85,71%), comparar avaliação estratificada vs. limite opcional de bem-estar, e planejar a retirada de `/fluxo/*` após a correção de `state` do PR `#176` (`#173`). | Grupo e `@redjsun` | Estratificar relatório agora e definir janela/critérios para aposentar `/fluxo/*`. |

## Ordem sugerida após o épico [13]

1. Concluir o aceite da Bancada Diária Unificada (`#146`) com **CalendarPit**.
2. Executar a **Proposta 01** e integrar `feat/migracao-study-atlas` na `develop` com suíte real em PG17.
3. Deliberar e priorizar as **Propostas 02, 03, 04 e 05** conforme o formato da banca e os gatilhos acordados pelo grupo.
