# Design

Tudo o que o StudyBuddy tem de design: identidade visual, design system, telas, estados e protótipo
navegável. Este é o material do épico
[9 — Design e prototipação](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/104).

**Arquivo no Figma:** [studybuddy-prototipo](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo)

**Protótipo navegável:** [abrir no modo de apresentação](https://www.figma.com/proto/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=62-1154&starting-point-node-id=62-1154)
(começa em Entrar, no desktop claro)

![Tela Hoje no desktop](imagens/tela-hoje.png)

## O que tem no arquivo

| Página do Figma | Conteúdo | Documentação |
|---|---|---|
| Capa | Capa do arquivo | — |
| [Design System](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=21-105) | Estudo de cor, paleta, tokens claro e escuro, contraste, tipografia, raios, espaçamento, layout, tamanhos e padrões | [Design system](design-system.md) |
| [Componentes](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=32-2) | 34 componentes com variantes e propriedades | [Design system](design-system.md#componentes) |
| Telas | 13 telas no desktop (1440 px), ligadas no protótipo | [Telas e estados](telas-e-estados.md) |
| Estados | 40 estados por sub-issue: vazio, carregando, erro, recusa, validação, revisão e confirmação | [Telas e estados](telas-e-estados.md#estados) |
| Telas escuro, Estados escuro | As mesmas telas e estados no modo Escuro | [Telas e estados](telas-e-estados.md#tema-escuro) |
| Telas mobile, Telas mobile escuro | As 13 telas no celular (390 px), com abas inferiores | [Telas e estados](telas-e-estados.md#celular) |

## Como o arquivo foi feito

- **Fonte do conteúdo:** as telas reproduzem a branch `develop` do repositório
  [studybuddy](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy). Os textos, a
  ordem das seções e os dados de exemplo vêm do código e dos mocks dela.
- **Só componentes e tokens:** nenhuma tela é captura ou imagem. Cada tela é montada com instâncias
  da página Componentes e usa as variáveis de cor, medida e os estilos de texto. Mudar um componente
  ou um token muda todas as telas.
- **Tema escuro por modo:** as páginas escuras são as mesmas telas com o modo Escuro da coleção
  Cores. O logo e o gradiente da tela de entrada trocam para a versão escura.
- **Camadas nomeadas:** botões e links se chamam `Botão · <rótulo>` e `Link · <rótulo>`, o que
  facilita achar e ligar elementos no protótipo.

## Protótipo navegável

Cada página de telas tem dois fluxos (o painel *Flows* do Figma mostra os dois):

| Fluxo | Começa em | Percurso |
|---|---|---|
| 1 · Acesso e rotina | Entrar | Entrar ou criar conta → onboarding → check-in → Hoje |
| 2 · Hoje | Hoje | Área logada: navegação lateral (ou abas no celular), trilha de primeiro uso, conta e LGPD |

Os botões que levam a outra tela no app levam também no protótipo, com transição de 180 ms. Os
que agem na própria tela (Concluir, Adiar, Remover, Perguntar) não navegam, e os estados que eles
geram estão desenhados na página Estados.

## Cobertura do épico 9

| Sub-issue | O que pede | Onde está |
|---|---|---|
| [#105 · 9.0](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/105) Identidade visual e guia | Paleta, tipografia, espaçamento, componentes, claro e escuro, contraste AA, alvo de 44 px, 390 px e desktop | [Design system](design-system.md) |
| [#106 · 9.1](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/106) Mapa da jornada e navegação | Fluxo completo, navegação desktop e celular, estados vazio, carregando, erro e bloqueio | Fluxos do protótipo e [estados gerais](telas-e-estados.md#91-estados-gerais) |
| [#107 · 9.2](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/107) Cadastro, login e consentimento | Cadastro com LGPD, senha errada, conta e exclusão | [Acesso e conta](telas-e-estados.md#92-acesso-e-conta) |
| [#108 · 9.3](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/108) Onboarding e cronotipo | Cronotipo, sono e refeições, Google Calendar somente leitura | [Onboarding](telas-e-estados.md#93-onboarding) |
| [#109 · 9.4](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/109) Check-in | Escalas numa tela, check-in falado, plano mantido ou recálculo | [Check-in](telas-e-estados.md#94-check-in) |
| [#110 · 9.5](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/110) Materiais e upload | Acervo, envio, revisão do extraído, processamento e recusa | [Materiais e upload](telas-e-estados.md#95-materiais-e-upload) |
| [#111 · 9.6](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/111) Compromissos e prazos | Compromissos fixos e prazos de hoje e dos próximos 7 dias | [Compromissos](telas-e-estados.md#96-compromissos-e-prazos) |
| [#112 · 9.7](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/112) Plano semanal | Grade e lista, justificativa, mensagem do mentor, reprovação, redução de danos, confirmar, impressão | [Plano semanal](telas-e-estados.md#97-plano-semanal) |
| [#113 · 9.8](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/113) Assistente e bloqueios | Resposta com fontes, recusas sem parecer erro, erros técnicos | [Assistente](telas-e-estados.md#98-assistente) |
| [#114 · 9.9](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/114) Protótipo navegável e teste | Jornada clicável e teste com Lucas, Lisa e Bob | Protótipo acima; roteiro em [teste com personas](teste-personas.md) |

**O que ainda falta:**

- **Publicar a biblioteca:** a página Componentes ainda não está publicada como biblioteca da equipe.
  Isso é feito na interface do Figma (painel Assets, *Publish*).
- **Aplicar os valores do estudo de cor no código:** os nomes dos tokens já batem com o CSS, mas os
  valores revisados ainda não foram levados para o `fundamentos.css`
  (ver [valores revisados](design-system.md#tokens-css)).
- **Estados no celular:** os estados estão desenhados no desktop, nos temas claro e escuro. No
  celular estão só as telas principais.
- **Teste com as personas:** as três sessões do roteiro ainda não foram feitas.

## Histórico

O épico começou com um protótipo em HTML, CSS e JavaScript, feito sem acesso ao Figma. Ele continua
em [`prototipo/`](prototipo/guia.md) como referência, com as capturas dele em `prototipo/capturas/`.
O planejamento original das sub-issues está em [plano-epico-9.md](plano-epico-9.md). O arquivo no
Figma substitui os dois como fonte do design e segue a implementação da `develop`.
