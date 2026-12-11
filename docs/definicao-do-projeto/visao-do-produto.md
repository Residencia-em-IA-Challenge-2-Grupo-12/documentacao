# Visão do Produto

!!! warning "Rascunho a validar pelo grupo"
    Texto montado a partir do que já está em [Cenário e Problema](cenario-e-problema.md), [Personas](personas.md), [Requisitos](../requisitos/index.md) e nas decisões de arquitetura. O grupo ainda não o aprovou.

## Visão do Produto {: #visao-do-produto }

!!! quote "Declaração de Visão do Produto"
    Para **estudantes que conciliam várias disciplinas, prazos e compromissos pessoais**, cujo problema é **manter um plano de estudos realista quando a rotina muda**, o **StudyBuddy** é **um assistente de planejamento de estudos** que **monta a semana conforme os prazos, o cronotipo e o cansaço do dia** — diferente de **agendas e cronogramas fixos, que o estudante refaz à mão a cada imprevisto**. Nosso produto **explica cada sugestão com base em artigos científicos, protege o sono e só altera algo com a aprovação do estudante**.

## Matriz É / Não É / Faz / Não Faz {: #matriz-e-nao-e-faz-nao-faz }

| Dimensão | Descrição |
|:---|:---|
| **É** | Uma aplicação web que organiza a semana de estudos e responde a dúvidas sobre como estudar, citando a fonte. |
| **Não É** | Um curso, um ambiente virtual de aprendizagem, um gerenciador de tarefas genérico ou um serviço de saúde. |
| **Faz** | Monta e recalcula o plano; coloca o conteúdo difícil no pico de alerta; lê PDFs e imagens e propõe prazos; lê a agenda do Google e, com autorização, grava nela o plano confirmado; reduz a carga em dias de exaustão. |
| **Não Faz** | Não dá diagnóstico nem orientação médica; não ensina o conteúdo das disciplinas; não muda a agenda sem aprovação; não marca estudo no horário de sono; não envia dados do estudante a serviços externos de IA. |

## Objetivos de Negócio e MVP {: #objetivos-de-negocio-e-mvp }

### Hipótese de Validação {: #hipotese-de-validacao }

> Se o plano semanal respeitar o cronotipo, os prazos e o cansaço informado, e puder ser refeito em poucos passos quando algo muda, os estudantes cumprirão pelo menos 75% das sessões planejadas sem estudar no horário de sono.

Ela será confirmada se, no piloto, [M-01](metricas-de-sucesso.md) ficar em 75% ou mais e M-P01 abaixo de 5%. O piloto ainda não aconteceu.

### Métricas de Sucesso (KPIs) {: #metricas-de-sucesso-kpis }

As métricas definidas pelo grupo estão em [Métricas de Sucesso](metricas-de-sucesso.md).

### Restrições de Negócio Relevantes para o MVP {: #restricoes-de-negocio-relevantes-para-o-mvp }

- **Dados sensíveis:** sono, humor e rotina exigem consentimento e exclusão ([RNF08](../requisitos/requisitos-nao-funcionais.md#RNF08)). Por isso os modelos rodam localmente ([ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md)).
- **Hardware:** os modelos locais pedem pelo menos 16 GB de memória e limitam quantas pessoas são atendidas ao mesmo tempo ([Custos](../plataforma/custos.md)).
- **Orçamento:** o processamento dos artigos usa a versão gratuita do Databricks, com cota diária.
- **Aplicativo nativo:** fora do MVP; a entrega é uma aplicação web responsiva ([ADR-0006](../decisoes/0006-aplicacao-web-responsiva.md)).
