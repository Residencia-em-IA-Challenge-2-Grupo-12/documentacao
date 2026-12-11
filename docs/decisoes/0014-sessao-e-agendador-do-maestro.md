# ADR-0014: Sessão da conversa no Postgres e agendador no processo da API

- **Status:** Aceita
- **Origem:** issues [1.1] e [1.4] do repositório da plataforma; [Arquitetura da Aplicação](../plataforma/arquitetura.md)

## Contexto

O assistente esquecia a conversa ao sair da página, e o passo 1 do fluxo (o sistema pedir o check-in da manhã) não existia. A issue [1.1] foi escrita para SQLite + SQLModel, antes da decisão de ter só dois bancos, Postgres e Databricks. A issue [1.4] pedia para registrar a escolha entre APScheduler e cron.

## Decisão

- **Sessão:** `app.maestro_sessoes` e `app.maestro_mensagens`, com RLS e na lista de exclusão da LGPD. Os agentes não acessam SQL; só `app/modules/maestro/sessao.py` grava. Os testes usam a versão em memória e a do Postgres.
- **O que não é guardado:** mensagem bloqueada pelos guardrails, que pode conter relato de saúde ou ofensa.
- **Agendador:** uma tarefa no próprio processo da API, que confere a cada minuto quem chegou ao horário de acordar no seu fuso.
- **Um aviso por dia:** garantido por uma restrição única na tabela `app.notificacoes`, e não pela memória do agendador.
- **Entrega:** a web consulta `GET /estudantes/{id}/notificacoes`.

## Alternativas Consideradas

- **SQLite com SQLModel (texto da issue):** criaria um terceiro banco, sem RLS e fora da rotina de exclusão.
- **APScheduler:** uma dependência nova para uma conferência periódica; ainda exigiria a restrição única com mais de um processo.
- **Cron em container próprio:** mais um serviço para subir e monitorar, sem ganho nesta escala.
- **Web Push:** entrega com o navegador fechado, mas exige service worker e chaves. Fica para o [RNF11](../requisitos/requisitos-nao-funcionais.md#RNF11).

## Consequências

- A conversa e os avisos sobrevivem a restart, e a API pode ter mais de um processo sem duplicar avisos.
- O aviso só aparece com a web aberta.
- A passada lê o perfil de cada conta, uma por vez, por causa do RLS. Com milhares de contas, será preciso uma consulta dedicada.
