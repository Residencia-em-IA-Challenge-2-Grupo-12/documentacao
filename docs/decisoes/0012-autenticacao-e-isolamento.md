# ADR-0012: Autenticação por sessão e isolamento por estudante

- **Status:** Aceita
- **Origem:** [RF01](../requisitos/requisitos-funcionais.md#RF01), [RNF04](../requisitos/requisitos-nao-funcionais.md#RNF04), [RNF08](../requisitos/requisitos-nao-funcionais.md#RNF08); issues [8.2] e [8.3]; [Contrato da jornada](../plataforma/contrato-jornada.md)

## Contexto

Até o épico 8, a API identificava o estudante por um header (`X-Estudante-Id`) que o próprio cliente escolhia: qualquer um lia os dados de qualquer outro. A LGPD exige consentimento explícito e exclusão da conta e dos dados.

## Decisão

- Cadastro com e-mail e senha só com o consentimento aceito na versão atual do termo; a versão e a data ficam gravadas.
- Senha guardada com scrypt e sal. Login devolve um token opaco aleatório; o banco guarda só o hash do token, com validade de `SESSAO_HORAS`.
- Toda rota da jornada resolve o estudante pela sessão (`Authorization: Bearer`); sem sessão, 401. O header antigo só vale com `AUTH_OBRIGATORIA=false`, em desenvolvimento.
- `DELETE /conta`, com a senha, apaga as tabelas do estudante, os trechos dos materiais no pgvector, a auditoria das chamadas a LLM e a conta com as sessões.

## Alternativas Consideradas

- **JWT assinado:** não precisa de consulta ao banco, mas não dá para revogar no logout ou na exclusão sem lista de bloqueio.
- **Login só com Google (OAuth/OIDC):** descartado como única forma. O login Google foi acrescentado depois, nas rotas `/api/v1`, ao lado de e-mail e senha ([ADR-0008](0008-escrita-agenda-writegate.md)).

## Consequências

- Um estudante não lê nem altera dados de outro, mesmo mandando o id alheio (coberto por teste).
- Senha, token e e-mail não aparecem em resposta nem em log (coberto por teste).
- Sem recuperação de senha por e-mail nesta etapa.
