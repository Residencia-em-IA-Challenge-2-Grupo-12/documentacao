# Segurança e Privacidade

Como o StudyBuddy protege os dados do estudante e limita o que os agentes podem fazer. Esta página reúne o que estava em várias decisões; cada seção aponta a origem.

!!! info "Estado"
    Tudo o que está descrito como controle está implementado na `develop`. O que falta está em [Limitações](#limitacoes).

## Dados tratados

| Dado | Para quê | Onde fica |
| :-- | :-- | :-- |
| E-mail e senha | conta | `app.contas`; a senha, só como hash |
| Cronotipo, sono e refeições | montar o plano | `app.estudantes` |
| Humor, estresse, sono e fadiga | ajustar a carga | `app.checkins` |
| Materiais, prazos e compromissos | montar o plano | `app.materiais`, `app.compromissos_fixos` |
| Arquivos enviados e seus trechos | responder sobre os materiais | `app.documentos`, `app.material_trechos` |
| Conversa com o assistente | continuar de onde parou | `app.maestro_sessoes`, `app.maestro_mensagens` |
| Credencial do Google | ler e, se autorizado, escrever na agenda | cifrada, em tabelas próprias |
| Prompt e resposta dos modelos | auditoria | `auditoria.chamadas_llm`, mascarado |

Em produção, nenhum desses dados vai para um serviço externo de IA ([ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md)). Com o MLflow ligado, os traces mascarados vão para o Databricks; por padrão, ele vem desligado.

## LGPD

| Direito ou dever | Como é atendido |
| :-- | :-- |
| Consentimento | o cadastro exige aceitar o termo; a versão aceita e a data ficam gravadas |
| Finalidade | o termo diz o que é guardado, para quê e por quanto tempo |
| Revogação | `POST /conta/consentimento/revogar` bloqueia novos planos e ajustes |
| Acesso e portabilidade | `GET /conta/exportacao`, com botão na tela da conta |
| Exclusão | `DELETE /conta`, com a senha, apaga dados, arquivos, trechos e auditoria em uma transação |
| Retenção | auditoria por 90 dias (`AUDITORIA_RETENCAO_DIAS`); o resto, enquanto a conta existir |

A exclusão espera uma escrita em andamento na agenda terminar. A revogação do acesso no Google é tentada depois do commit e retomada quando a API reinicia ([ADR-0008](../decisoes/0008-escrita-agenda-writegate.md)).

## Acesso e isolamento

**Autenticação** ([ADR-0012](../decisoes/0012-autenticacao-e-isolamento.md)):

- senha com `scrypt` (N = 16.384, r = 8, p = 1) e sal de 16 bytes por conta;
- token de sessão aleatório de 256 bits; o banco guarda só o hash SHA-256;
- login com a mesma mensagem e o mesmo custo, exista ou não a conta, para não revelar e-mails cadastrados;
- validade de 12 horas nas rotas `/conta` (`SESSAO_HORAS`) e de 168 horas nas de `/api/v1` (`SESSAO_TTL_HORAS`).

**Isolamento por estudante**, em duas camadas:

1. a API tira o estudante da sessão, nunca de um campo enviado pelo cliente, e filtra por ele;
2. o Postgres aplica Row-Level Security: sem o titular definido na transação, a consulta não devolve linha nenhuma, mesmo que o código esqueça o filtro.

A API usa o papel `studybuddy_app`, que não é administrador e não pode ignorar essa regra. Na base científica ele só tem leitura. As exceções são tabelas que a API consulta antes de saber quem é o titular, como a de contas.

### Cifra das credenciais {: #cifra-das-credenciais }

| Credencial | Algoritmo | Código |
| :-- | :-- | :-- |
| Escrita na agenda (Jornada) | AES-256-GCM, ligada ao titular e à finalidade | `jornada/criptografia.py` |
| Leitura da agenda e estado do OAuth | fluxo SHA-256 em modo contador, com HMAC-SHA256 | `core/cifra.py` |

As duas detectam alteração do texto cifrado. A segunda é uma construção própria, feita só com a biblioteca padrão. Como a API já depende da biblioteca `cryptography`, o recomendado é usar AES-256-GCM nas duas.

Com o Postgres configurado, a API se recusa a guardar credencial sem `CREDENCIAIS_CHAVE` ou `AUDITORIA_SAL`.

## O que os agentes podem fazer

**Entrada.** Todo texto livre passa pelos guardrails antes de chegar aos agentes: injeção de prompt, limite clínico e escopo por regras, depois o gatekeeper com LLM. Se o classificador falhar, a mensagem é bloqueada por padrão. Resultados em [Avaliação dos Guardrails](../pesquisa/guardrails.md).

**Agenda.** Os agentes só leem. A escrita tem um caminho separado:

| Trava | O que garante |
| :-- | :-- |
| Permissão separada | a conexão de leitura não escreve; a escrita pede outro consentimento |
| Prévia e aprovação | nada é gravado sem o estudante confirmar o plano e marcar a sincronização |
| Validade de 30 minutos | aprovação antiga não vale para uma agenda que mudou |
| Registro do que foi aprovado | cada escrita é conferida contra a aprovação antes de sair |
| `WriteGate` e trava no Postgres | uma escrita por vez para cada estudante: o primeiro vale dentro do processo, a segunda entre processos |
| `If-Match` com ETag | evento alterado fora do StudyBuddy não é sobrescrito |

**Saída.** O plano só é entregue como aprovado depois do Validation, que é código. O verificador remove citação de fonte que o modelo não recebeu.

## Arquivos enviados

Verificações feitas antes de qualquer modelo:

| Risco | Controle |
| :-- | :-- |
| Arquivo enorme | 10 MiB; a API corta o envio enquanto ele chega, sem confiar no tamanho declarado |
| Tipo falso | o tipo vem do conteúdo, não da extensão; executáveis são recusados |
| PDF com código | recusa JavaScript, `/Launch`, `/OpenAction` executável e formulários de envio |
| Imagem que explode na memória | até 25 megapixels, com lado mínimo de 200 px |
| DOCX ou PPTX como bomba de compressão | até 50 MiB abertos e 500 entradas; macros recusadas |
| Documento longo | até 50 páginas; áudio até 10 minutos |
| Instrução escondida no documento | o texto extraído passa pela mesma barreira de injeção |

Nada entra no acervo sem o estudante revisar e confirmar.

## Registros

- E-mail, telefone, CPF e tokens são trocados por marcadores antes de ir para log, auditoria ou MLflow.
- O estudante aparece como um pseudônimo, um HMAC com sal. Sem o sal não dá para voltar à pessoa.
- Campos como `senha`, `token`, `email` e `nome` nunca são gravados em log.
- Erros não mostram stack trace nem repetem o que foi digitado.

O mascaramento usa padrões de texto. Nome próprio ou endereço escrito em uma mensagem não é reconhecido e pode ficar na auditoria até o fim da retenção.

## Segredos

Ficam em `.env`, fora do Git. O repositório traz valores de desenvolvimento para `CREDENCIAIS_CHAVE` e para as senhas do Postgres. **Eles precisam ser trocados antes de publicar a aplicação.** O banco só escuta em `127.0.0.1`.

## Limitações {: #limitacoes }

| Falta | Risco | Proposta |
| :-- | :-- | :-- |
| Limite de tentativas no login | adivinhação de senha por repetição | limite por conta e por endereço |
| Recuperação de senha por e-mail | quem esquece a senha perde o acesso | depende de um serviço de e-mail |
| HTTPS | token trafega aberto fora da máquina local | proxy com TLS no deploy |
| Container da API roda como root | uma falha na API tem mais alcance | usuário próprio, como já é na web |
| Análise de dependências | vulnerabilidade conhecida passa despercebida | Dependabot no repositório |
| Teste de invasão e relatório de impacto (RIPD) | riscos não avaliados por terceiros | antes do piloto com estudantes reais |
