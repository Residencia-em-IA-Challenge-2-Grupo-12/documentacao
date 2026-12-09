# ADR-0009: Modelos de linguagem e embeddings locais no Ollama

- **Status:** Aceita (com emenda para ProvedorLLM DI em dev/eval)
- **Origem:** [Stack Tecnológica](../plataforma/stack.md); relatórios de escolha de modelo em `pesquisa/experimentos/modelos/` do repositório da plataforma; [RNF08](../requisitos/requisitos-nao-funcionais.md#RNF08)

## Contexto

A documentação das semanas 2 e 3 deixava em aberto o provedor de LLM e de embeddings (Gemini ou OpenAI, ver [ADR-0004](0004-embeddings-agnosticos-com-fallback.md) e [ADR-0005](0005-grounding-estrito-e-rastreabilidade.md)). Os dados enviados ao modelo incluem rotina, sono, humor e materiais do estudante, que a LGPD trata como dados pessoais. Chamadas pagas por token também tornam a avaliação em lote (centenas de casos por agente) cara.

## Decisão

Em produção, todos os modelos rodam localmente no Ollama, no host, e as rotas da API não chamam serviços externos de IA.

- Embeddings: `bge-m3`.
- Um modelo por agente, escolhido por experimento com o mesmo conjunto de casos para todos os candidatos: `qwen3:8b` (assistente, Triagem, Communication), `llama3.1:8b` (Research, Analysis), `qwen3:4b-q8_0` (gatekeeper dos guardrails), `qwen3.5:4b` (multimodal). A tabela completa está em [Stack Tecnológica](../plataforma/stack.md#modelos-por-agente).
- Cada modelo é configurável por variável de ambiente; trocar de modelo não exige mudar código.

**Emenda para dev/eval.** Em processos isolados de desenvolvimento ou avaliação, a injeção de dependência de `ProvedorLLM` permite ativar um provedor remoto compatível com OpenAI mediante `LLM_PROVEDOR=openai_compat` e `LLM_PERMITIR_REMOTO_DEV=true`. A opção vale só para papéis textuais. Embeddings `bge-m3` e inferência multimodal continuam locais. BYOK em nuvem para ambientes multiusuário permanece condicionado a consentimento explícito e isolamento de chave e orçamento por requisição.

## Alternativas Consideradas

- **Gemini 2.5 Flash ou GPT-4o-mini por API:** melhor qualidade bruta, mas os dados do estudante sairiam da máquina e cada avaliação teria custo. A API do Gemini aparece só como comparação na semana 3 ([Avaliação via API do Gemini](../pesquisa/semana3/comparacao-api-gemini.md)).
- **Um único modelo para todos os agentes:** mais simples de operar, mas os experimentos mostraram diferenças grandes por tarefa (por exemplo, a quantização Q4 do `qwen3:4b` bloqueava 68,8% dos pedidos válidos nos guardrails).

## Consequências

- Em produção, os dados do estudante ficam no ambiente da aplicação.
- Avaliações em lote com o Ollama não têm custo por chamada.
- Exige máquina com 16 GB de memória e cerca de 31 GB de disco para todos os modelos; a primeira chamada de cada modelo é lenta.
- Se o Ollama cair, as partes com LLM falham; por isso cada agente tem um caminho determinístico (`MAESTRO_LLM=false`, `GUARDRAILS_EM_FALHA`).
