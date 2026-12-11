# Convenções de Documentação

> Rascunho inicial — sujeito a ajustes conforme o projeto evolui.

## Tom e Estilo

- Estilo técnico e direto, sem emojis.
- Cada afirmação deve deixar claro o estado: planejado, implementado, testado ou verificado em produção.

## Estrutura

- Cabeçalhos com identificadores explícitos quando precisarem ser referenciados por âncora.
- Referências cruzadas usando caminhos relativos entre os arquivos `.md`.
- Imagens com texto alternativo descritivo; se tiverem dados importantes, repetir o conteúdo em texto ou tabela.
- Diagramas em UML 2.5, em preto e branco, no estilo do [uml-diagrams.org](https://www.uml-diagrams.org/), e não em Mermaid. Cada um é uma função de `diagramas/gerar.py`; `python3 diagramas/gerar.py nome-do-diagrama` gera o PNG em `docs/assets/diagramas/`. A imagem tem texto alternativo, legenda e link para o tamanho cheio.

## Admonitions

Blocos de destaque (estilo Material for MkDocs) para sinalizar contexto especial:

```text
!!! note "Nota"
    Contexto relevante.

!!! warning "Aviso"
    Restrições de seguranca ou atencao especial.

!!! info "Referencia"
    Detalhes tecnicos complementares.
```
