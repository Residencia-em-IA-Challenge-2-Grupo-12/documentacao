# Fluxo de Desenvolvimento

Como uma mudança sai de uma issue e chega à `develop` no repositório da plataforma ([studybuddy](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy)). A fonte das regras é o [`AGENTS.md`](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/develop/AGENTS.md), que vale para pessoas e para assistentes de código. O que cada job do CI verifica está em [Produção e CI/CD](../plataforma/producao-e-cicd.md).

!!! info "Estado"
    Números medidos em 2026-12-11, na `develop` (commit `6fdfe67`), pela API do GitHub.

## Visão geral

[![Diagrama de atividade com raias: quem desenvolve cria a branch a partir da develop e abre o pull request, o GitHub Actions roda os quatro jobs e, se passarem, o merge leva a mudança para a develop e depois para a main](../assets/diagramas/atividade-branches-pr.png)](../assets/diagramas/atividade-branches-pr.png)

*Da branch ao merge na `develop` e, depois, à `main`.*

1. A issue descreve o contexto, o que fazer e os critérios de aceite.
2. A branch parte da `develop` atualizada.
3. Os testes da parte alterada rodam na máquina de quem desenvolve.
4. O pull request vai para a `develop` e dispara o CI.
5. Com os checks obrigatórios verdes, a branch atualizada e as conversas resolvidas, o merge é liberado.
6. Uma versão estável da `develop` vai para a `main` por um pull request próprio.

## Branches

| Branch | Papel | Quem escreve nela |
| :-- | :-- | :-- |
| `main` | última versão publicada pelo grupo | só pull request vindo da `develop` |
| `develop` | integração; base de toda branch nova | só pull request |
| `tipo/descricao-curta` | uma mudança (`feat/analysis-agent`, `fix/timeout-ollama`) | quem desenvolve |

A `main` recebeu dois pull requests de publicação: [#138](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/138) e [#177](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/177). Ela está 71 commits atrás da `develop`. Não há tags de versão nem releases no GitHub.

### Proteção das branches

Vale para `main` e `develop`:

| Regra | Valor |
| :-- | :-- |
| Pull request obrigatório | sim |
| Aprovações exigidas | 0 |
| Checks que bloqueiam o merge | os quatro jobs: `Backend (FastAPI)`, `Frontend (Next.js)`, `Ingestão (dados e imagens Docker)` e `Pesquisa (métricas e modelos)` |
| Branch atualizada com a base antes do merge | sim na `develop`; não na `main` |
| Conversas resolvidas | sim |

A `main` só recebe PR da `develop`: um job próprio confere a origem e se o conteúdo das duas fica igual depois do merge. Uma correção urgente também passa pela `develop`. A `main` não exige branch atualizada porque os commits de merge das publicações existem só nela, e a `develop` apareceria sempre como desatualizada. Criar ou renomear um job pede atualização da proteção: ver [Produção e CI/CD](../plataforma/producao-e-cicd.md#checks-obrigatorios).

## Commits

Uma linha, em português, sem acento, com o verbo na 3ª pessoa. Sem corpo: a explicação vai no pull request.

```text
tipo(escopo): texto
```

| Tipo | Quando usar |
| :-- | :-- |
| `feat` | funcionalidade nova |
| `fix` | correção de bug |
| `docs` | só documentação |
| `refactor` | muda o código sem mudar o comportamento |
| `test` | só testes |
| `chore` | manutenção: dependências, gitignore, mover arquivos |
| `data` | resultados de experimentos e relatórios gerados |

O escopo é a parte do projeto (`api`, `web`, `ingestao`, `metricas`, `db`, entre outras). Exemplos do histórico:

```text
feat(metricas): define e mede as metricas do maestro
refactor(infra): move as fabricas de llm para app/infra/llm.py
docs(pesquisa): registra a avaliacao dos guardrails com o gemma3 12b
```

## Pull requests

O título segue o formato do commit e descreve o PR inteiro. A descrição tem três seções:

| Seção | O que entra |
| :-- | :-- |
| `## Resumo` | o motivo, o que muda e o que ficou de fora; issues fechadas com `Closes #N` |
| `## Arquivos modificados` | um item por arquivo ou grupo, com o que mudou |
| `## Testes feitos` | só comandos que rodaram, com o resultado real; o que não rodou é dito |

Antes de abrir:

- um assunto por PR, com o tipo do título igual ao prefixo da branch;
- branch atualizada com a `develop`, sem conflito;
- testes da parte alterada e, no backend, `lint-imports` passando;
- nenhum segredo, `.env` ou arquivo gerado grande no diff.

### Como tem sido na prática

| Medida | Valor |
| :-- | --: |
| Pull requests mesclados | 42 |
| Com revisão registrada no GitHub | 6 |
| Tempo aberto, mediana | cerca de 11 min |
| Tempo aberto, máximo | 117 h |

O CI é hoje a principal barreira: a maior parte dos PRs foi mesclada sem revisão registrada. Alguns também são grandes demais para uma revisão linha a linha; o [#219](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/219) tem 26.673 linhas alteradas.

## Issues

- O título leva o número do plano: `[3.1] Alocação por carga cognitiva`.
- Épicos agrupam as issues; o detalhe fica no corpo de cada uma.
- O quadro da organização no GitHub mostra o andamento.

Uma issue está pronta quando os critérios de aceite foram atendidos, os testes novos passam no CI e o PR foi mesclado na `develop`. Se a mudança altera contrato, variável de ambiente, modelo ou decisão de arquitetura, a documentação muda junto, neste repositório.

## Documentação

A documentação fica em um repositório próprio, e o da plataforma não tem pasta `docs/`. A `main` daqui é publicada no GitHub Pages. O passo a passo está no [Guia de Contribuição](../contribuicao/guia-de-contribuicao.md).

## Limitações e próximos passos

| Limitação | Efeito | Proposta |
| :-- | :-- | :-- |
| 0 aprovações exigidas | mudança entra sem segunda leitura | exigir 1 aprovação |
| `main` 71 commits atrás, sem tags | não há versão estável identificada | publicar a `develop` na `main` a cada entrega, com tag |
| Branches mescladas não são apagadas sozinhas | lista de branches cresce | ligar a exclusão automática no GitHub |
| `main` deste repositório sem proteção | push direto publica o site | exigir PR com `lint` e `build` |
