# Ingestão de artigos científicos

Como a base de artigos do StudyBuddy é coletada, filtrada, guardada e publicada para a API. Cobre o épico [7] (ingestão de dados). Os detalhes das camadas prata e ouro, que rodam em notebooks no Databricks, estão em [Medalhão no Databricks](medalhao-databricks.md).

!!! info "Estado"
    Implementado e testado: coleta, bronze, sincronização com o Databricks, checagens de qualidade, publicação com portão de regressão e rollback. Em andamento: a coleta até a meta de 10 mil PDFs. Números desta página medidos em 2026-12-05.

## Visão geral

[![Diagrama de atividade em três raias: a ingestão busca e baixa os artigos, o Databricks processa bronze, prata e ouro, e a publicação passa pelo portão de regressão antes de trocar o ponteiro](../assets/diagramas/atividade-dados-indice.png)](../assets/diagramas/atividade-dados-indice.png)

*Da busca do artigo até a base que a API consulta.*

| Etapa | Onde roda | O que faz |
| :-- | :-- | :-- |
| Busca | repositório da plataforma | busca por tema, nota de relevância (`bge-m3`) e fila em `bronze.candidatos` no Postgres; o Unpaywall ajuda a achar o PDF |
| Download e validação | repositório da plataforma | confere PDF real, licença CC e SHA-256 |
| `python -m ingestao sincronizar` | repositório da plataforma | envia para `studybuddy.bronze` (Volume `pdfs` e tabela `documentos_brutos`) |
| Job `studybuddy_medalhao_silver_gold` | notebooks no Databricks, todo dia às 03:00 | gera `studybuddy.silver` e `studybuddy.gold` (chunks e manifestos) |
| `python -m ingestao publicar` | repositório da plataforma | passa pelo portão de regressão e grava `rag.chunks` e o ponteiro `rag.publicacao_ativa` |

O repositório da plataforma cuida só da bronze, da conexão com o Databricks e do consumo da ouro. A API nunca consulta o Databricks para responder uma pergunta: ela lê a versão publicada no schema `rag` do Postgres.

## Fontes e temas

| Fonte | Uso | Observação |
| :-- | :-- | :-- |
| Europe PMC | busca | biomédica; o download direto costuma ser bloqueado, por isso depende do Unpaywall |
| OpenAlex | busca | precisa de chave (`INGESTAO_OPENALEX_API_KEY`) para volume |
| DOAJ | busca | revistas de acesso aberto, inclusive brasileiras; quando falta o link do PDF, lê a tag `citation_pdf_url` da página, respeitando o `robots.txt` |
| Semantic Scholar | busca | limite de 1 requisição por segundo por chave; a coleta usa 1,5 s |
| Unpaywall | localizar o PDF aberto pelo DOI | exige o e-mail do grupo (`INGESTAO_CONTATO_EMAIL`), nunca um e-mail pessoal |

Os temas e os termos de busca ficam em `ingestao/consultas.yaml`. Cada tema tem uma descrição (usada pelo filtro de relevância) e uma meta de documentos:

| Tema | Meta |
| :-- | --: |
| `sono` | 2500 |
| `procrastinacao` | 2500 |
| `pausas` | 2000 |
| `repeticao_espacada` | 1000 |
| `planejamento` | 2500 |
| `esgotamento` | 2500 |
| `humor` | 1500 |
| `trabalho_estudo` | 1500 |

## Triagem

1. **Licença aberta.** Só entram candidatos com licença Creative Commons ou domínio público.
2. **Relevância.** O `bge-m3` (Ollama local) compara título + resumo com a descrição do tema. Só é baixado o que tiver nota maior ou igual a 0,6 (`INGESTAO_CORTE_RELEVANCIA`). A precisão do filtro é estimada com uma amostra rotulada à mão (`pesquisa/metricas/relevancia/`).
3. **Duplicatas.** Na fila, `source_url` e DOI são únicos. A reconciliação tira da fila o que outra máquina já sincronizou. No disco, no Volume e na tabela Delta, a identidade é o SHA-256 do PDF.
4. **Validação do arquivo.** O arquivo precisa ser um PDF de verdade, com até 25 MiB. Destinos internos (`127.0.0.1`, `10.x`) são recusados a cada redirecionamento.
5. **Ritmo.** Lotes de download com pausa curta entre lotes, pausa longa entre rodadas, intervalo mínimo por servidor, nova tentativa com espera crescente em 429/5xx e teto diário. A coleta não contorna bloqueios anti-robô.

## Política de licenças

| Licença | Bronze (PDF guardado) | Texto completo na prata e chunks na ouro |
| :-- | :-- | :-- |
| `cc-by`, `cc-by-sa`, `cc-by-nc`, `cc-by-nc-sa`, `public-domain` | sim | sim |
| `cc-by-nd`, `cc-by-nc-nd` | sim | não: só título, resumo e metadados (`status_portao = somente_resumo`) |
| sem licença aberta | não entra | não |

A regra da prata está no notebook `02_bronze_para_silver` ([Medalhão no Databricks](medalhao-databricks.md)). A checagem `qualidade` acusa qualquer linha da bronze com licença fora dessa lista.

## Como rodar

Pré-requisitos: Docker, Ollama com o modelo `bge-m3` e o `.env` da plataforma (`cp .env.example .env`), com o e-mail do grupo, as chaves das APIs e o acesso ao Databricks. Cada pessoa usa o próprio token; o token de escrita fica só na máquina coletora.

```bash
docker compose up -d ingestao                        # banco + rotina contínua
docker compose logs -f ingestao                      # acompanhar
docker compose exec ingestao python -m ingestao relatorio
```

Fora do Docker, a partir da raiz do repositório da plataforma:

```bash
python3 -m venv .venv && .venv/bin/pip install -r ingestao/requirements.txt
make db                                              # só o Postgres (porta 5433)
.venv/bin/python -m ingestao rotina
```

| Comando | O que faz |
| :-- | :-- |
| `rotina` | busca, baixa e sincroniza aos poucos, sem parar (o serviço do Docker) |
| `buscar` / `baixar` | uma coleta, ou um lote de downloads, fora da rotina |
| `reconciliar` | marca como baixado o que o Databricks já tem |
| `sincronizar` | envia ao Databricks a bronze que ainda não subiu |
| `relatorio` | acompanhamento local: candidatos, notas, rejeições e execuções por tema |
| `qualidade` | checagens e metas sobre a bronze do Databricks (ver abaixo) |
| `publicar` | baixa a versão aprovada da ouro, grava uma versão nova em `rag.chunks`, passa pelo portão de regressão e ativa |
| `rollback` | volta `rag.publicacao_ativa` para a versão anterior, sem apagar dados |

## Qualidade da bronze e da prata

`python -m ingestao qualidade` lê `studybuddy.bronze.documentos_brutos` e `studybuddy.silver.documentos` e devolve JSON com totais, metas por tema, distribuição por fonte, licença e dia, e os problemas encontrados. Sai com código 1 se houver problema, para servir de checagem.

| Checagem | Tipo |
| :-- | :-- |
| hash duplicado (mais de uma linha para o mesmo PDF) | problema |
| licença fora de CC / domínio público | problema |
| tema do `consultas.yaml` sem documento | aviso |
| tema na bronze que não está no `consultas.yaml` | aviso |
| prata: hash duplicado | problema |
| prata: PDF aprovado com menos de 1.000 caracteres extraídos (PDF só imagem) | problema |
| prata: PDF aprovado com licença fora de CC / domínio público | problema |
| prata: reprovados pelo portão, por motivo | informação |
| documentos por camada (bronze, prata aprovada, ouro publicada) | informação |

Com `--relevancia ARQUIVO.json` (saída de `pesquisa/metricas/relevancia/analisar.py`), cada tema ganha a precisão estimada do filtro. As mesmas consultas estão em `ingestao/sql/dashboard.sql`.

### Dashboard

`python -m ingestao dashboard` cria (ou atualiza, se já existir) o dashboard **StudyBuddy: base de artigos** no Databricks SQL, em `/Shared/studybuddy`, com uma tabela por bloco de `ingestao/sql/dashboard.sql`: documentos por camada, por tema e fonte, crescimento por dia, licenças, tamanho total, reprovados da prata por motivo, metas por tema contra o coletado, as checagens que devem voltar vazias e o histórico do portão de recuperação. O comando publica o dashboard e dá leitura ao grupo `users` do workspace. Para mudar o painel, edite o `.sql` e rode o comando de novo.

A precisão estimada por tema entra no relatório (`--relevancia`) quando a amostra de `pesquisa/metricas/relevancia/` for rotulada; em 2026-12-05, nenhum dos 300 itens tinha rótulo.

Resultado em 2026-12-05, antes da coleta do dia:

| Tema | Coletados | Meta | % |
| :-- | --: | --: | --: |
| `sono` | 436 | 2500 | 17,4 |
| `procrastinacao` | 115 | 2500 | 4,6 |
| `humor` | 35 | 1500 | 2,3 |
| `esgotamento` | 14 | 2500 | 0,6 |
| `trabalho_estudo` | 12 | 1500 | 0,8 |
| `repeticao_espacada` | 6 | 1000 | 0,6 |
| `planejamento` | 3 | 2500 | 0,1 |
| `pausas` | 1 | 2000 | 0,1 |
| **total** | **622 PDFs (623 linhas, 423,7 MB)** | **16000** | **3,9** |

Problema encontrado e corrigido: um PDF com duas linhas (`f2bf9ce5…`, a mesma revista por duas URLs), sincronizado em 2026-12-02, antes de o `MERGE` passar a casar só pelo hash. A linha extra foi apagada da bronze em 2026-12-05; a checagem passou a sair sem problemas (622 linhas, 622 PDFs).

Depois de uma hora de rotina no mesmo dia, a bronze chegou a 816 PDFs (816 linhas, 554,8 MB, 5,1% da meta), sem duplicados. Na prata, 527 dos 622 já processados foram aprovados; os reprovados são licença que não permite texto completo (48), sem DOI (26) e idioma fora de português, inglês e espanhol.

## Publicação e portão de regressão

`python -m ingestao publicar [--versao vN]`:

1. lê o manifesto em `studybuddy.gold.manifestos` e recusa versão com `aprovado_portao = false`;
2. baixa os chunks de `studybuddy.gold.chunks` e gera os embeddings `bge-m3` no Ollama, se a ouro não os trouxer;
3. grava os chunks da versão em `rag.chunks` (pgvector, por `COPY`), sem tocar na versão ativa;
4. **portão de regressão**: roda o gabarito (`pesquisa/metricas/dataset/gabarito.json` + `gabarito_temas.json`) na versão nova e na ativa e compara;
5. se aprovada, troca o ponteiro `rag.publicacao_ativa` atomicamente, com o tau recalibrado; se barrada, a ativa continua e o comando sai com código 1.

Métricas do portão (não dependem do nome do arquivo de cada artigo, porque os 20 `.txt` antigos não existem na ouro):

| Métrica | O que mede |
| :-- | :-- |
| `acerto_tema_at_k` | fração das perguntas em escopo com algum dos K trechos mais próximos de um dos `temas` esperados da pergunta (campo `temas` do gabarito) |
| `auc_separacao` | chance de uma pergunta em escopo ficar mais perto da base que uma fora de escopo |
| `recusa_sem_erro` | fração das fora de escopo recusadas por um corte que não recusa nenhuma em escopo |
| `tau_calibrado` | corte do porteiro para a coleção: entre a maior distância em escopo e a primeira fora de escopo acima dela |

A regra: a coleção nova é barrada se qualquer métrica comparável cair mais que a tolerância (`--tolerancia`, padrão 0,05). Métrica que a ativa não tem (a coleção legada não tem o metadado `tema`) fica fora da comparação. O resumo de cada avaliação fica na coluna `portao` de `rag.publicacao_ativa`, junto com o `tau` usado pela API; a versão anterior e o histórico ficam nas colunas `anterior` e `historico`. Cada avaliação também vira uma linha em `studybuddy.gold.portao_recuperacao` (versão, coleções comparadas, aprovado, ativada, motivos, tau recalibrado, métricas e o run do MLflow), ao lado do manifesto da versão (`gold.manifestos`, escrito pelo job da ouro) e da auditoria por documento (`gold.portao_auditoria`).

O gabarito do portão tem 42 perguntas: as 28 de `gabarito.json` e 14 de `gabarito_temas.json`, escritas por tema da ouro para que os 8 temas tenham ao menos 3 perguntas (`esgotamento` não tinha nenhuma). As perguntas por tema ficam num arquivo à parte porque o validador do gabarito antigo exige `fontes_esperadas` com os nomes dos 20 resumos legados.

`--sem-portao` ativa sem comparar. Use só para recuperar um índice quebrado.

`python -m ingestao rollback` aponta `rag.publicacao_ativa` de volta para a versão anterior (um `UPDATE`); as duas versões continuam em `rag.chunks`.

### Acompanhar no MLflow do Databricks

Cada avaliação do portão (aprovada ou barrada) vira um run no MLflow que já vem com o workspace, gravado pela API REST com o mesmo host e token do `.env`. Não é preciso instalar o pacote `mlflow`.

- **Onde ver:** no Databricks, menu **Experiments** → `/Shared/studybuddy/portao_publicacao`. O nome do experimento pode ser trocado em `DATABRICKS_MLFLOW_EXPERIMENTO`. O `publicar` também imprime o link do run no fim.
- **Nome do run:** `<versão> aprovado` ou `<versão> barrado`.
- **Parâmetros:** `versao`, `colecao`, `colecao_ativa`, `embedding_model`, `versao_chunker`, `chunk_size`, `chunk_overlap`, `k`, `tolerancia`, `tau_manifesto`, `chunks_gravados` e `limite` (quando a publicação foi parcial).
- **Métricas:** `aprovado` (1 ou 0) e as métricas do portão com prefixo `nova_` (coleção avaliada) e `ativa_` (coleção que estava em uso): `acerto_tema_at_k`, `auc_separacao`, `recusa_sem_erro`, `tau_calibrado` e `d1_em_escopo_max`.
- **Tags:** `resultado`, `motivos` (por que foi barrada), `comparadas` (métricas que entraram na comparação), `ativada` e `relatorio_json`.

Para comparar versões, selecione os runs na lista do experimento e clique em **Compare**. Na tabela, filtre por `tags.resultado = "barrado"` para ver só as publicações barradas e por `params.limite` vazio para ver só as completas. Quem só tem token de leitura consegue ver os runs, mas não registrar.

Se o MLflow estiver fora do ar ou o token não tiver permissão, o `publicar` avisa e segue: a decisão do portão vale do mesmo jeito, e o resumo continua em `rag.publicacao_ativa.portao`. Use `--sem-mlflow` para não registrar, por exemplo em testes locais.

Primeiro run real (2026-12-05, `v1 barrado`): 300 chunks da `v1` comparados com 300 da `v2`. O portão barrou porque `recusa_sem_erro` caiu de 0,4 para 0,1. Foi um teste do fluxo, com 300 chunks; não vale como avaliação das versões.

## Fontes nas respostas

Os chunks publicados levam título, autores, ano, revista, DOI, URL, idioma, licença e tema. Autores e revista vêm da bronze, porque a ouro não os traz. A revista só é capturada pelas fontes a partir de 2026-12-05 (antes, só no DOAJ).

A resposta da API tem o campo `referencias`, com esses dados para cada fonte, na ordem de `fontes`. A interface mostra o título e o ano da fonte (com link para o DOI, ou para o PDF quando não há DOI) em vez do identificador `artigo_<hash>`.

## Base legada

Os 20 resumos escritos à mão, que eram a base do RAG antes da ingestão de PDFs, foram aposentados da API em 2026-12-05. Ficam em `pesquisa/dados/base_legada/`, com o código que os indexava (`pesquisa/experimentos/modelos/agentes/acervo_legado.py`), só para reproduzir os experimentos e relatórios antigos.

Na API:

- as técnicas padrão do Analysis (usadas quando o LLM falha) citam artigos da ouro:
    - `artigo_43717b184f19`: Karpicke et al. (2016), *Retrieval-Based Learning*;
    - `artigo_400535161ee2`: Ismail et al. (2022), *Pomodoro Technique Analysis in Zoom-Based Classrooms*;
    - `artigo_79facf527fea`: Lafleur (2020), *The indirect spaced repetition concept*;
- o Research deriva o bloco temático, a técnica e o "autor (ano)" de cada evidência a partir do `tema`, dos `autores` e do `ano` gravados no índice.

## Versões da base

| Versão | Chunker | `chunk_size` / overlap | Artigos | Chunks | Publicada no Databricks |
| :-- | :-- | :-- | --: | --: | :-- |
| `v1` | `sliding-window-char-v1` | 1000 / 150 | 517 | 28.642 | 2026-12-05 |
| `v2` | `sentence-section-v2` | 1400 / 200 | 512 | 20.707 | 2026-12-05 |

A `v2` aparece com três tamanhos na documentação, porque o lote cresceu e foi medido em momentos diferentes: 20.707 trechos nesta página e 20.715 em [Medalhão no Databricks](medalhao-databricks.md), ambos com 512 artigos; e 22.600 trechos com 665 artigos em 2026-12-10, na [ADR-0015](../decisoes/0015-corpus-equilibrado-de-teste.md). O motivo da diferença de 8 trechos não foi registrado. O número vigente é o do último manifesto em `studybuddy.gold.manifestos`.

As duas foram aprovadas no portão do Databricks, com `tau = 1.026` (o corte calibrado para os 20 resumos antigos). O portão local ainda não foi rodado com nenhuma das duas completas: os testes de 2026-12-05 usaram 300 chunks (`--limite 300`) só para validar o fluxo.

## Pendências

Fora do código, com quem administra o projeto:

- E-mail do grupo para o Unpaywall e chaves do OpenAlex e do Semantic Scholar no `.env` da máquina coletora: sem eles, `pausas` e `planejamento` têm poucos candidatos.
- Meta de 10 mil PDFs: 816 em 2026-12-05, cerca de 200 por hora de rotina.
- Rotular a amostra de relevância (`pesquisa/metricas/relevancia/rotulagem.html`) para estimar a precisão do filtro por tema.
- Convidar para o workspace os membros que faltam (2 de 4 em 2026-12-05), tokens de leitura por membro e secrets do Databricks no CI ([7.7], [7.10]).
- Revisar os `temas` das 18 perguntas antigas e as perguntas de `gabarito_temas.json`, escritas sem ler os artigos.
- Publicar a `v2` completa (20.707 chunks) para ter o primeiro run de referência do portão.
