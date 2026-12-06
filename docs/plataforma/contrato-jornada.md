# Contrato HTTP da jornada

Contrato entre a web (`web/`) e a API (`api/`) da aplicação ponta a ponta ([8.1]). A fonte da verdade é o OpenAPI que o FastAPI gera (`http://localhost:8000/docs` com a API rodando); esta página registra as decisões e a lista de rotas, gerada desse OpenAPI.

Todas as respostas que usam modelos de linguagem passam por modelos locais no Ollama; nenhuma rota chama serviço externo de IA.

## Decisões

| Decisão | Escolha | Por quê |
| :-- | :-- | :-- |
| Prefixo das rotas | `/fluxo/*` para a jornada, `/conta/*` para conta e LGPD, `/multimodal/*` para upload, `/assistente/*` para perguntas | A web já chamava `/fluxo/*` desde os mocks; o `POST /mentor` proposto na [1.5] juntaria plano, check-in e materiais numa rota só e esconderia o passo a passo que a interface mostra. |
| Quem é o estudante | Sempre pela sessão: `Authorization: Bearer <token>` devolvido em `/conta/cadastro` ou `/conta/login`. Nunca pelo corpo | Isolamento por estudante (RNF04). Com `AUTH_OBRIGATORIA=false` (só desenvolvimento), sem token vale o header `X-Estudante-Id`. |
| Check-in | A web manda as 4 escalas (humor, estresse, qualidade do sono, fadiga, de 1 a 5) e as horas de sono; a API deriva `energia = 6 - fadiga` e grava as escalas junto do `CheckIn` (energia, horas de sono, estresse) | O contrato dos agentes usa 3 campos; as escalas extras alimentam o tom do Communication e a rota de redução de danos do Maestro (fadiga 5/5). |
| Guardrails | Bloqueio não é erro HTTP: a rota responde 200 com `veredito.permitido = false` e `resposta_bloqueio` | A web mostra a mensagem fixa sem parecer falha (`exigirPermitido` em `web/src/lib/veredito.ts`). |
| Plano | `POST /fluxo/plano` monta a proposta e não grava; `POST /fluxo/confirmar` grava só no produto, nunca no Google Calendar (ADR-0007) | O estudante revisa antes de aceitar. |
| Recálculo | `POST /fluxo/plano/recalcular` devolve proposta e `mudancas` (o que mudou e por quê); aceitar é confirmar a proposta, recusar é não fazer nada | O plano novo nunca substitui o atual sem aprovação ([8.7]). |

## Formato de erro

Um formato só, o do FastAPI: corpo JSON com `detail`.

| Status | Quando | `detail` |
| :-- | :-- | :-- |
| 401 | sem token, token inválido ou expirado (com o header `WWW-Authenticate: Bearer`) | frase para o estudante |
| 403 | senha errada ao excluir a conta | frase |
| 404 | recurso do estudante que não existe (perfil, material, plano confirmado) | frase |
| 409 | e-mail já cadastrado; termo aceito numa versão antiga; id de material repetido | frase |
| 422 | corpo fora do contrato | lista `[{loc, msg}]` (a web junta em uma frase) |
| 503 / 504 | Ollama fora do ar ou índice ausente / modelo passou do tempo | frase técnica |

## Rotas

| Método | Rota | Corpo | Resposta |
| :-- | :-- | :-- | :-- |
| GET | `/assistente/info` | — | `InfoOut` |
| POST | `/assistente/perguntar` | `PerguntaIn` | `RespostaOut` |
| POST | `/fluxo/contexto` | `EntradaOnboardingIn` | `ContextoEstudante` |
| GET | `/fluxo/perfil` | — | `PerfilEstudante` |
| PUT | `/fluxo/perfil` | `PerfilIn` | `PerfilEstudante` |
| POST | `/fluxo/checkin` | `CheckInIn` | `CheckInOut` |
| GET | `/fluxo/checkin/ultimo` | — | `RegistroCheckIn` |
| GET | `/fluxo/checkins` | — | lista de `RegistroCheckIn` |
| GET | `/fluxo/materiais` | — | lista de `Material` |
| POST | `/fluxo/materiais` | `MateriaisLoteIn` | lista de `Material` |
| POST | `/fluxo/materiais/itens` | `MaterialCreateIn` | `Material` |
| PUT | `/fluxo/materiais/{material_id}` | `MaterialUpdateIn` | `Material` |
| DELETE | `/fluxo/materiais/{material_id}` | — | — |
| GET | `/fluxo/compromissos` | — | lista de `CompromissoFixo` |
| POST | `/fluxo/compromissos` | `CompromissoCreateIn` | `CompromissoFixo` |
| PUT | `/fluxo/compromissos/{compromisso_id}` | `CompromissoUpdateIn` | `CompromissoFixo` |
| DELETE | `/fluxo/compromissos/{compromisso_id}` | — | — |
| GET | `/fluxo/prazos/hoje` | — | lista de `PrazoItemOut` |
| GET | `/fluxo/prazos/proximos` | — | lista de `PrazoItemOut` |
| GET | `/fluxo/agenda/oauth-url` | — | `AgendaOAuthUrlOut` |
| GET | `/fluxo/agenda/callback` | — | `AgendaStatusOut` |
| GET | `/fluxo/agenda/status` | — | `AgendaStatusOut` |
| POST | `/fluxo/agenda/conectar` | `AgendaConectarIn` | `AgendaStatusOut` |
| DELETE | `/fluxo/agenda` | — | — |
| POST | `/fluxo/plano` | `PlanoIn` | `PlanoOut` |
| POST | `/fluxo/plano/recalcular` | `RecalcularIn` | `RecalculoOut` |
| POST | `/fluxo/confirmar` | `ConfirmarPlanoIn` | `ConfirmarPlanoOut` |
| GET | `/fluxo/plano/confirmado` | — | `PlanoConfirmado` |
| GET | `/conta/termo` | — | `TermoOut` |
| POST | `/conta/cadastro` | `CadastroIn` | `SessaoOut` |
| POST | `/conta/login` | `LoginIn` | `SessaoOut` |
| POST | `/conta/sair` | — | — |
| GET | `/conta/eu` | — | `ContaOut` |
| DELETE | `/conta` | `ExclusaoIn` | `ExclusaoOut` |
| POST | `/multimodal/extrair` | arquivo (multipart) | `ResultadoExtracao` |
| POST | `/multimodal/confirmar` | `ConfirmarExtracaoIn` | `ConfirmarExtracaoOut` |

`GET /conta/termo` e `POST /conta/cadastro` e `/conta/login` são as únicas rotas da jornada sem sessão. O cadastro exige `consentimento: true` e a `termo_versao` atual; a exclusão (`DELETE /conta`, com a senha) apaga perfil, check-ins, materiais, compromissos, planos, credencial da agenda, a coleção vetorial dos materiais e os registros de chamadas de LLM ligados ao estudante.

## Mocks da web

`web/src/lib/mock.ts` responde pelas mesmas rotas e formatos, para a web funcionar sem backend (`NEXT_PUBLIC_API_MODE=mock`). `web/scripts/validar-mocks.py` confere os mocks contra os contratos da API.
