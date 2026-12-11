# Entrevista

## Introdução

Duas entrevistas com estudantes levantaram 41 necessidades (EN01 a EN41). Parte delas virou requisito do produto; a relação está em [Rastreabilidade](#rastreabilidade).

!!! warning "Registro incompleto"
    Perfil dos entrevistados, data, duração, entrevistadores e roteiro de perguntas não foram registrados. As falas entre aspas na coluna Origem são as anotadas pelo grupo. Itens marcados como _inferido_ ou _valor a validar_ não foram ditos pelo entrevistado.

## Metodologia

| Item | Registro |
|:---|:---|
| Objetivo | entender como estudantes organizam os estudos e o que falta nas ferramentas atuais |
| Participantes | 2; perfil não registrado |
| Formato, duração e datas | não registrado |
| Roteiro | não registrado |

**Tipos:** RF, requisito funcional; RNF, requisito não funcional; RN, regra de negócio.

## Requisitos Elicitados

### Entrevista 1

| ID | Descrição | Tipo | Origem |
|:---|:---|:---|:---|
| <a id="EN01"></a>EN01 | Criar ciclo de estudos semanal em que cada matéria tem uma quantidade de sessões a cumprir na semana, sem vínculo com dia ou horário. | RF | Ciclo de estudos citado como funcionalidade principal |
| <a id="EN02"></a>EN02 | Registrar a conclusão de uma sessão do ciclo em qualquer dia da semana corrente, descontando-a da meta semanal da matéria. | RF | "pode ir postergando, mas no final da semana tem que fechar aquele ciclo" |
| <a id="EN03"></a>EN03 | Reinício automático do progresso do ciclo a cada nova semana, sem transferência de sessões não concluídas. | RF | "não se cobra por ter estudado menos ou ter atrasado" |
| <a id="EN04"></a>EN04 | Ausência de notificações, rótulos ou indicadores de atraso quando a meta semanal de uma matéria não for atingida. | RNF | Postergar gera culpa e "bad vibe" |
| <a id="EN05"></a>EN05 | Agendar sessão de estudo de uma matéria em data e horário definidos. | RF | "tanto cronograma quanto ciclo de estudos" |
| <a id="EN06"></a>EN06 | Cadastro manual de provas e entregas com título, matéria, tipo e data limite. | RF | Datas chegam por roteiro, aviso em aula e grupo de WhatsApp |
| <a id="EN07"></a>EN07 | Recorrência semanal de entregas, com geração de uma ocorrência por semana até a data final informada. | RF | Relatório semanal esquecido |
| <a id="EN08"></a>EN08 | Lembrete por notificação antes da data limite de cada prova ou entrega, com antecedência configurável. | RF | Relatório semanal esquecido |
| <a id="EN09"></a>EN09 | Registro do horário habitual de dormir e de acordar. | RF | Estuda de madrugada e compensa o sono à tarde |
| <a id="EN10"></a>EN10 | Definir uma ou mais faixas de horário de maior produtividade. | RF | "o meu horário mais produtivo é de madrugada" |
| <a id="EN11"></a>EN11 | Sugestão de horários de estudo restrita às faixas de maior produtividade livres de sono e de compromissos. | RF | Aprovou um app que "sincroniza com o ciclo do sono" |
| <a id="EN12"></a>EN12 | Cadastro de compromissos fixos recorrentes com dias da semana, hora de início e hora de término. | RF | Rotina dividida entre faculdade e dois trabalhos |
| <a id="EN13"></a>EN13 | Importação de eventos a partir de arquivo de calendário `.ics`. | RF | "Acho que os dois" (trazer dados ou começar do zero) |
| <a id="EN14"></a>EN14 | Importação de provas e entregas a partir de planilha `.csv` com as colunas título, matéria, tipo e data. | RF | Idem |
| <a id="EN15"></a>EN15 | Concluir a configuração inicial sem importar dados. | RF | Idem |
| <a id="EN16"></a>EN16 | Duplicar ciclo de estudos anterior, mantendo matérias e metas com o progresso zerado. | RF | Quem para "não quer começar do zero tudo de novo" |
| <a id="EN17"></a>EN17 | Criação do primeiro ciclo de estudos por um novo usuário em no máximo 3 minutos _(valor a validar)_. | RNF | "não precisa gastar tanta energia para se planejar" |
| <a id="EN18"></a>EN18 | Lista de tópicos pendentes de revisão, agrupada por matéria _(inferido)_. | RF | "buscar conteúdo atrasado [...] tenho que rever" |

### Entrevista 2

| ID | Descrição | Tipo | Origem |
|:---|:---|:---|:---|
| <a id="EN19"></a>EN19 | Exibir as provas e entregas pendentes do dia, ordenadas da data limite mais próxima para a mais distante. | RF | "não sei priorizar [...] nem no dia" |
| <a id="EN20"></a>EN20 | Exibir as provas e entregas dos próximos 7 dias, ordenadas da data limite mais próxima para a mais distante. | RF | "nem na semana" |
| <a id="EN21"></a>EN21 | Visão única de calendário com todos os eventos do usuário, de qualquer tipo. | RF | Quer ver entregas e reuniões num só calendário |
| <a id="EN22"></a>EN22 | Filtro do calendário por tipo de evento. | RF | "se eu quero ver só as entregas [...] como se fosse um filtro" |
| <a id="EN23"></a>EN23 | Filtro do calendário por matéria. | RF | "se eu quero ver só de qual matéria" |
| <a id="EN24"></a>EN24 | Cadastro de compromissos avulsos com data, hora de início e hora de término. | RF | Reunião "vai afetar meu horário de estudo" |
| <a id="EN25"></a>EN25 | Bloquear os horários de compromissos avulsos e fixos para sugestões de estudo. | RF | Idem |
| <a id="EN26"></a>EN26 | Sincronização unidirecional Google Calendar → aplicativo de uma agenda escolhida pelo usuário, com alterações refletidas em até 15 minutos _(valor a validar)_. | RF | "Eu sempre anoto no Google Calendar" |
| <a id="EN27"></a>EN27 | Cadastro em lote de provas e entregas de uma mesma disciplina, em uma única operação. | RF | Passa as datas da ementa para o calendário |
| <a id="EN28"></a>EN28 | Editar a data limite de uma prova ou entrega já cadastrada. | RF | Professores mudam as datas do plano de ensino |
| <a id="EN29"></a>EN29 | Alerta de sobrecarga quando três ou mais provas ou entregas vencem na mesma semana. | RF | Os conflitos acontecem "em 3, 4 matérias" |
| <a id="EN30"></a>EN30 | Tarefas pessoais com data e horário, notificadas no horário definido. | RF | "Chego de noite e não lembro" |
| <a id="EN31"></a>EN31 | Definir uma ou mais faixas de horário de maior rendimento. | RF | Rende mais às 22h |
| <a id="EN32"></a>EN32 | Definir uma ou mais faixas de horário de baixo rendimento. | RF | 8h e depois do almoço "não dá pra tentar" |
| <a id="EN33"></a>EN33 | Excluir as faixas de baixo rendimento das sugestões de estudo. | RF | Idem |
| <a id="EN34"></a>EN34 | Cadastro de compromissos fixos recorrentes com dias da semana, hora de início e hora de término. | RF | Ônibus e curso de inglês na rotina |
| <a id="EN35"></a>EN35 | Preservar o período de sono nas sugestões de estudo quando não houver prova ou entrega nas próximas 24 horas. | RF | "se eu não tenho entrega [...] priorizo o sono" |
| <a id="EN36"></a>EN36 | Justificativa da prioridade apresentada junto a cada sugestão de estudo. | RF | Pediu um mentor que a direcionasse |
| <a id="EN37"></a>EN37 | Cadastro de hobbies. | RF | "é muito diferente descansar e ter um hobby" |
| <a id="EN38"></a>EN38 | Sugestão de horários livres para hobbies, em categoria distinta de descanso. | RF | Idem |
| <a id="EN39"></a>EN39 | Resumo diário das prioridades enviado por notificação no horário configurado _(inferido)_. | RF | Abriria o app ao chegar à universidade de manhã |
| <a id="EN40"></a>EN40 | Acesso a notas e horários restrito à conta do próprio usuário, sem compartilhamento com outros usuários ou terceiros. | RNF | Aceita compartilhar se "só eu vou ver" |
| <a id="EN41"></a>EN41 | Comercialização por assinatura anual de no máximo R$ 30. | RN | "Anual. 30 reais" |

## Rastreabilidade {: #rastreabilidade }

Necessidades que correspondem a um requisito do produto:

| Necessidade | Requisito | Relação |
|:---|:---|:---|
| [EN01](#EN01) | [RF02](../requisitos/requisitos-funcionais.md#RF02) | mesmo enunciado |
| [EN02](#EN02) | [RF08](../requisitos/requisitos-funcionais.md#RF08) | mesmo enunciado |
| [EN12](#EN12), [EN34](#EN34) | [RF12](../requisitos/requisitos-funcionais.md#RF12) | mesmo enunciado |
| [EN14](#EN14) | [RF10](../requisitos/requisitos-funcionais.md#RF10) | mesmo enunciado |
| [EN19](#EN19) | [RF14](../requisitos/requisitos-funcionais.md#RF14) | mesmo enunciado |
| [EN20](#EN20) | [RF13](../requisitos/requisitos-funcionais.md#RF13) | mesmo enunciado |
| [EN40](#EN40) | [RNF04](../requisitos/requisitos-nao-funcionais.md#RNF04) | mesmo enunciado |
| [EN10](#EN10), [EN11](#EN11), [EN31](#EN31), [EN32](#EN32), [EN33](#EN33) | [RF07](../requisitos/requisitos-funcionais.md#RF07) | mesmo tema: estudar nas faixas de maior rendimento. O produto calcula as faixas pelo cronotipo, e o estudante não as informa |
| [EN26](#EN26) | [RNF09](../requisitos/requisitos-nao-funcionais.md#RNF09) | mesmo tema: agenda do Google em um sentido só. A escrita opcional veio depois, na [ADR-0008](../decisoes/0008-escrita-agenda-writegate.md) |
| [EN36](#EN36) | [RNF12](../requisitos/requisitos-nao-funcionais.md#RNF12) | mesmo tema: justificativa da sugestão |
| [EN08](#EN08), [EN30](#EN30), [EN39](#EN39) | [RNF11](../requisitos/requisitos-nao-funcionais.md#RNF11) | mesmo tema: notificações |
| [EN04](#EN04) | [RNF05](../requisitos/requisitos-nao-funcionais.md#RNF05) | **conflito**: a entrevista pede que não haja aviso de atraso, e o requisito pede que haja |

## Conclusão

- **Flexibilidade sem culpa.** A Entrevista 1 pede metas semanais que aceitam adiamento e nenhum aviso de atraso.
- **Priorização.** A Entrevista 2 pede ajuda para decidir o que fazer hoje e nesta semana, com a razão de cada sugestão.
- **Ritmo próprio.** As duas pessoas rendem mais à noite ou de madrugada e querem que o sono seja considerado.
- **Pouco esforço para começar.** As duas já anotam prazos em outro lugar e querem aproveitar o que existe.

São duas entrevistas. Elas orientam o produto, mas não permitem generalizar para o público. O conflito entre [EN04](#EN04) e [RNF05](../requisitos/requisitos-nao-funcionais.md#RNF05) ainda precisa de decisão do grupo.
