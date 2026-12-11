# Execução e Implantação

Como subir o StudyBuddy do zero ([12.3]). Os comandos rodam na raiz do repositório da plataforma ([studybuddy](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy)), salvo quando indicado.

## Pré-requisitos

| O quê | Versão | Para quê |
| :-- | :-- | :-- |
| Docker com Compose | recente | `make up` |
| Ollama | recente, no host | todos os modelos |
| Python | 3.12 | índice, testes, modo desenvolvimento |
| Node | 22 | web em modo desenvolvimento |
| Memória | 16 GB recomendados | modelos de 4 a 8 B parâmetros |

Modelos a baixar (cerca de 31 GB no total):

```bash
ollama pull bge-m3
ollama pull qwen3:8b
ollama pull llama3.1:8b
ollama pull qwen3:4b-q8_0
ollama pull phi4-mini
ollama pull qwen3.5:4b
ollama pull gemma4:e4b
```

Os três primeiros bastam para o plano e o assistente. Com `MAESTRO_LLM=false` o plano funciona até sem Ollama.

## Subir com Docker

Na primeira vez, nesta ordem:

```bash
cp api/.env.example api/.env        # e ajuste se precisar
make up                             # api, web e db (Postgres 17 + pgvector), esperando ficarem saudáveis
make migrate                        # aplica scripts/sql/ (bronze, rag, app, auditoria); pode repetir sem efeito
make indice                         # base científica de demonstração em rag.chunks (precisa do Ollama com bge-m3)
make smoke                          # jornada inteira contra a API (leva ~1 min com os modelos carregados)
```

| Alvo do `Makefile` | O que faz |
| :-- | :-- |
| `make up` / `make down` | sobe ou derruba `api`, `web` e `db` com `docker compose` |
| `make db` / `make db-down` | só o Postgres (porta 5433 no `127.0.0.1`; `INGESTAO_DB_PORT` muda a porta) |
| `make migrate` | aplica todas as migrações de `scripts/sql/` no banco `studybuddy` (há também `migrate-bronze`, `migrate-rag`, `migrate-app`, `migrate-auditoria`) |
| `make indice` | `cd api && python -m app.modules.rag.indice`: gera o índice no pgvector a partir de `pesquisa/dados/base_legada/` |
| `make smoke` | `cd api && python smoke.py`: percorre a jornada contra a API rodando (fora do CI) |
| `make ingestao-test` | testes da ingestão, num banco `studybuddy_test` recriado a cada rodada |

- Web em `http://localhost:3000`, API em `http://localhost:8000/docs`.
- `make indice` e `make smoke` rodam no host com o Python de `api/.venv` (se existir) e falam com o Postgres em `localhost:5433` (o `DATABASE_URL` padrão do `api/.env.example`).
- `make down` derruba tudo. Os dados do estudante, a base científica e a auditoria ficam no volume `ingestao-db` do Postgres e sobrevivem ao `down`.
- No Linux, o Ollama precisa escutar fora do localhost para o container alcançá-lo:

```bash
OLLAMA_HOST=0.0.0.0 ollama serve
```

Sem `make` (por exemplo no Windows), as migrações podem ser aplicadas pelo próprio container do banco, na mesma ordem do `Makefile`:

```powershell
docker compose up -d --build --wait api web db
foreach ($schema in "bronze", "rag", "app", "auditoria") {
  Get-ChildItem "scripts/sql/$schema/*.sql" | Sort-Object Name | ForEach-Object {
    Get-Content $_.FullName -Raw | docker compose exec -T db psql -U studybuddy -d studybuddy -v ON_ERROR_STOP=1 -q
  }
}
cd api
.\.venv\Scripts\python.exe -m app.modules.rag.indice
.\.venv\Scripts\python.exe smoke.py
```

## Índice vetorial

O `make indice` lê `pesquisa/dados/base_legada/` em ordem fixa, corta em trechos de 500 caracteres com 50 de sobreposição e grava em `rag.chunks` (pgvector) com IDs determinísticos, apontando `rag.publicacao_ativa` para a versão `residencia_ia_semana2`. Rodar de novo não duplica trechos.

O `GET /health` confere o índice sem chamar o Ollama: `status: "ok"` com `indice.existe: true` quando há trechos, ou `status: "degraded"` com um aviso para rodar `make indice` ou `python -m ingestao publicar`. O campo `ollama` mostra `ok`, `erro` ou `indisponivel`.

Caminho do índice até a demo:

1. `make indice` gera a versão padrão (`residencia_ia_semana2`) a partir da base legada, para subir do zero.
2. A ingestão ([Ingestão](ingestao.md)) leva os artigos pela bronze, prata e ouro, com portão de qualidade.
3. `python -m ingestao publicar` grava uma versão nova em `rag.chunks` e troca o ponteiro `rag.publicacao_ativa`; `rollback` volta à anterior sem reiniciar a API.
4. Os materiais enviados por cada estudante ficam em `app.material_trechos`, isolados por estudante, fora desse ciclo.

## Modo desenvolvimento (sem Docker)

API:

```bash
cd api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload       # http://localhost:8000/docs
```

Web, em outro terminal:

```bash
cd web
npm ci
NEXT_PUBLIC_API_MODE=real npm run dev   # http://localhost:3000
```

Para testar sem login, use `AUTH_OBRIGATORIA=false` no `api/.env`: as rotas aceitam o header `X-Estudante-Id`.

## Modo mock

A web sobe sem API nenhuma com `NEXT_PUBLIC_API_MODE=mock` (o padrão é `real`). As respostas vêm das fixtures em `web/src/mocks`. Para conferir se elas seguem os contratos da API, rode `node web/scripts/sincronizar-mocks.mjs --check` e `python web/scripts/validar-mocks.py`; o CI ainda não faz isso ([Produção e CI/CD](producao-e-cicd.md#checks-obrigatorios)). Serve para trabalhar nas telas; não serve para a demonstração.

## Testes

```bash
cd api && python -m pytest -q           # sem Ollama e sem Postgres: repositórios em memória e fakes no lugar dos LLMs
cd api && lint-imports                  # regras de camadas (api/.importlinter), também no CI
cd web && npx tsc --noEmit && npm run build
make smoke                              # com a API, o Postgres e o Ollama de verdade
```

Os testes que exigem Postgres com pgvector rodam só com `RAG_TEST_DATABASE_URL` definida, como no CI (`postgresql://studybuddy:studybuddy@localhost:5433/studybuddy_test`).

## Com Google Calendar

Sem agenda conectada, a API usa a `AgendaLocal`, que deriva as janelas do perfil e dos compromissos fixos; a demonstração roda assim. Para ler um Google Calendar de verdade ([ADR-0007](../decisoes/0007-google-calendar-somente-leitura.md); a escrita usa outra credencial, [ADR-0008](../decisoes/0008-escrita-agenda-writegate.md)), preencha `GOOGLE_CALENDAR_CLIENT_ID`, `GOOGLE_CALENDAR_CLIENT_SECRET`, `GOOGLE_CALENDAR_REDIRECT_URI`, `GOOGLE_CALENDAR_ID` e `CREDENCIAIS_CHAVE` no `api/.env`. O passo a passo está em [Arquitetura, Como rodar](arquitetura.md#como-rodar).

## Ingestão (opcional)

Só para atualizar a base de artigos; a aplicação roda com o índice local. Passo a passo em [Ingestão](ingestao.md): `make db`, `make migrate`, `python -m ingestao buscar`, `baixar`, `sincronizar` e, depois do job do Databricks, `publicar`.

## Problemas comuns

| Sintoma | Causa provável | Como resolver |
| :-- | :-- | :-- |
| `/health` mostra `"ollama": "indisponivel"` | Ollama fechado ou, no Linux, ouvindo só em localhost | `OLLAMA_HOST=0.0.0.0 ollama serve` e `make up` de novo |
| `/assistente/perguntar` responde 503 | Índice ausente | `make indice` |
| Toda rota da jornada responde 401 | Sem sessão | Entre pela tela `/entrar`; em desenvolvimento, `AUTH_OBRIGATORIA=false` |
| Plano demora mais de um minuto | Modelos carregando pela primeira vez | Rode `make smoke` antes, para aquecer os modelos |
| Upload de PDF lento ou estourando o tempo | Máquina só com CPU | `MULTIMODAL_RESOLUCAO_MAX=768` e `OLLAMA_TIMEOUT_MULTIMODAL=240` |
| A web mostra "modo mock" | Web compilada sem `NEXT_PUBLIC_API_MODE=real` | Defina a variável e compile de novo |
| `make indice` ou a API falham com `relation "rag.chunks" does not exist` (ou outra tabela) | Migrações não aplicadas | `make migrate` |
| `make indice` não conecta no banco | Postgres fora ou em outra porta | `make db`; confira `DATABASE_URL` no `api/.env` e `INGESTAO_DB_PORT` |
| Conectar a agenda responde 503 | Sem `CREDENCIAIS_CHAVE` (ou `AUDITORIA_SAL`) no `api/.env` | Gere uma chave e reinicie a API (ver [Arquitetura](arquitetura.md#como-rodar)) |
