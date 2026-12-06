# ADR-0010: Orquestração multiagente pelo Maestro, em código

- **Status:** Aceita
- **Origem:** [Arquitetura da Aplicação](../plataforma/arquitetura.md); issues [1.3] e [8.6] do repositório da plataforma; risco [R-02](../definicao-do-projeto/premissas-e-riscos.md#R-02)

## Contexto

O plano da semana envolve cinco papéis: guardrails, Research (contexto), Analysis (grade), Validation (regras de sobrecarga e sono) e Communication (mensagem). Um plano que fere o sono ou a carga máxima do estudante não pode chegar a ele como aprovado.

## Decisão

- O Maestro é código determinístico, sem LLM: decide a rota (`planejar`, `reducao_danos` com fadiga extrema, `reajustar` no recálculo) e encadeia os agentes.
- A grade é feita por regras (Analysis) e conferida por regras (Validation). O LLM entra só depois da aprovação, para a justificativa e o texto da mensagem.
- Loop Analysis e Validation: o Validation aponta violações, o Analysis refaz só o que foi apontado, até `MAESTRO_MAX_REAJUSTES` (3). Se terminar reprovado, o plano volta reprovado e a mensagem diz que não coube.
- Cada etapa vira um evento no `rastro`, que a API devolve.

## Alternativas Consideradas

- **Orquestrador LLM com ferramentas (agente que decide os próximos passos):** mais flexível, mas não garante a ordem guardrails, validação e só então mensagem, e torna o comportamento difícil de testar.
- **Um único prompt que monta o plano inteiro:** nada garantiria que os horários respeitam sono, compromissos e carga máxima; regras verificáveis garantem.

## Consequências

- O plano é reproduzível e testável sem Ollama (fakes nos testes, `MAESTRO_LLM=false`).
- Plano reprovado nunca aparece como aprovado.
- Novas rotas (por exemplo, classificar a intenção de uma mensagem livre, issue [1.2]) exigem código, não só prompt.
