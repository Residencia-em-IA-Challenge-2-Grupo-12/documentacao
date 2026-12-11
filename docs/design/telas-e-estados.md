# Telas e estados

As 13 telas do StudyBuddy e os estados de cada uma, como estão no
[arquivo do Figma](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo). As
telas seguem a branch `develop`: textos, ordem das seções e dados de exemplo vêm do código e dos
mocks. Aqui aparecem só alguns prints; o arquivo tem todas as telas e estados nos dois temas.

## Telas

Página **Telas** no Figma, desktop com 1440 px de largura. A barra lateral fica fixa ao rolar e marca
o destino atual.

| Tela | Rota | No Figma |
|---|---|---|
| Entrar | `/entrar` | [01 Entrar](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=62-1154) |
| Cadastro | `/cadastro` | [02 Cadastro](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=62-1182) |
| Hoje | `/hoje` | [03 Hoje](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=53-671) |
| Onboarding | `/onboarding` | [04 Onboarding](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=55-943) |
| Check-in | `/check-in` | [05 Check-in](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=55-796) |
| Materiais | `/materiais` | [06 Materiais](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=56-869) |
| Compromissos | `/compromissos` | [07 Compromissos](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=56-1038) |
| Planejamento | `/plano` | [08 Planejamento](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=59-963) |
| Bem-estar | `/bem-estar` | [09 Bem-estar](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=60-1074) |
| Assistente | `/assistente` | [10 Assistente](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=61-1090) |
| Conta | `/conta` | [11 Conta](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=61-1176) |
| Editar perfil | `/conta/editar` | [12 Editar perfil](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=61-1286) |
| Gerenciar conta | `/conta/gerenciar` | [13 Gerenciar conta](https://www.figma.com/design/R3DD8KzU5uchvTGTdkEdaU/studybuddy-prototipo?node-id=61-1371) |

**Entrar.** Painel com a proposta do produto à esquerda e o formulário à direita. Cadastro segue o
mesmo layout, com o aceite do termo de uso.

![Entrar](imagens/tela-entrar.png)

**Planejamento.** Grade da semana com sessões de estudo e compromissos fixos, metas por matéria,
contexto do estudante e próximas provas.

![Planejamento semanal](imagens/tela-plano.png)

**Materiais.** Acervo por disciplina, documentos já indexados e o envio de PDF ou foto, com os
limites de segurança à vista.

![Materiais](imagens/tela-materiais.png)

**Bem-estar.** Indicadores da semana e gráficos de energia, estresse e sono. Cada gráfico tem uma
tabela com os mesmos dados, para leitor de tela.

![Bem-estar](imagens/tela-bem-estar.png)

## Celular {#celular}

Páginas **Telas mobile** e **Telas mobile escuro**, com 390 px. Até 1024 px a barra lateral vira uma
barra superior (logo, tema e menu "Mais") e abas fixas embaixo. As colunas viram uma pilha e a grade
do plano vira uma lista por dia.

![Hoje no celular](imagens/mobile-hoje.png){ width="260" }
![Planejamento no celular](imagens/mobile-plano.png){ width="260" }
![Hoje no celular, tema escuro](imagens/mobile-hoje-escuro.png){ width="260" }

## Tema escuro {#tema-escuro}

Páginas **Telas escuro**, **Estados escuro** e **Telas mobile escuro**. São as mesmas telas com o
modo Escuro aplicado: nada é redesenhado à mão.

![Hoje no tema escuro](imagens/tela-hoje-escuro.png)

## Estados {#estados}

Página **Estados** (e **Estados escuro**), com 40 estados agrupados por sub-issue do épico 9. Cada
grupo é uma seção do Figma.

### 9.1 · Estados gerais {#91-estados-gerais}

| Estado | O que mostra |
|---|---|
| Carregando | Texto de status ("Carregando StudyBuddy…"). A develop não usa spinner nem skeleton |
| Passo anterior pendente | "Falta o onboarding": o passo depende do anterior e oferece "Ir para o onboarding" |
| Erro técnico | Aviso de erro com o código para suporte e "Verificar conexão", e aviso de atenção quando o modelo local está fora do ar |
| Bloqueio por guardrail | Aviso de recusa, em tom neutro-azulado, com a frase e a causa do bloqueio |

![Erro técnico no Assistente](imagens/estado-erro-tecnico.png)

### 9.2 · Acesso e conta {#92-acesso-e-conta}

Entrar com senha incorreta, sessão expirada, cadastro com e-mail já usado, cadastro sem aceite do
termo e a confirmação da exclusão da conta.

![Entrar com senha incorreta](imagens/estado-senha-incorreta.png)

### 9.3 · Onboarding {#93-onboarding}

Passo 2 (sono, refeições e expediente), o erro de validação quando uma refeição cai no horário de
sono, e o passo 3 com o Google Calendar. A tela deixa claro que a conexão é somente leitura e separa
a autorização de escrita, que é opcional.

![Onboarding, passo 3: Google Calendar](imagens/estado-onboarding-calendar.png)

### 9.4 · Check-in {#94-check-in}

Depois de registrar: plano mantido ou proposta de ajuste, que só vale se o estudante confirmar. O
check-in por voz tem os estados gravando, revisão da transcrição e modelo indisponível.

![Proposta de ajuste depois do check-in](imagens/estado-checkin-proposta.png)

![Revisão do check-in por voz](imagens/estado-checkin-voz-revisao.png)

### 9.5 · Materiais e upload {#95-materiais-e-upload}

Processamento, arquivo recusado, revisão do que foi extraído e foto degradada. Na revisão, cada
campo mostra a evidência do documento; o que foi estimado sem trecho literal aparece em destaque e
nada entra no acervo sem aceite.

![Revisão da extração](imagens/estado-materiais-revisao.png)

![Arquivo recusado](imagens/estado-materiais-recusa.png)

### 9.6 · Compromissos e prazos {#96-compromissos-e-prazos}

Lista vazia, diálogo de novo compromisso, erro de validação e confirmação de remoção.

![Novo compromisso fixo](imagens/estado-compromissos-novo.png)

### 9.7 · Plano semanal {#97-plano-semanal}

Semana sem plano, gerando proposta, proposta com mensagem do mentor, "Por que este horário?",
proposta reprovada pela validação, redução de danos e plano confirmado.

![Proposta com mensagem do mentor](imagens/estado-plano-mentor.png)

![Por que este horário?](imagens/estado-plano-por-que.png)

![Proposta reprovada](imagens/estado-plano-reprovado.png)

### 9.8 · Assistente {#98-assistente}

Carregando, resposta com citações e fontes, recusa fora do escopo, recusa por limite clínico, sem
base para responder, erro técnico e proposta de plano no chat. As recusas usam o tom de recusa, não
o de erro, para parecerem decisão do produto e não falha do sistema.

![Resposta com fontes](imagens/estado-assistente-resposta.png)

![Recusa por limite clínico](imagens/estado-assistente-recusa.png)

![Resposta com fontes, tema escuro](imagens/estado-assistente-resposta-escuro.png)
