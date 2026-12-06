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

```bash
cp api/.env.example api/.env        # e ajuste se precisar
make indice                         # índice vetorial a partir da base legada (uma vez)
make up                             # api, web e db
make smoke                          # jornada inteira contra a API (opcional, leva ~1 min)
```

- Web em `http://localhost:3000`, API em `http://localhost:8000/docs`.
- `make down` derruba tudo. Os dados do estudante (`api/data`) e o índice (`api/chroma_db`) ficam no disco e sobrevivem ao `down`.
- No Linux, o Ollama precisa escutar fora do localhost para o container alcançá-lo:

```bash
OLLAMA_HOST=0.0.0.0 ollama serve
```

## Índice vetorial

O `make indice` lê `pesquisa/dados/base_legada/` em ordem fixa, corta em trechos de 500 caracteres com 50 de sobreposição e grava no ChromaDB com IDs determinísticos. Rodar de novo não duplica trechos. Sem `make` (por exemplo no Windows):

```powershell
cd api
.\.venv\Scripts\python.exe -m app.modules.rag.indice
```

O `GET /health` confere o índice sem chamar o Ollama: `status: "ok"` com `indice.existe: true` quando há trechos, ou `status: "degraded"` com um aviso para rodar `make indice` ou `python -m ingestao publicar`.

Caminho do índice até a demo:

1. `make indice` gera a coleção padrão (`residencia_ia_semana2`) a partir da base legada, para subir do zero.
2. A ingestão ([Ingestão](ingestao.md)) leva os artigos pela bronze, prata e ouro, com portão de qualidade.
3. `python -m ingestao publicar` grava uma coleção versionada e troca `api/chroma_db/ativa.json`; `rollback` volta à anterior sem reiniciar a API.
4. Os materiais enviados por cada estudante ficam em coleções próprias (`materiais_<slug>_<hash>`), fora desse ciclo.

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

A web sobe sem API nenhuma com `NEXT_PUBLIC_API_MODE=mock` (padrão do `npm run dev`). As respostas vêm das fixtures em `web/src/mocks`, que o CI confere contra os contratos da API (`validar-mocks`). Serve para trabalhar nas telas; não serve para a demonstração.

## Testes

```bash
cd api && python -m pytest -q           # sem Ollama: os agentes com LLM viram fakes
cd web && npx tsc --noEmit && npm run build
make smoke                              # com a API e o Ollama de verdade
```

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
| `api/data` ou `api/chroma_db` com dono root | Pastas criadas pelo Docker | `make up` cria as pastas antes; se já existirem, `sudo chown -R $USER api/data api/chroma_db` |
