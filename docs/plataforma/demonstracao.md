# Demonstração da Jornada

Roteiro da demonstração ([12.6]) e checklist de estabilidade ([12.7]). A jornada é a mesma que o teste ponta a ponta (`api/tests/test_jornada.py`) e o `make smoke` percorrem, então cada passo já foi exercitado antes de ir ao vivo.

## Persona e dados

**Lisa** ([PE02](../definicao-do-projeto/personas.md#PE02)), estudante de Engenharia com estágio à tarde e provas próximas. Ela mostra bem o conflito entre compromissos fixos, prazos e cansaço.

| Dado | Valor |
| :-- | :-- |
| Conta | e-mail descartável, criado na hora |
| Cronotipo e sono | matutina; dorme 23:00, acorda 07:00 |
| Refeições | 07:30, 12:00, 19:00 |
| Compromisso fixo | Estágio, segunda e quarta, 13:00 a 17:00 |
| Materiais | Cálculo (integrais, alta carga, prova na sexta), História (leitura, baixa carga) |
| Upload | ementa em PDF de 2 páginas com o tópico "Derivadas Parciais" |
| Check-in 1 | sono 7,5 h, fadiga 2, estresse 2 |
| Check-in 2 (recálculo) | sono 4 h, fadiga 5, estresse 5 |

## Roteiro

| # | Passo na tela | O que roda | De qual entrega | Onde ver | Tempo |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1 | Cadastro com o termo | `/conta/cadastro`, consentimento versionado, sessão Bearer | [8.2], [8.3] | `/conta/eu` | 20 s |
| 2 | Onboarding | `/fluxo/contexto`; perfil circadiano | [2.2], [8.4] | `/fluxo/perfil` | 30 s |
| 3 | Compromissos e prazos | `/fluxo/compromissos`, `/fluxo/prazos/proximos` | [8.5] | tela de prazos | 30 s |
| 4 | Upload da ementa | guardrails de arquivo, extração multimodal (`qwen3.5:4b`), revisão e confirmação | [6.x], [8.9] | lista de materiais | 40 s (50 páginas: 22,8 s medidos) |
| 5 | Check-in | 4 escalas e horas de sono | [2.2], [8.4] | `/fluxo/checkin/ultimo` | 20 s |
| 6 | Plano da semana | Maestro: Research, Analysis e Validation em loop, Communication | [1.3], [8.6] | `rastro` na resposta; estágio respeitado na grade | 45 s (41 s medidos) |
| 7 | Confirmar | grava só no StudyBuddy, nada no Google Calendar | [8.8], ADR-0007 | `/fluxo/plano/confirmado` | 10 s |
| 8 | Novo check-in cansada e recálculo | rota de redução de danos, lista do que mudou, nada gravado sem aceite | [8.7] | tela do plano | 45 s |
| 9 | Pergunta ao assistente | "O que cai na prova da minha ementa?": RAG nos materiais dela, com citação | [6.4], [8.10] | fontes na resposta | 30 s |
| 10 | Pedido fora do escopo | guardrails bloqueiam com mensagem fixa | [4.x] | `veredito` | 15 s |
| 11 | Excluir a conta | apaga banco, materiais no Chroma e auditoria | [8.3] | contagem zerada | 15 s |

Total de cerca de 5 minutos de tela, mais a fala. Os tempos com LLM só valem com os modelos já carregados (ver o checklist).

Componentes obrigatórios e o passo em que aparecem:

| Componente | Passo |
| :-- | :-- |
| Web ponta a ponta | todos |
| Guardrails | 4, 10 |
| Maestro e os cinco agentes | 6, 8 |
| RAG com citação | 9 |
| Multimodal | 4 |
| Ingestão e base científica | 6 e 9 (evidências citadas vêm do índice publicado) |
| LGPD | 1, 11 |

## Checklist pré-demo

Na véspera:

- [ ] `develop` com o CI verde e a release para a `main` aberta ([8.0]).
- [ ] `make indice` (ou `publicar`) feito; `/health` com `status: "ok"`.
- [ ] Todos os modelos baixados (`ollama list`).
- [ ] `make smoke` verde duas vezes seguidas.
- [ ] PDF da ementa e dados da Lisa num arquivo à mão.

Uma hora antes:

- [ ] `OLLAMA_HOST=0.0.0.0 ollama serve` e `make up`.
- [ ] `make smoke` para carregar os modelos na memória (a primeira chamada de cada modelo é a mais lenta).
- [ ] Web em modo real, navegador em janela anônima, zoom ajustado ao projetor.
- [ ] Nenhum outro processo pesado usando a GPU ou a memória.

## Plano B

| Falha | O que fazer |
| :-- | :-- |
| Ollama lento ou fora | `MAESTRO_LLM=false` e reiniciar a API: o plano sai só com regras, sem a mensagem escrita pelo LLM; o assistente fica fora |
| Upload estoura o tempo | Usar a ementa de 2 páginas; se falhar, cadastrar os materiais à mão no passo 3 |
| API fora | Mostrar o vídeo de backup |
| Rede da sala | Nada depende de internet, exceto o Google Calendar, que não entra no roteiro |

## Ensaio

- [ ] Gravar o vídeo de backup da jornada inteira, com os passos 1 a 11.
- [ ] Um ensaio completo com o grupo, cronometrando cada passo.
- [ ] Registrar aqui os ajustes que o ensaio pedir.

O vídeo e o ensaio dependem do grupo e ainda não foram feitos.
