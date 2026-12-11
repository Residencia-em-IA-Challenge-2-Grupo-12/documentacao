# ADR-0008: Escrita na agenda com WriteGate e aprovação do estudante

- **Status:** Aceita (implementada nos PRs [#219](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/219) e [#228](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/pull/228) do studybuddy)
- **Origem:** [ADR-0007](0007-google-calendar-somente-leitura.md), [épico 13](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/142) e [proposta de escrita na agenda em StudyBuddy](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/blob/feat/migracao-study-atlas/docs/adr-0008-escrita-agenda-writegate.md)

## Contexto

O estudante pode querer sincronizar os blocos de um plano confirmado com o Google Calendar. A agenda contém dados pessoais e pode mudar entre a prévia e a confirmação. A integração precisa preservar o acesso somente leitura dos agentes, a autonomia do estudante sobre a escrita externa e o acesso ao plano mesmo quando o provedor estiver indisponível.

## Decisão

Research e os demais agentes leem a agenda pelo contrato `ProvedorAgenda`, com credenciais de escopo `calendar.readonly`. A Jornada só pode sincronizar quando o estudante autenticado aceita o termo LGPD, conecta um calendário, ativa a opção de sincronização e aprova explicitamente a prévia. A conexão para escrita exige consentimento separado e incremental para `calendar.events` ou `calendar.events.owned`. As credenciais de escrita ficam em tabela dedicada e são cifradas com AES-256-GCM, com dados associados ao titular e à finalidade.

A Jornada grava primeiro o plano confirmado no banco relacional da aplicação. Se o provedor estiver indisponível na confirmação, a Jornada usa a ocupação observada na prévia, salva o plano e registra `nao_solicitada` ou `erro` no claim, conforme tenha havido pedido de sincronização. A escrita externa requer nova prévia e confirmação bem-sucedida.

A escrita fica no pacote `agenda_escrita`. O `WriteGate` admite um escritor ativo por estudante em cada processo e aguarda as operações em andamento ao encerrar o acesso. O `ApprovalClaim` persistido identifica titular, plano, seção, revisão, resumo criptográfico da agenda e ações aprovadas, incluindo cargas úteis e ETags observados. O `ClaimedCalendar` confere o claim antes de cada escrita e a Jornada registra o resultado de cada ação. Os eventos do StudyBuddy usam IDs determinísticos (`sb` seguido de 32 dígitos hexadecimais) e propriedades privadas que identificam a ocorrência de estudo e a semana.

Ao alterar ou remover um evento, o cliente verifica a propriedade do evento e envia o ETag observado com `If-Match`. Respostas HTTP 409 ou 412 sinalizam conflito. Se uma criação retornar 409, o cliente consulta o evento e considera a ação concluída somente se a propriedade e o conteúdo coincidirem com a aprovação. Em caso de divergência, preserva a alteração externa e o plano confirmado no produto. Uma nova prévia permite observar as mudanças e obter nova aprovação.

O login Google usa OIDC com `openid email profile`, PKCE S256, nonce e estado vinculado ao navegador. O callback devolve um código de troca válido por 60 segundos. A troca emite o token de sessão, cujo hash fica no banco. O primeiro login Google e o vínculo a um cadastro local com e-mail ainda sem verificação exigem novo aceite LGPD. Nesse vínculo, a Jornada invalida a senha anterior, as sessões, os estados OAuth e a credencial de escrita da conta.

A exclusão LGPD aguarda a escrita ativa e apaga em uma transação no PostgreSQL os registros da Jornada e do Research, os uploads e os trechos do estudante no pgvector. A transação também registra as revogações externas pendentes em uma fila cifrada. A API tenta revogar o acesso depois do commit e retoma a fila na próxima inicialização.

## Alternativas Consideradas

- Manter toda a integração somente leitura, conforme a ADR-0007. Preserva a permissão mínima, mas exige que o estudante transfira manualmente os blocos para a agenda.
- Adotar sincronização automática com permissão ampla. Reduz a interação na confirmação, mas amplia o acesso e permite alterações sem aprovação específica do estudante.

## Consequências

- O estudante pode consultar ou imprimir o plano em A4 mesmo com a agenda externa indisponível.
- O plano confirmado e as operações remotas têm persistências distintas. O histórico do claim permite investigar quais ações foram enviadas ou concluídas após uma interrupção. Nova prévia e confirmação permitem reconciliar o calendário externo.
- A sincronização depende da autorização do provedor e dos limites do calendário escolhido. O CalendarPit 0.9.7, no perfil Compose `calendarpit`, permite verificar OAuth, ETags e reconciliação com dados e credenciais fictícios.
