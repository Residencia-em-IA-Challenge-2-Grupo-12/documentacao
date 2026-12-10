# Ensaio e Checklist de Estabilidade

Checklist de estabilidade, plano B e registro do ensaio da demonstração ([12.7]). O roteiro passo a passo, a persona e os tempos estão em [Demonstração da Jornada](demonstracao.md) ([12.6]); como subir o ambiente está em [Execução e Implantação](execucao.md).

## Checklist pré-demo

### Na véspera

- [ ] `develop` com o CI verde e a release para a `main` aberta ([8.0]).
- [ ] `api/.env` copiado de `api/.env.example`, com `AUTH_OBRIGATORIA=true`, `MAESTRO_LLM=true` e `GUARDRAILS_LLM=true`.
- [ ] Banco e índice prontos: `make up`, `make migrate` e `make indice` (ou `python -m ingestao publicar`).
- [ ] `GET http://localhost:8000/health` responde `status: "ok"`, `ollama: "ok"`, `postgres: "ok"`, `indice.existe: true` (com `indice.trechos` maior que zero) e `fora_do_ar` vazio.
- [ ] `GET /metricas/resumo` (com a sessão da persona) responde, para mostrar os números de produto no fim da demo.
- [ ] Modelos baixados no Ollama (`ollama list`). Os padrões vêm de `api/app/core/config.py`:

| Modelo | Variável | Usado em | Obrigatório na demo |
| :-- | :-- | :-- | :-- |
| `bge-m3` | `OLLAMA_EMBEDDING_MODEL` | embeddings da pergunta, do índice e dos materiais | sim |
| `qwen3:8b` | `OLLAMA_LLM_MODEL`, `OLLAMA_TRIAGEM_MODEL`, `OLLAMA_COMMUNICATION_MODEL` | assistente, Triagem e abertura da mensagem do plano | sim |
| `llama3.1:8b` | `OLLAMA_ANALYSIS_MODEL`, `OLLAMA_RESEARCH_MODEL` | justificativa das técnicas do plano | sim |
| `qwen3:4b-q8_0` | `OLLAMA_GUARDRAILS_MODEL`, `OLLAMA_MODERACAO_MODEL` | gatekeeper dos guardrails | sim |
| `qwen3.5:4b` | `OLLAMA_MULTIMODAL_MODEL` | extração do PDF da ementa | sim |
| `phi4-mini` | `OLLAMA_GUARDRAILS_FALLBACK_MODEL` | reserva do gatekeeper | não |
| `gemma4:e4b` | `OLLAMA_MULTIMODAL_FALLBACK_MODEL`, `OLLAMA_AUDIO_MODEL` | reserva do multimodal e áudio | não |

- [ ] `make smoke` verde duas vezes seguidas. Ele cria uma conta descartável, percorre onboarding, check-in, materiais, plano pelo Maestro, confirmação e uma pergunta ao assistente, e exclui a conta no fim.
- [ ] Dados da persona prontos num arquivo à mão (tabela "Persona e dados" do [roteiro](demonstracao.md#persona-e-dados)) e o PDF da ementa de 2 páginas salvo na máquina da apresentação.
- [ ] Vídeo de backup gravado e copiado para a máquina da apresentação (ver [Plano B](#plano-b)).

Os dados da persona não são pré-carregados por script: a conta da Lisa é criada ao vivo no passo 1 do roteiro, e o perfil, os compromissos, os materiais e os check-ins são preenchidos pela web nos passos seguintes. Para ensaiar sem sujar o banco, use um e-mail descartável e exclua a conta no passo 11, como o `make smoke` faz.

### Uma hora antes

- [ ] Ollama aberto (no Linux, `OLLAMA_HOST=0.0.0.0 ollama serve`) e `make up`.
- [ ] `make smoke` para carregar os modelos na memória (a primeira chamada de cada modelo é a mais lenta).
- [ ] `GET /health` conferido de novo.
- [ ] Web em modo real (sem o aviso de "modo mock"), navegador em janela anônima, zoom ajustado ao projetor.
- [ ] Nenhum outro processo pesado usando a GPU ou a memória.

## Plano B

### Se o Ollama cair ou ficar lento demais

O que continua funcionando sem LLM:

| Parte | Comportamento sem Ollama | O que fazer |
| :-- | :-- | :-- |
| Plano da semana | Com `MAESTRO_LLM=false`, o Maestro monta o plano só com regras: Research, Analysis e Validation são determinísticos; ficam de fora o gatekeeper do pedido, a justificativa das técnicas e a abertura escrita pelo LLM, e a mensagem sai em lista (`mensagem_padrao`) | Definir `MAESTRO_LLM=false` no `api/.env` e reiniciar a API (`make up`) |
| Validation | Sempre determinístico; aprova ou reprova igual | nada |
| Guardrails | Com `GUARDRAILS_LLM=false`, ficam as barreiras por regras (injection, limite clínico e escopo); sem isso, a falha do classificador bloqueia por padrão (`GUARDRAILS_EM_FALHA=bloquear`) com uma mensagem de indisponibilidade | Definir `GUARDRAILS_LLM=false` e reiniciar a API; o passo 10 do roteiro (pedido fora do escopo) continua funcionando se o exemplo for pego pelas regras |
| Assistente | A busca precisa do `bge-m3` e a resposta do `qwen3:8b`: a API responde 503 e a web mostra "O servidor está sem índice ou o Ollama não está respondendo", com a opção de tentar de novo | Pular o passo 9 ou mostrá-lo no vídeo |
| Upload multimodal | A extração depende do `qwen3.5:4b` | Cadastrar os materiais à mão no passo 3 |
| Mensagem do plano | Se só o Communication falhar, o plano chega com a grade em lista, sem derrubar a rota | nada |

### Outras falhas

| Falha | O que fazer |
| :-- | :-- |
| Upload estoura o tempo | Usar a ementa de 2 páginas; se falhar, cadastrar os materiais à mão no passo 3 |
| API ou banco fora | `make up` de novo; se não voltar em um minuto, mostrar o vídeo de backup |
| Rede da sala | Nada depende de internet, exceto o Google Calendar, que não entra no roteiro (a demo usa a `AgendaLocal`) |

### Vídeo de backup

Gravação da jornada inteira, com os passos 1 a 11 do roteiro, feita depois de um ensaio sem falhas. Guardar uma cópia local na máquina da apresentação e outra num link compartilhado com o grupo.

| Item | Preencher |
| :-- | :-- |
| Data da gravação | |
| Quem gravou | |
| Versão (commit da `develop`) | |
| Onde está a cópia local | |
| Link compartilhado | |

## Registro do ensaio

Modelo para o grupo preencher a cada ensaio. Copie o bloco abaixo para um ensaio novo.

### Ensaio n.º __

| Campo | Preencher |
| :-- | :-- |
| Data e horário | |
| Participantes | |
| Máquina e versão (commit da `develop`) | |
| `make smoke` antes do ensaio | verde / vermelho |
| Tempo total da jornada | |

Tempo por passo:

| # | Passo | Tempo previsto | Tempo medido | Observação |
| :-- | :-- | :-- | :-- | :-- |
| 1 | Cadastro com o termo | 20 s | | |
| 2 | Onboarding | 30 s | | |
| 3 | Compromissos e prazos | 30 s | | |
| 4 | Upload da ementa | 40 s | | |
| 5 | Check-in | 20 s | | |
| 6 | Plano da semana | 45 s | | |
| 7 | Confirmar | 10 s | | |
| 8 | Novo check-in e recálculo | 45 s | | |
| 9 | Pergunta ao assistente | 30 s | | |
| 10 | Pedido fora do escopo | 15 s | | |
| 11 | Excluir a conta | 15 s | | |

Problemas encontrados:

| # | Passo | O que aconteceu | Gravidade | Responsável |
| :-- | :-- | :-- | :-- | :-- |
| | | | | |

Ajustes decididos:

| # | Ajuste | Onde (código, roteiro, fala) | Responsável | Feito? |
| :-- | :-- | :-- | :-- | :-- |
| | | | | |
