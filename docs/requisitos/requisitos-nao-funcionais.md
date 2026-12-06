# Requisitos Não Funcionais

<p align="center">Tabela 2: Requisitos Não Funcionais</p>

| ID | Descrição | Implementado |
|:---|:---|:---|
| <a id="RNF01"></a>RNF01 | Ser um sistema/app com uma identidade visual boa de utilizar. | Parcial: identidade visual em andamento no épico de design ([#104](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/104)) |
| <a id="RNF02"></a>RNF02 | Modo noturno/diurno. | Não |
| <a id="RNF03"></a>RNF03 | Widget para smartphone. | Não |
| <a id="RNF04"></a>RNF04 | Acesso a notas e horários restrito à conta do próprio usuário, sem compartilhamento com outros usuários ou terceiros. | Sim: sessão obrigatória e isolamento por estudante ([#93](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/93)) |
| <a id="RNF05"></a>RNF05 | Notificações, rótulos ou indicadores de atraso quando a meta semanal de uma matéria não for atingida. | Não |
| <a id="RNF06"></a>RNF06 | Upload e a geração de resumos de até 50 páginas, por exemplo, não devem passar de 60 segundos. | Sim: PDF de 50 páginas extraído em 22,8 s ([#100](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/100)) |
| <a id="RNF07"></a>RNF07 | Memória de histórico de aprendizado, por pelo menos 90 dias (ou menos). | Parcial: os dados ficam guardados sem prazo de expiração; o termo informa a retenção de 90 dias da auditoria ([#94](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/94)) |
| <a id="RNF08"></a>RNF08 | Dados pessoais de rotina, sono e compromissos devem ser tratados conforme a LGPD, com consentimento explícito e opção de exclusão de conta e dos dados. | Sim: consentimento versionado e exclusão de conta e dados ([#94](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/94)) |
| <a id="RNF09"></a>RNF09 | A integração com o Google Calendar deve conter somente a permissão de leitura, coerente com a sincronização unidirecional. | Sim ([#99](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/99)) |
| <a id="RNF10"></a>RNF10 | O sistema deve ser uma aplicação web responsiva, usável em navegadores, tanto de desktop quanto de dispositivos móveis. | Parcial: telas responsivas, o épico das telas está em andamento ([#115](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/115)) |
| <a id="RNF11"></a>RNF11 | Lembretes e notificações devem usar Web Push no navegador, depois que o usuário der permissão. | Não |
| <a id="RNF12"></a>RNF12 | Toda sugestão de estudo deve vir com uma justificativa em linguagem simples, citando os fatores considerados: prazo, faixa de rendimento e sono. | Sim: justificativa por bloco e mensagem citando prazo, carga e sono ([#20](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/20), [#50](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/50)) |
| <a id="RNF13"></a>RNF13 | A importação de .csv deve validar as colunas obrigatórias e informar quais linhas são inválidas, sem descartar as válidas. | Não |
