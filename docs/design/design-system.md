# Design system

Fundamentos visuais do StudyBuddy no Figma: cores, tipografia, medidas e componentes. Atende à
sub-issue [#105 — 9.0 Identidade visual e guia](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/105).

- **Arquivo:** [studybuddy-prototipo no Figma](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo)
- **Página "Design System":** [tokens, tipografia, medidas e padrões](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=21-105)
- **Página "Componentes":** [biblioteca de componentes](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=32-2)

Tudo no arquivo é feito com variáveis e estilos: nenhuma tela usa cor solta. A troca entre os
temas claro e escuro é só a troca de modo da coleção **Cores**.

![Princípios do estudo de cor](imagens/design-system-cores.png)

## Coleções de variáveis

| Coleção | Modos | O que guarda |
|---|---|---|
| **Paleta** | Valor | Primitivas: 11 famílias com escala de 50 a 950 (laranja, neutro quente, ameixa, verde, âmbar, vermelho, azul, índigo, terracota, salmão, rosa, mostarda) |
| **Cores** | Claro, Escuro | Tokens semânticos (`superficie/*`, `tinta/*`, `acento/*`, `estado/*`…), sempre como alias de uma primitiva |
| **Medidas** | Padrão | Raios, espaçamentos, layout, tamanhos de texto, famílias de fonte e tamanhos de controle |

## Cores

### Estudo de cor

O laranja da marca (`#f05a1e`, `laranja-500`) é a cor principal. A paleta foi gerada em OKLCH, um
espaço de cor perceptual: o mesmo passo da escala tem a mesma luminosidade em todas as famílias,
então o contraste fica previsível.

- **Laranja como cor principal.** `laranja-500` vai no logo, nos ícones ativos, nos indicadores e nos
  gráficos. A ação principal usa `laranja-600` (`#cd4401`, 4,75:1 com texto branco). Texto e links
  laranja usam `laranja-700` (6,58:1).
- **Proporção 60 · 30 · 10.** 60% neutros quentes (papel e superfícies), 30% tinta ameixa (texto e
  cartões de destaque), 10% laranja (ação, seleção e foco).
- **Neutro quente.** Os cinzas têm um leve matiz laranja (croma 0,006 a 60°). Isso tira o tom
  esverdeado dos cinzas antigos (`#f2f2f0`, `#e3e4e2`).
- **Modo escuro.** Os papéis são os mesmos, com os passos invertidos: texto usa 300 e fundos usam 950.
  A ação principal vira `laranja-500` com texto quase preto (5,81:1). Superfícies elevadas clareiam
  em vez de usar sombra.

![Paleta primitiva em OKLCH](imagens/design-system-paleta.png)

### Tokens semânticos e equivalência com o CSS {#tokens-css}

A 9.0 pede que os tokens tenham o mesmo nome do CSS. No Figma os grupos usam `/`. Cada token
corresponde a uma variável de `web/src/app/fundamentos.css` na develop:

| Token no Figma | Variável no CSS | Claro | Escuro |
|---|---|---|---|
| `superficie/papel` | `--papel` | `neutro-100` | `neutro-990` |
| `superficie/base` | `--superficie` | `neutro-0` | `neutro-980` |
| `superficie/2` | `--superficie-2` | `neutro-50` | `neutro-970` |
| `superficie/3` | `--superficie-3` | `neutro-200` | `neutro-960` |
| `tinta/principal` | `--tinta` | `ameixa-950` | `neutro-50` |
| `tinta/secundaria` | `--tinta-secundaria` | `neutro-700` | `neutro-300` |
| `tinta/terciaria` | `--tinta-3` | `neutro-600` | `neutro-400` |
| `linha/padrao` | `--linha` | `neutro-200` | `neutro-900` |
| `linha/forte` | `--linha-forte` | `neutro-500` | `neutro-600` |
| `acento/base` | `--acento` | `laranja-500` | `laranja-400` |
| `acento/escuro` | `--acento-escuro` | `laranja-700` | `laranja-300` |
| `acento/suave` | `--acento-suave` | `laranja-50` | `laranja-950` |
| `acento/borda` | `--acento-borda` | `laranja-200` | `laranja-800` |
| `acao/primaria` | `--inverso` | `laranja-600` | `laranja-500` |
| `acao/primaria-texto` | `--inverso-texto` | `neutro-0` | `neutro-990` |
| `acao/primaria-hover` | `--inverso-hover` | `laranja-700` | `laranja-400` |
| `destaque/fundo` | `--destaque` | `ameixa-950` | `neutro-950` |
| `destaque/texto` | `--destaque-texto` | `neutro-0` | `neutro-50` |
| `destaque/linha`, `destaque/suave` | `--destaque-linha`, `--destaque-suave` | branco 16% e 10% | branco 14% e 8% |
| `destaque/borda`, `destaque/acento` | `--destaque-borda`, `--destaque-acento` | `ameixa-900`, `laranja-400` | `neutro-800`, `laranja-400` |
| `estado/sucesso`, `-fundo` | `--sucesso`, `--sucesso-fundo` | `verde-700`, `verde-50` | `verde-300`, `verde-950` |
| `estado/atencao`, `-fundo` | `--atencao`, `--atencao-fundo` | `ambar-700`, `ambar-50` | `ambar-300`, `ambar-950` |
| `estado/erro`, `-fundo` | `--erro`, `--erro-fundo` | `vermelho-700`, `vermelho-50` | `vermelho-300`, `vermelho-950` |
| `estado/info`, `-fundo` | `--info`, `--info-fundo` | `azul-700`, `azul-50` | `azul-300`, `azul-950` |
| `estado/recusa`, `-fundo`, `-borda` | `--recusa`, `--recusa-fundo`, `--recusa-borda` | `indigo-700`, `-50`, `-200` | `indigo-300`, `-950`, `-800` |
| `categoria/<cor>`, `categoria/<cor>-fundo` | `--cat-<cor>`, `--cat-<cor>-fundo` | passos 700 e 50 | passos 300 e 950 |
| `grafico/energia`, `estresse`, `sono` | `--grafico-energia`, `-estresse`, `-sono` | `laranja-500`, `azul-600`, `indigo-600` | `laranja-400`, `azul-400`, `indigo-400` |
| `gradiente/1`, `2`, `3`, `base` | `--grad-1`, `-2`, `-3`, `--grad-base` | passos 100 e `neutro-50` | passos 900 e `neutro-980` |

!!! note "Valores revisados"
    Os nomes são os da develop, mas os valores vêm do estudo de cor acima e ainda não foram levados
    para o `fundamentos.css`. Exemplo: na develop `--papel` é `#f2f2f0` e o botão principal usa
    `--inverso` ameixa (`#2b1e2e`). No Figma o papel é `#f2eeeb` e a ação principal é laranja. Para
    aplicar, basta trocar os valores das variáveis no CSS: os nomes já batem.

### Contraste

O mínimo é 4,5:1 para texto normal (AA) e 3:1 para texto grande, ícones e bordas de controle
(critério 1.4.11 da WCAG 2.2). Os 50 pares de texto e fundo da tabela de contraste passam nos dois
modos. Alguns exemplos:

| Par | Claro | Escuro |
|---|---|---|
| `tinta/principal` sobre `superficie/papel` | 15,85:1 | 17,90:1 |
| `tinta/secundaria` sobre `superficie/base` | 6,85:1 | 12,18:1 |
| Texto da ação principal sobre `acao/primaria` | 4,75:1 | 5,81:1 |
| `acento/escuro` (links) sobre `superficie/base` | 6,58:1 | 10,43:1 |
| `linha/forte` (borda de controle) sobre `superficie/base` | 3,12:1 | 4,14:1 |

![Tabela de contraste no Figma](imagens/design-system-contraste.png)

## Tipografia

Duas famílias, como na develop: **Manrope** nos títulos e números e **Instrument Sans** no corpo,
nos controles e nos rótulos.

| Estilo | Fonte | Tamanho | Uso |
|---|---|---|---|
| Display/Herói | Manrope SemiBold | 44 | Título da página (`--texto-display`) |
| Display/Título de página | Manrope SemiBold | 36 | Saudação de Hoje, títulos de formulário |
| Display/Número | Manrope Bold | 24 | Valores de indicadores |
| Título/Cartão | Manrope Bold | 18 | Título de cartão |
| Título/Seção | Instrument Sans SemiBold | 18 | Título de seção |
| Título/H2, Título/H3 | Instrument Sans SemiBold | 16, 14 | Subtítulos |
| Corpo/Padrão, Corpo/Destaque | Instrument Sans Regular, Medium | 16 | Texto corrido (`--texto-corpo`) |
| Corpo/Menor, Corpo/Menor forte | Instrument Sans Regular, SemiBold | 14 | Descrições (`--texto-menor`) |
| Corpo/Micro | Instrument Sans Regular | 13 | Metadados, legendas (`--texto-micro`, mínimo) |
| Rótulo/Botão, Rótulo/Campo, Rótulo/Selo | Instrument Sans SemiBold | 14, 13, 12 | Controles |

![Estilos de texto](imagens/design-system-tipografia.png)

## Medidas

| Grupo | Valores | Equivalente no CSS |
|---|---|---|
| `raio/*` | xl 26, padrao 20, md 14, sm 10, pilula 999 | `--raio-xl`, `--raio`, `--raio-md`, `--raio-sm` |
| `espaco/*` | 2, 4, 6, 8, 10, 12, 14, 16, 20, 24, 32, 40, 48, 64 | espaçamentos dos módulos |
| `layout/*` | barra-lateral 264, topo 88, largura-max 1280, coluna 736, prosa 544 | `--barra`, `--topo`, `--largura`, `--coluna`, `--prosa` |
| `texto/*` | display 44, corpo 16, menor 14, micro 13 | `--texto-display`, `--texto-corpo`, `--texto-menor`, `--texto-micro` |
| `tamanho/*` | alvo-toque 44, controle 44, controle-compacto 38, controle-grande 54, icone 20, icone-sm 18, avatar 36, borda 1, indicador 2, foco 2 | alturas de `globals.css` e `app-shell.css` |

### Padrões

- **Foco visível:** anel de 2 px (`tamanho/foco`) em `acento/escuro`, afastado 2 px, em todo elemento
  interativo.
- **Alvo de toque:** mínimo de 44 × 44 px para botões, links de navegação e opções.
- **Movimento:** 180 ms com `cubic-bezier(0.22, 1, 0.36, 1)` (`--movimento`), respeitando
  `prefers-reduced-motion`.
- **Responsivo:** até 1024 px a barra lateral vira barra superior com abas inferiores fixas. O
  conteúdo tem largura máxima de 1280 px.
- **Recusa do assistente:** quando não há fonte nos materiais, a recusa usa o aviso do tipo Recusa,
  em tom neutro-azulado, explica o motivo e sugere a próxima ação. Não pode parecer erro do sistema.

## Componentes {#componentes}

A página **Componentes** tem 34 componentes. Os de várias variantes são conjuntos com propriedades
(texto, troca de ícone e booleanas), então as telas só mudam as propriedades e nunca desanexam a
instância.

![Botão: tipos e estados](imagens/componente-botao.png)

![Aviso: info, atenção, erro, sucesso e recusa](imagens/componente-aviso.png)

| Componente | Variantes e propriedades |
|---|---|
| Ícone | hoje, plano, materiais, agenda, assistente, bem-estar, lua, sol |
| Botão | Tipo: Principal, Secundário, Neutro, Perigo, Link, Perigo contorno. Estado: Padrão, Hover, Pressionado, Foco, Desabilitado (30 variantes). Rótulo |
| Campo | Padrão, Preenchido, Foco, Erro, Desabilitado. Rótulo, Valor |
| Caixa de seleção, Opção, Segmentado/Item | Marcada ou desmarcada, selecionada ou não |
| Escala de energia | Padrão, Selecionado. Valor, Rótulo |
| Selo | Neutro, Sucesso, Urgente |
| Aviso | Info, Atenção, Erro, Sucesso, Recusa. Título, Mensagem |
| Cartão, Indicador, Dado, Avatar | Cartão Padrão e Destaque. Indicador com rótulo, valor e variação |
| Navegação/Item, Trilha/Item | Padrão, Hover, Ativo. Trilha marca o passo atual da jornada |
| Shell/Barra lateral | Item ativo: Hoje, Planejamento, Materiais, Compromissos, Bem-estar, Assistente ou Nenhum |
| Shell/Abas mobile, Shell/Barra superior | Navegação do celular, com o mesmo item ativo |
| Sessão, Prazo, Dia do calendário | Sessão pendente ou concluída. Prazo compacto ou detalhado. Dia padrão, hoje, prazo, sessão ou fora do mês |
| Material, Compromisso, Meta, Bloco do plano, Arquivo de exemplo | Itens de lista das telas de materiais, compromissos e plano |

O shell de navegação tem uma variante por item ativo, no desktop e no celular:

![Shell: barra lateral, barra superior e abas do celular](imagens/componente-shell.png)
