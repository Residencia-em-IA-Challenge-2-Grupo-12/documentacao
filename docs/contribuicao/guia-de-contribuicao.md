# Guia de Contribuição

Este repositório é dedicado inteiramente à documentação do projeto Challenge 2 (Residência em IA - Grupo 12).

## Ambiente local

O projeto usa [uv](https://docs.astral.sh/uv/) para gerenciar dependências e o ambiente Python.

```bash
uv sync
uv run mkdocs serve
```

O comando acima sobe o site de documentação localmente com hot-reload.

## Branches

Crie uma branch a partir da `main` seguindo o padrão:

```text
<tipo>/<descricao-curta>
```

Exemplo: `docs/guia-de-instalacao`

## Commits

As mensagens de commit têm uma linha, em português, sem acento, com o verbo na 3ª pessoa:

```text
tipo(escopo): texto
```

Exemplo: `docs(plataforma): descreve a estrategia de deploy`. É o mesmo formato do repositório da plataforma ([Fluxo de Desenvolvimento](../engenharia/fluxo-de-desenvolvimento.md#commits)).

Tipos mais comuns:

- `docs`: alteração de conteúdo de documentação
- `chore`: tarefas de manutenção (configuração, dependências, etc.)
- `fix`: correção de erro em algum conteúdo ou configuração

## Pull Requests

- Abra o PR sempre contra a branch `main`.
- Use as seções `## Resumo`, `## Arquivos modificados` e `## Testes feitos`.
- Rode antes as duas verificações do CI:

```bash
uv run mkdocs build --strict
npx --yes markdownlint-cli2 "docs/**/*.md" README.md
```

O merge na `main` publica o site no GitHub Pages.

## Diagramas

Os diagramas são PNG em notação UML, gerados por código. Para alterar um:

1. edite a função dele em `diagramas/gerar.py`;
2. rode `python3 diagramas/gerar.py nome-do-diagrama` (precisa do Chrome instalado);
3. confira o PNG em `docs/assets/diagramas/` e faça commit dele junto com o script e o SVG.

As regras de estilo estão em [Convenções](convencoes.md).
