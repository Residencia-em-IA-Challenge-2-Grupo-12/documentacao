#!/usr/bin/env python3
"""Gera os diagramas UML do site: SVG nesta pasta (editável) e PNG em docs/assets/diagramas/.

    python3 diagramas/gerar.py                 # todos
    python3 diagramas/gerar.py contexto        # só um
Precisa do Google Chrome (ou defina CHROME com o caminho de um Chromium).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from uml import Diagrama, Sequencia

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI.parent / "docs" / "assets" / "diagramas"
CHROME = os.environ.get("CHROME", "google-chrome")


# ---------------------------------------------------------------- estrutura
def contexto():
    d = Diagrama(1060, 560, "cmp", "Contexto do StudyBuddy")
    d.ator(75, 125, "Estudante")
    d.subsistema(180, 65, 540, 450, "StudyBuddy")
    d.comp(210, 125, 170, 74, "Web", "Next.js"); d.comp(510, 125, 180, 74, "API", "FastAPI")
    d.comp(510, 255, 180, 74, "Banco", "PostgreSQL 17 + pgvector"); d.comp(210, 370, 170, 74, "Ingestão", "CLI")
    d.comp(830, 85, 190, 66, "Google Calendar", "opcional", "external"); d.comp(830, 175, 190, 66, "Ollama", "modelos locais", "external")
    d.comp(830, 342, 190, 66, "Databricks", "bronze, prata e ouro", "external"); d.comp(830, 432, 190, 70, "APIs científicas", "Europe PMC, OpenAlex,\nDOAJ, Semantic Scholar", "external")
    d.linha([(95, 162), (210, 162)], "assoc", "usa", (135, 150))
    d.linha([(380, 162), (510, 162)], "dep", "HTTP + Bearer", (445, 150))
    d.linha([(690, 140), (830, 140)], "dep", "OAuth 2.0", (775, 128)); d.linha([(690, 188), (830, 188)], "dep", "HTTP", (775, 176))
    d.linha([(600, 199), (600, 255)], "dep", "SQL", (600, 226))
    d.linha([(380, 385), (600, 385), (600, 329)], "dep", "publicar", (480, 385))
    d.linha([(380, 405), (790, 405), (790, 375), (830, 375)], "dep", "sincronizar", (660, 405))
    d.linha([(295, 444), (295, 470), (830, 470)], "dep", "coletar artigos", (560, 470))
    return d


def implantacao_containers():
    d = Diagrama(1080, 640, "deployment", "StudyBuddy")
    d.no(235, 80, 560, 530, "device", "Máquina de execução"); d.no(255, 140, 510, 275, "executionEnvironment", "docker compose")
    d.no(400, 480, 300, 100, "executionEnvironment", "Ollama :11434", "bge-m3 e os LLMs locais")
    d.no(35, 195, 140, 80, "device", "Navegador", "do estudante"); d.no(35, 455, 140, 90, "external", "APIs científicas", "Europe PMC, DOAJ,\nOpenAlex...")
    d.no(890, 195, 150, 80, "external", "Google Calendar", "opcional"); d.no(890, 420, 150, 90, "external", "Databricks", "bronze, prata\ne ouro")
    d.comp(280, 195, 190, 80, "web :3000", "Next.js 15", "artifact"); d.comp(550, 195, 190, 80, "api :8000", "FastAPI", "artifact")
    d.comp(280, 320, 190, 80, "ingestao", "CLI em segundo plano", "artifact"); d.comp(550, 320, 190, 80, "db :5433", "PostgreSQL 17 + pgvector", "artifact")
    d.linha([(187, 235), (280, 235)], "assoc", "páginas", (211, 223))
    d.linha([(105, 275), (105, 298), (510, 298), (510, 255), (550, 255)], "dep", "REST + JSON", (365, 298))
    d.linha([(645, 275), (645, 320)], "dep", "SQL", (645, 295)); d.linha([(740, 220), (890, 220)], "dep", "OAuth 2.0", (845, 208))
    d.linha([(740, 250), (780, 250), (780, 530), (712, 530)], "dep", "HTTP", (780, 490)); d.linha([(470, 360), (550, 360)], "dep", "publicar", (510, 347))
    d.linha([(330, 400), (330, 530), (400, 530)], "dep", "HTTP", (330, 500)); d.linha([(420, 400), (420, 445), (890, 445)], "dep", "SQL Warehouse", (600, 445))
    d.linha([(280, 370), (215, 370), (215, 500), (187, 500)], "dep", "HTTPS", (211, 430))
    return d


def implantacao_cicd():
    d = Diagrama(1180, 610, "deployment", "Integração contínua e entrega")
    d.no(35, 85, 190, 230, "external", "GitHub")
    d.comp(50, 140, 160, 64, "pull request", "", "artifact"); d.comp(50, 232, 160, 64, "develop / main", "", "artifact")
    d.no(310, 85, 520, 250, "executionEnvironment", "GitHub Actions")
    js = [("Backend", "pytest com Postgres real,\nmigrações e lint-imports"), ("Ingestão", "pytest, ruff e build das\nimagens api, web e ingestao"),
          ("Pesquisa", "métricas e harness de modelos"), ("Frontend", "mocks, tsc e next build")]
    for i, (n, s) in enumerate(js):
        d.comp(328 + (i % 2) * 248, 138 + (i // 2) * 98, 234, 84, n, s, "job")
    d.linha([(210, 172), (310, 172)], "dep", "dispara", (272, 160))
    d.linha([(310, 264), (210, 264)], "dep", "libera\no merge", (262, 240))
    d.no(920, 85, 210, 130, "external", "Registry de imagens", "não existe", True)
    d.no(920, 310, 210, 250, "device", "VM com GPU", trac=True)
    d.comp(937, 360, 176, 70, "docker compose", "api, web, db", "artifact", True); d.comp(937, 445, 176, 60, "Ollama", "", "artifact", True)
    d.txt(1025, 534, "proposta", 12)
    d.linha([(842, 160), (920, 160)], "plano", "publica", (880, 148)); d.linha([(1025, 215), (1025, 298)], "plano", "CD", (1025, 255))
    d.no(310, 470, 520, 90, "device", "Máquina local (hoje)", "make up, make migrate e make indice, à mão")
    d.linha([(130, 315), (130, 515), (310, 515)], "dep", "git pull", (215, 515))
    d.txt(40, 584, "Cinza tracejado: ainda não existe. Os quatro jobs são exigidos para o merge na develop e na main.", 12, "start", ital=True)
    return d


def implantacao_piloto():
    d = Diagrama(1180, 610, "deployment", "Piloto em produção (proposta)")
    d.no(35, 215, 150, 90, "device", "Navegador", "do estudante")
    d.no(270, 85, 560, 400, "device", "VM em São Paulo, sem GPU", "docker compose")
    d.comp(290, 215, 130, 90, "proxy", "Caddy, TLS :443", "artifact")
    d.comp(480, 150, 150, 76, "web :3000", "Next.js", "artifact"); d.comp(480, 290, 150, 76, "api :8000", "FastAPI", "artifact")
    d.comp(670, 290, 145, 76, "db :5432", "PostgreSQL, pgvector", "artifact"); d.comp(480, 395, 150, 72, "ollama :11434", "bge-m3 em CPU", "artifact")
    d.no(940, 85, 200, 80, "external", "Registro de imagens", "GHCR"); d.no(940, 225, 200, 80, "external", "Google", "login e agenda")
    d.no(940, 355, 200, 90, "external", "LLM remoto", "só papéis de texto"); d.no(670, 520, 160, 66, "external", "Backup cifrado")
    d.linha([(197, 260), (290, 260)], "dep", "HTTPS", (238, 248)); d.linha([(420, 235), (450, 235), (450, 188), (480, 188)], "dep", "app.", (450, 212))
    d.linha([(420, 285), (450, 285), (450, 328), (480, 328)], "dep", "api.", (450, 307)); d.linha([(630, 328), (670, 328)], "dep", "SQL", (650, 316))
    d.linha([(555, 366), (555, 395)], "dep"); d.linha([(940, 125), (842, 125)], "dep", "imagens", (890, 113))
    d.linha([(600, 290), (600, 262), (940, 262)], "dep", "OAuth 2.0", (890, 250)); d.linha([(615, 366), (615, 381), (940, 381)], "dep", "HTTPS", (890, 369))
    d.linha([(742, 366), (742, 508)], "dep", "pg_dump", (742, 455))
    d.txt(40, 584, "Só o proxy fica exposto à internet. Nada deste desenho está no ar.", 12, "start", ital=True)
    return d


def componentes_backend():
    d = Diagrama(1100, 690, "pkg", "Camadas do backend (api/app)")
    camadas = [("Apresentação", ["router.py", "schemas HTTP", "middlewares"], "recebe HTTP, valida, chama o service e traduz erro em status"),
               ("Aplicação", ["service.py"], "casos de uso: orquestra domínio e repositórios"),
               ("Domínio", ["agentes", "guardrails", "contratos e regras"], "regras puras: não conhece HTTP, banco, LLM nem Google"),
               ("Infraestrutura", ["repositorio_pg.py", "app/infra"], "Postgres/pgvector, Ollama, Google Agenda, MLflow e cifra")]
    for k, (nome, partes, papel) in enumerate(camadas):
        y = 65 + k * 148
        d.pacote(50, y, 610, 104, nome); d.txt(355, y + 86, papel, 12)
        x0 = 355 - (len(partes) * 190 - 15) / 2
        for n, parte in enumerate(partes):
            d.ret(x0 + n * 190, y + 34, 175, 32); d.txt(x0 + n * 190 + 87.5, y + 50, parte, bold=True)
    d.linha([(355, 169), (355, 235)], "dep", "«use»", (355, 196)); d.linha([(355, 317), (355, 383)], "dep", "«use»", (355, 344))
    d.linha([(355, 531), (355, 465)], "real"); d.txt(372, 488, "implementa as interfaces do domínio", 12, "start")
    d.comp(790, 213, 250, 104, "dependencias.py", "único lugar que escolhe\na implementação concreta")
    d.pacote(790, 361, 250, 104, "Portas (app/core)", "modelos_llm.py\nbusca_cientifica.py")
    d.linha([(660, 127), (915, 127), (915, 213)], "dep", "Depends()", (790, 115)); d.linha([(660, 425), (790, 425)], "dep", "«use»", (722, 413))
    d.linha([(1040, 265), (1065, 265), (1065, 565), (660, 565)], "dep", "«create»", (930, 565)); d.linha([(985, 317), (985, 383)], "dep", "liga às portas", (985, 344))
    d.txt(40, 655, "O lint-imports confere no CI que o domínio não importa fastapi, psycopg nem app.infra.", 12, "start", ital=True)
    return d


def classes_medalhao():
    d = Diagrama(1180, 400, "class", "Medalhão no Databricks (catálogo studybuddy)")
    for x, n in ((40, "bronze"), (440, "silver"), (840, "gold")):
        d.pacote(x, 65, 300, 270, n)
    d.comp(65, 105, 250, 70, "pdfs", "um arquivo por content_sha256", "volume"); d.tabela(65, 195, 250, "documentos_brutos", ["content_sha256 «PK»", "fonte, doi, licenca", "caminho_volume"])
    d.tabela(465, 100, 250, "documentos", ["content_sha256 «PK»", "idioma, status_portao"]); d.tabela(465, 210, 250, "secoes", ["secao_id, content_sha256", "pagina, titulo_secao", "versao_extrator"])
    d.tabela(865, 110, 250, "chunks", ["chunk_id", "versao_publicacao", "versao_chunker"]); d.tabela(865, 250, 250, "manifestos")
    d.linha([(590, 180), (590, 210)], "comp"); d.linha([(340, 200), (440, 200)], "dep", "portão", (385, 188)); d.linha([(740, 200), (840, 200)], "dep", "portão", (785, 188))
    d.txt(40, 362, "Cada chunk volta à seção e à página na prata e ao PDF original e à licença na bronze, pelo content_sha256.", 12, "start", ital=True)
    return d


def classes_schemas():
    d = Diagrama(1160, 790, "class", "Schemas do Postgres")
    d.pacote(30, 60, 770, 700, "app")
    h = d.tabela(60, 110, 190, "estudantes", ["estudante_id «PK»", "nome", "cronotipo", "sono_inicio, sono_fim", "expediente_inicio, _fim"])
    filhos = [("materiais", "*"), ("metas_estudo", "*"), ("checkins", "*"), ("historico_estudo", "*"), ("compromissos_fixos", "*"),
              ("contextos_snapshot", "*"), ("planos_confirmados", "*"), ("credenciais_agenda", "0..1")]

    def filhas(xo, yo, lista, y0):
        ys = [y0 + i * 38 for i in range(len(lista))]
        d.linha([(xo, yo), (320, yo)], "comp"); d.txt(xo + 26, yo - 10, "1", 12)
        d.linha([(320, min(ys[0] + 14, yo)), (320, max(ys[-1] + 14, yo))], "assoc")
        for (n, m), y in zip(lista, ys):
            d.tabela(370, y, 190, n); d.linha([(320, y + 14), (370, y + 14)], "assoc"); d.txt(360 if len(m) == 1 else 350, y + 5, m, 12)
    filhas(250, 175, filhos, 110)
    d.tabela(60, 440, 190, "contas", ["estudante_id «PK»", "email «unique»", "senha_hash", "consentido_em"])
    filhas(250, 480, [("sessoes", "*"), ("fluxo_agenda_registros", "*"), ("jornada_* (cerca de 20)", "*")], 440)
    d.tabela(60, 600, 190, "documentos"); filhas(250, 614, [("documento_materiais", "*"), ("material_trechos", "*")], 582)
    d.tabela(60, 690, 190, "maestro_sessoes"); filhas(250, 704, [("maestro_mensagens", "*")], 690)
    d.tabela(590, 582, 180, "notificacoes"); d.tabela(590, 620, 180, "eventos_produto")
    d.nota(590, 110, 185, "Row Level Security: a API\nsó vê as linhas do próprio\nestudante_id. O papel é o\nstudybuddy_app.")
    d.nota(590, 440, 185, "material_trechos guarda os\nvetores dos materiais\nenviados pelo estudante.")
    d.pacote(830, 60, 300, 300, "rag")
    d.tabela(860, 105, 240, "chunks", ["versao_publicacao, chunk_id «PK»", "artigo_id, secao, pagina", "texto, licenca, doi", "embedding vector(1024)"])
    d.tabela(860, 268, 240, "publicacao_ativa", ["versao_publicacao, tau"])
    d.linha([(980, 268), (980, 217)], "dep", "aponta para", (980, 244))
    d.pacote(830, 385, 300, 130, "auditoria"); d.tabela(860, 425, 240, "chamadas_llm"); d.tabela(860, 467, 240, "parametros")
    d.pacote(830, 540, 300, 220, "bronze")
    d.tabela(860, 580, 240, "execucoes"); d.tabela(860, 640, 100, "candidatos"); d.tabela(1010, 700, 90, "cursores"); d.tabela(860, 700, 140, "documentos_brutos")
    d.linha([(900, 608), (900, 640)], "comp"); d.linha([(1080, 608), (1080, 680), (945, 680), (945, 700)], "comp"); d.linha([(885, 668), (885, 700)], "assoc")
    return d


def pacotes_repositorio():
    d = Diagrama(1000, 500, "pkg", "studybuddy")
    d.pacote(50, 80, 200, 110, "web", "Next.js: app, modules,\nlib e mocks"); d.pacote(400, 80, 200, 110, "api", "FastAPI: core, infra,\nmodules e tests")
    d.pacote(740, 80, 210, 110, "pesquisa", "métricas, experimentos\ne notebooks"); d.pacote(400, 300, 200, 110, "scripts/sql", "migrações de app, rag,\nauditoria e bronze")
    d.pacote(740, 300, 210, 110, "ingestao", "busca, download, bronze,\nportão e publicação"); d.pacote(50, 300, 200, 110, ".github/workflows", "ci.yml")
    d.linha([(250, 145), (400, 145)], "dep", "HTTP", (325, 133)); d.linha([(740, 145), (600, 145)], "dep", "«import»", (672, 133))
    d.linha([(845, 190), (845, 322)], "dep", "«import»", (845, 240)); d.linha([(530, 190), (530, 322)], "dep", "usa as tabelas", (530, 240))
    d.linha([(740, 365), (600, 365)], "dep", "usa as tabelas", (672, 353)); d.linha([(250, 365), (400, 365)], "dep", "aplica no teste", (325, 353))
    d.txt(40, 452, "Na raiz: AGENTS.md (regras), Makefile (comandos) e docker-compose.yml. A documentação fica em outro repositório.", 12, "start", ital=True)
    return d


def componentes_research():
    d = Diagrama(1080, 500, "cmp", "Research Agent (versão do relatório)")
    for i, (n, s) in enumerate([("Perfil", "cronotipo, sono, refeições"), ("Check-in", "energia, sono, estresse"), ("Acervo", "disciplinas e prazos"), ("Google Calendar", "compromissos")]):
        d.comp(40, 70 + i * 92, 180, 70, n, s, "entrada")
    d.subsistema(290, 120, 260, 317, "Núcleo em código")
    d.comp(320, 165, 200, 66, "circadiano.py", "janelas e capacidade"); d.comp(320, 252, 200, 66, "acervo.py", "carga dos materiais"); d.comp(320, 345, 200, 66, "agenda.py", "compromissos da semana")
    d.comp(620, 65, 190, 66, "SQLite", "banco.py", "database"); d.comp(620, 200, 190, 70, "ContextoEstudante", "extra = forbid", "contrato")
    d.comp(850, 200, 190, 70, "ChromaDB", "20 artigos, 49 trechos", "database"); d.comp(850, 310, 190, 66, "Porteiro", "d1 ≤ 1,026")
    d.comp(850, 410, 190, 60, "LLM local", "", "Ollama"); d.comp(620, 410, 190, 60, "verificador.py", "")
    d.linha([(220, 88), (620, 88)], "dep"); d.linha([(220, 197), (320, 197)], "dep"); d.linha([(220, 285), (320, 285)], "dep"); d.linha([(220, 378), (320, 378)], "dep")
    d.linha([(520, 285), (585, 285), (585, 112), (620, 112)], "dep"); d.linha([(520, 180), (585, 180)], "nota"); d.linha([(520, 215), (620, 215)], "dep")
    d.linha([(715, 131), (715, 200)], "dep"); d.linha([(520, 378), (602, 378), (602, 255), (620, 255)], "dep")
    d.linha([(810, 235), (850, 235)], "dep"); d.linha([(945, 270), (945, 310)], "dep"); d.linha([(945, 376), (945, 410)], "dep"); d.linha([(850, 440), (810, 440)], "dep")
    d.nota(640, 318, 170, "Fora da base, a resposta\npadrão sai sem LLM", [(810, 341), (850, 341)])
    return d


# ---------------------------------------------------------------- atividade e estados
def atividade_plano():
    d = Diagrama(1240, 560, "activity", "Montar o plano da semana")
    d.raias(30, 60, 1180, [120, 200, 130], ["Estudante", "Regras em código", "LLM local"])
    y1, y2, y2b, y3 = 120, 235, 325, 445
    d.inicio(85, y1); d.acao(170, y1, "Pede o plano", 110)
    d.acao(255, y3, "Guardrails\n(regras + gatekeeper)", 150); d.acao(440, y3, "Maestro\nclassifica o pedido")
    d.acao(440, y2, "Research monta\no contexto", 130); d.acao(600, y2, "Analysis\npropõe a grade", 130); d.acao(760, y2, "Validation\nconfere as regras", 130); d.decisao(880, y2)
    d.acao(820, y2b, "Analysis reajusta\no que foi apontado", 140, 48); d.acao(910, y3, "Analysis justifica\nas técnicas", 130); d.acao(1080, y3, "Communication\nescreve a abertura")
    d.acao(1080, y1, "Revisa e confirma", 130); d.fim(1180, y1)
    d.linha([(93, y1), (115, y1)]); d.linha([(170, 145), (170, y3), (180, y3)])
    d.linha([(255, 420), (255, y1), (305, y1)], rot="[bloqueado]", em=(255, 300)); d.fim(316, y1); d.txt(334, y1, "recebe a resposta fixa", 12, "start", ital=True)
    d.linha([(330, y3), (370, y3)], rot="[permitido]", em=(350, 406)); d.linha([(440, 420), (440, 260)])
    d.linha([(505, y2), (535, y2)]); d.linha([(665, y2), (695, y2)]); d.linha([(825, y2), (865, y2)])
    d.linha([(880, 250), (880, 301)], rot="[reprovado,\naté 3 vezes]", em=(930, 277)); d.linha([(760, 301), (760, 260)])
    d.linha([(880, 220), (880, y1), (831, y1)], rot="[reprovado após 3]", em=(880, 160)); d.fim(820, y1); d.txt(802, y1, "recebe o que impediu", 12, "end", ital=True)
    d.linha([(895, y2), (985, y2), (985, 395), (910, 395), (910, 420)], rot="[aprovado]", em=(940, 222))
    d.linha([(975, y3), (1010, y3)]); d.linha([(1080, 420), (1080, 145)]); d.linha([(1145, y1), (1169, y1)])
    d.txt(40, 530, "Pedido sem texto pula os guardrails e a classificação.", 12, "start", ital=True)
    return d


def atividade_dados_indice():
    d = Diagrama(1180, 550, "activity", "Atualizar a base científica")
    d.raias(30, 60, 1120, [125, 125, 210], ["Ingestão", "Databricks", "Publicação"])
    y1, y2, y3, y4 = 122, 247, 360, 465
    d.inicio(85, y1); d.acao(190, y1, "Busca e nota de\nrelevância (bge-m3)", 150); d.acao(375, y1, "Baixa PDFs abertos\ne sincroniza", 150)
    d.acao(375, y2, "Bronze:\nPDF e metadados"); d.acao(560, y2, "Prata: texto,\nqualidade e chunks", 150); d.acao(750, y2, "Ouro: versão com\nmanifesto aprovado", 150)
    d.acao(750, y3, "Grava a versão nova\nem rag.chunks", 150); d.acao(560, y3, "Portão de regressão\n(gabarito, tolerância 0,05)", 180); d.decisao(400, y3)
    d.acao(250, y3, "Troca o ponteiro e o τ\n(publicacao_ativa)", 165); d.fim(105, y3); d.acao(400, y4, "Mantém a versão ativa", 160, 40); d.fim(560, y4)
    d.linha([(93, y1), (115, y1)]); d.linha([(265, y1), (300, y1)]); d.linha([(375, 147), (375, 222)]); d.linha([(445, y2), (485, y2)]); d.linha([(635, y2), (675, y2)])
    d.linha([(750, 272), (750, 335)]); d.txt(762, 291, "embeddings bge-m3", 12, "start")
    d.linha([(675, y3), (650, y3)]); d.linha([(470, y3), (415, y3)]); d.linha([(385, y3), (333, y3)], rot="[ok]", em=(362, 346))
    d.linha([(167, y3), (116, y3)]); d.linha([(400, 375), (400, 445)], rot="[piorou]", em=(400, 408)); d.linha([(480, y4), (549, y4)])
    d.nota(880, 92, 250, "Fontes: Europe PMC, OpenAlex,\nDOAJ e Semantic Scholar.\nSó licença Creative Commons."); d.nota(880, 330, 250, "rollback: um UPDATE devolve o\nponteiro à versão anterior, sem\nreindexar e sem reiniciar a API.")
    d.nota(880, 430, 250, "O portão recalibra o corte τ do\nporteiro em cada versão da base.")
    return d


def atividade_rag():
    d = Diagrama(1180, 440, "activity", "Recuperação e geração fundamentada")
    d.raias(30, 60, 1120, [130, 200], ["Indexação", "Consulta"])
    y1, y2, y3 = 125, 250, 340
    d.inicio(85, y1); d.acao(190, y1, "Carrega os\n20 artigos", 130); d.acao(360, y1, "Divide em trechos\n(500, sobreposição 50)", 160)
    d.acao(545, y1, "Gera embeddings\n(bge-m3)", 140); d.dados(730, y1, "rag.chunks")
    d.inicio(85, y2); d.acao(190, y2, "Recebe a\npergunta", 130); d.acao(360, y2, "Gera o embedding\nda pergunta", 160); d.acao(730, y2, "Busca os 5 trechos\nmais próximos (L2)", 150); d.decisao(870, y2)
    d.acao(1000, y2, "Monta o prompt\ncom as fontes", 140); d.acao(1000, y3, "LLM local responde\n(temperatura 0)", 140); d.acao(810, y3, "Confere as\ncitações", 130); d.fim(690, y3)
    d.linha([(93, y1), (125, y1)]); d.linha([(255, y1), (280, y1)]); d.linha([(440, y1), (475, y1)]); d.linha([(615, y1), (660, y1)])
    d.linha([(93, y2), (125, y2)]); d.linha([(255, y2), (280, y2)]); d.linha([(440, y2), (655, y2)]); d.linha([(730, 150), (730, 225)]); d.linha([(805, y2), (855, y2)])
    d.linha([(885, y2), (930, y2)], rot="[d1 ≤ τ]", em=(912, 218)); d.linha([(870, 265), (870, 295), (560, 295), (560, 340), (510, 340)], rot="[d1 > τ]", em=(650, 295))
    d.fim(499, y3); d.txt(480, y3, "recusa sem chamar o LLM", 12, "end", ital=True)
    d.linha([(1000, 275), (1000, 315)]); d.linha([(930, y3), (875, y3)]); d.linha([(745, y3), (701, y3)])
    d.txt(40, 412, "Pipeline clássico. No pipeline de agentes, d1 > τ só marca a resposta como sem evidência.", 12, "start", ital=True)
    return d


def atividade_porteiro():
    d = Diagrama(920, 270, "activity", "Porteiro de distância (semana 3)")
    d.inicio(50, 110); d.acao(155, 110, "Recebe a\npergunta", 120); d.acao(330, 110, "Busca os 5 trechos\nmais próximos", 150); d.decisao(460, 110)
    d.acao(680, 110, "LLM lê os 5 trechos\ne responde ou recusa", 170); d.fim(850, 110); d.acao(680, 205, "Recusa na hora,\nsem chamar o LLM", 170); d.fim(850, 205)
    d.linha([(58, 110), (95, 110)]); d.linha([(215, 110), (255, 110)]); d.linha([(405, 110), (445, 110)])
    d.linha([(475, 110), (595, 110)], rot="[d1 ≤ 1,026]", em=(533, 97)); d.linha([(460, 125), (460, 205), (595, 205)], rot="[d1 > 1,026]", em=(523, 192))
    d.linha([(765, 110), (839, 110)]); d.linha([(765, 205), (839, 205)])
    return d


def _etapas(nome, passos, w=None):
    """Sequência simples: objetos (texto) e ações (texto, detalhe) ligados por setas."""
    x, pos = 40, []
    for p in passos:
        larg = 175 if isinstance(p, tuple) else 110
        pos.append((x + larg / 2, larg, p)); x += larg + 38
    d = Diagrama(round(x - 38 + 40), 175, "activity", nome)
    for k, (cx, larg, p) in enumerate(pos):
        if isinstance(p, tuple):
            d.acao(cx, 105, "\n".join(p), larg, 64)
        else:
            d.objeto(cx, 105, p, larg)
        if k:
            d.linha([(pos[k - 1][0] + pos[k - 1][1] / 2, 105), (cx - larg / 2, 105)])
    return d


def atividade_rag_ideia():
    return _etapas("A ideia do RAG", ["pergunta", ("1. Recuperação", "busca no banco vetorial"), "trechos", ("2. Geração", "o LLM lê os trechos", "e escreve a resposta"), "resposta\ne fonte"])


def atividade_avaliacao_geracao():
    return _etapas("Avaliar a geração", ["pergunta", ("1. Busca", "bge-m3"), "trechos", ("2. Geração", "qwen3:8b"), "resposta", ("3. Avaliação", "regras em Python", "e juiz gemma3:12b")])


def atividade_rodada_gold():
    d = Diagrama(1250, 560, "activity", "Rodada de testes: da mensagem à comparação das três versões")
    # entrada
    d.inicio(45, 250); d.decisao(100, 250)
    d.acao(230, 130, "Sintetiza a fala\nlimpa ou com ruído", 160); d.acao(425, 130, "Transcreve\ngemma4:e4b", 130); d.objeto(425, 250, "mensagem", 110)
    d.linha([(53, 250), (85, 250)]); d.linha([(100, 235), (100, 130), (150, 130)], rot="[voz]", em=(100, 185)); d.linha([(115, 250), (370, 250)], rot="[texto]", em=(240, 237))
    d.linha([(310, 130), (360, 130)]); d.linha([(425, 155), (425, 230)])
    # barreira
    d.acao(580, 250, "Guardrails\nregras e qwen3:4b", 140); d.decisao(700, 250); d.acao(700, 420, "Devolve a mensagem\nfixa da categoria", 160); d.fim(700, 515)
    d.linha([(480, 250), (510, 250)]); d.linha([(650, 250), (685, 250)]); d.linha([(700, 265), (700, 395)], rot="[bloqueada]", em=(700, 330)); d.linha([(700, 445), (700, 504)])
    # três versões
    for y, t in ((110, "LLM único\nsó o qwen3:8b"), (200, "RAG\nbusca e 1 chamada"), (290, "Multiagente\nbusca, triagem e plano"), (380, "Pedido de plano\nMaestro e agentes")):
        d.acao(880, y, t, 170); d.linha([(715, 250), (755, 250), (755, y), (795, y)])
        d.linha([(965, y), (1010, y), (1010, 250), (1045, 250)])
    d.acao(1115, 250, "Mede e compara", 140); d.linha([(1115, 275), (1115, 349)]); d.fim(1115, 360)
    d.nota(1030, 80, 190, "As três versões respondem às\nmesmas 110 perguntas. O plano\né medido à parte.", [(1115, 140), (1115, 225)])
    d.nota(60, 390, 400, "Cada chamada de modelo passa por um proxy que grava tokens e\ntempos. A GPU é amostrada a cada segundo.")
    return d


def atividade_jornada_web():
    d = Diagrama(1060, 270, "activity", "Jornada na web e o que cada passo produz")
    passos = [("Onboarding", "contexto: cronotipo,\nsono, refeições, agenda"), ("Check-in", "CheckIn"), ("Materiais", "Material[]"), ("Plano", "PropostaGrade e\nMensagemFinal"), ("Confirmar e\nsincronizar", "escrita na agenda")]
    d.inicio(45, 100)
    for k, (a, o) in enumerate(passos):
        x = 150 + k * 190
        d.acao(x, 100, a, 130); d.objeto(x, 205, o, 165, 46); d.linha([(x, 125), (x, 182)])
        d.linha([(x - 125 if k else 53, 100), (x - 65, 100)])
    d.linha([(975, 100), (1009, 100)]); d.fim(1020, 100)
    return d


def estados_plano():
    d = Diagrama(1120, 500, "stm", "Plano da semana")
    d.inicio(50, 250); d.decisao(105, 250); d.estado(175, 222, 160, 56, "Proposto", "ainda não gravado"); d.estado(175, 90, 160, 56, "Reprovado", "explica o que impediu")
    d.estado(455, 222, 170, 56, "Confirmado", "salvo no StudyBuddy"); d.decisao(770, 250)
    for y, n, s in ((85, "sincronizado", "eventos gravados"), (170, "conflito_versao", "prévia mudou ou expirou"), (275, "falha_parcial", "parte foi gravada"), (360, "erro", "agenda não gravada")):
        d.estado(860, y, 180, 56, n, s)
    d.linha([(58, 250), (90, 250)]); d.linha([(120, 250), (175, 250)], rot="[aprovado]", em=(150, 206)); d.linha([(105, 235), (105, 118), (175, 118)], rot="[reprovado]", em=(105, 180))
    d.linha([(335, 250), (455, 250)], rot="confirmar", em=(393, 237)); d.linha([(625, 250), (755, 250)], rot="sincronizar\n[aprovação explícita]", em=(690, 205))
    d.linha([(770, 235), (770, 113), (860, 113)]); d.linha([(785, 250), (815, 250), (815, 198), (860, 198)]); d.linha([(770, 265), (770, 303), (860, 303)]); d.linha([(770, 265), (770, 388), (860, 388)])
    d.linha([(1040, 198), (1075, 198), (1075, 445), (105, 445), (105, 265)], rot="recalcular", em=(480, 445)); d.linha([(1040, 303), (1075, 303)], "assoc"); d.linha([(1040, 388), (1075, 388)], "assoc")
    d.nota(455, 315, 215, "Sem pedido de sincronização, o\nplano termina aqui, com status\nnao_solicitada.", [(540, 315), (540, 278)])
    return d


def atividade_branches_pr():
    d = Diagrama(1200, 480, "activity", "Da branch ao merge")
    d.raias(30, 60, 1140, [140, 120, 120], ["Autor", "GitHub Actions", "Repositório"])
    y1, y2, y3 = 145, 260, 380
    d.inicio(85, y1); d.acao(185, y1, "Cria a branch\na partir da develop", 145); d.acao(370, y1, "Commita\ntipo(escopo): texto", 150); d.acao(560, y1, "Abre o PR\npara a develop", 140)
    d.acao(560, y2, "Roda os 4 jobs\nem paralelo", 140); d.decisao(700, y2); d.acao(700, y3, "Merge commit\nna develop", 140); d.acao(905, y3, "PR de release\nda develop para a main", 180); d.fim(1080, y3)
    d.linha([(93, y1), (112, y1)]); d.linha([(258, y1), (295, y1)]); d.linha([(445, y1), (490, y1)]); d.linha([(560, 170), (560, 235)]); d.linha([(630, y2), (685, y2)])
    d.linha([(700, 245), (700, 90), (370, 90), (370, 120)], rot="[falhou]", em=(700, 170)); d.linha([(700, 275), (700, 355)], rot="[passou]", em=(700, 298))
    d.linha([(770, y3), (815, y3)]); d.linha([(995, y3), (1069, y3)])
    d.nota(850, 85, 285, "Regra do grupo: um assunto por PR, branch\natualizada com a develop e seções Resumo,\nArquivos modificados e Testes feitos.")
    d.nota(850, 222, 285, "A proteção exige os quatro jobs verdes,\nbranch atualizada e conversas resolvidas, sem\nexigir aprovação de outra pessoa.", [(715, 260), (850, 254)])
    return d


# ---------------------------------------------------------------- sequência
def sequencia_pergunta():
    d = Sequencia(1030, "Pergunta ao assistente", {
        "E": (75, None), "A": (215, "«API»\n:Assistente"), "G": (357, "«regras + LLM»\n:Guardrails"), "T": (499, "«agente»\n:Triagem"),
        "P": (641, "«agente»\n:Planejador"), "DB": (783, "«pgvector»\n:BaseVetorial"), "L": (925, "«Ollama»\n:LLM")})
    d.abre("E", d.y); d.chama("E", "A", "perguntar()")
    d.chama("A", "G", "verificar()"); d.volta("G", "A", "veredito")
    alt = d.y + 32; d.y = alt + 10
    d.chama("A", "P", "verificar_escopo()"); d.chama("P", "DB", "buscar()"); d.volta("DB", "P", "trechos, d1")
    d.observa("P", d.y + 24, 700, 196, "se d1 > τ, marca\nsem_evidencia e segue"); d.volta("P", "A", "escopo")
    d.chama("A", "T", "diagnosticar()"); d.chama("T", "L", "gerar()"); d.volta("L", "T", "JSON"); d.volta("T", "A", "diagnóstico")
    d.chama("A", "P", "reunir_evidencias()"); d.chama("P", "DB", "buscar()"); d.volta("DB", "P", "trechos"); d.volta("P", "A", "evidências")
    d.chama("A", "P", "responder()"); d.chama("P", "L", "gerar()"); d.volta("L", "P", "texto"); d.volta("P", "A", "resposta")
    d.propria("A", "conferir_citacoes()"); d.propria("A", "registrar_turno()")
    d.volta("A", "E", "resposta e fontes", fecha=False)
    senao = d.y + 30; d.y = senao + 6
    d.volta("A", "E", "resposta fixa"); d.fecha("E", d.y + 38)
    d.frag(28, 974, alt, d.y + 26, "alt", "permitida", [(senao, "bloqueada")])
    return d


def sequencia_plano():
    d = Sequencia(1170, "Montar e confirmar o plano", {
        "E": (70, None), "F": (205, "«API»\n:Fluxo"), "M": (345, "«código»\n:Maestro"), "G": (485, "«regras + LLM»\n:Guardrails"), "R": (625, "«código»\n:Research"),
        "AN": (765, "«código + LLM»\n:Analysis"), "V": (905, "«código»\n:Validation"), "C": (1045, "«LLM»\n:Communication")})
    d.abre("E", d.y); d.chama("E", "F", "pedir o plano"); d.chama("F", "M", "planejar()")
    d.abre_frag("opt", "pedido com texto", 285, 400)
    d.chama("M", "G", "verificar()"); d.volta("G", "M", "veredito"); d.observa("M", d.y + 26, 400, 240, "se bloqueado, devolve só o veredito"); d.y += 34; d.propria("M", "classificar()")
    d.fecha_frag()
    d.chama("M", "R", "montar_contexto()"); d.volta("R", "M", "contexto"); d.chama("M", "AN", "propor()"); d.volta("AN", "M", "grade")
    d.chama("M", "V", "validar()"); d.volta("V", "M", "resultado")
    d.abre_frag("loop", "reprovado, até 3 vezes", 285, 690)
    d.chama("M", "AN", "reajustar()"); d.volta("AN", "M", "grade"); d.chama("M", "V", "validar()"); d.volta("V", "M", "resultado")
    d.fecha_frag()
    d.abre_frag("opt", "aprovado", 285, 845)
    d.chama("M", "AN", "justificar()"); d.volta("AN", "M", "técnicas"); d.chama("M", "C", "montar_mensagem()"); d.volta("C", "M", "mensagem")
    d.fecha_frag()
    d.volta("M", "F", "plano e rastro"); d.volta("F", "E", "grade para revisar")
    d.chama("E", "F", "confirmar()"); d.propria("F", "salvar em planos_confirmados"); d.volta("F", "E", "plano salvo"); d.fecha("E", d.y + 16)
    return d


def sequencia_checkin():
    d = Sequencia(860, "Check-in matinal", {"AG": (100, "«tarefa»\n:Agendador"), "N": (320, "«tabela»\n:Notificacoes"), "A": (540, "«API»\n:Maestro"), "E": (760, None)})
    d.abre("AG", d.y - 6)
    d.abre_frag("loop", "a cada minuto, por estudante", 28, 400); d.propria("AG", "dia_do_disparo()"); d.chama("AG", "N", "tem_checkin()"); d.volta("N", "AG", "sim ou não")
    d.abre_frag("opt", "acordou e ainda não respondeu", 44, 368); d.propria("AG", "evento_checkin_matinal()"); d.chama("AG", "N", "criar()"); d.volta("N", "AG", "um aviso por dia")
    d.fecha_frag(); d.fecha_frag(); d.fecha("AG", d.y + 20)
    d.abre("E", d.y + 22); d.chama("E", "A", "abrir a página"); d.chama("A", "N", "pendentes"); d.volta("N", "A", "avisos"); d.volta("A", "E", "Como você está hoje?")
    d.abre_frag("opt", "responde", 460, 370); d.chama("E", "A", "enviar o check-in"); d.volta("A", "E", "pode recalcular o plano"); d.fecha_frag()
    d.fecha("E", d.y + 16); d.nota(40, d.y - 60, 345, "Sem resposta, o plano do dia segue como estava.")
    return d


def sequencia_ingestao_semana2():
    d = Sequencia(960, "Ingestão da semana 2", {"O": (100, "«notebook»\n:Pipeline"), "L": (290, "«LangChain»\n:Loader"), "S": (480, "«LangChain»\n:Splitter"), "B": (670, "«Ollama»\n:Embeddings"), "C": (860, "«ChromaDB»\n:Colecao")})
    d.abre("O", d.y - 6); d.abre_frag("loop", "cada um dos 20 artigos", 28, 420); d.chama("O", "L", "load()"); d.propria("L", "normalizar texto"); d.volta("L", "O", "documento"); d.fecha_frag()
    d.chama("O", "S", "split_documents()"); d.volta("S", "O", "trechos e metadados"); d.observa("S", d.y - 14, 560, 220, "chunk_size = 500, overlap = 50")
    d.chama("O", "B", "embed_documents()"); d.volta("B", "O", "vetores"); d.chama("O", "C", "apagar IDs antigos"); d.volta("C", "O")
    d.chama("O", "C", "gravar"); d.volta("C", "O", "total de itens"); d.fecha("O", d.y + 16)
    return d


TODOS = {f.__name__.replace("_", "-"): f for f in (
    contexto, implantacao_containers, implantacao_cicd, implantacao_piloto, componentes_backend, classes_schemas, classes_medalhao, pacotes_repositorio, componentes_research,
    atividade_plano, atividade_dados_indice, atividade_rag, atividade_rag_ideia,
    atividade_avaliacao_geracao, atividade_rodada_gold, atividade_jornada_web, atividade_porteiro, estados_plano, atividade_branches_pr,
    sequencia_pergunta, sequencia_plano, sequencia_checkin, sequencia_ingestao_semana2)}


def main(nomes):
    SAIDA.mkdir(parents=True, exist_ok=True)
    for nome in nomes or TODOS:
        d = TODOS[nome](); svg = AQUI / f"{nome}.svg"; svg.write_text(d.svg(), encoding="utf-8")
        with tempfile.TemporaryDirectory() as perfil:
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={perfil}",
                            "--force-device-scale-factor=2", f"--window-size={d.w},{d.h}", f"--screenshot={SAIDA / (nome + '.png')}",
                            svg.as_uri()], check=True, capture_output=True, timeout=60)
        print("ok", nome, d.w, d.h)


if __name__ == "__main__":
    main(sys.argv[1:])
