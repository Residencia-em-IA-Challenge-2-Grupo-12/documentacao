# Estudo: Colocar o StudyBuddy em Produção

Como levar o projeto atual do `make up` local para um endereço público: o que falta no código, onde hospedar, quais modelos usar, quanto custa e em que ordem fazer.

!!! info "Estado"
    - **Proposta, para decisão do grupo.** Nada desta página está implantado.
    - **Verificado no código:** impeditivos e limites da aplicação, na `develop` de 2026-12-11.
    - **Medido:** tamanhos de imagem e banco, memória em uso e tempo do `bge-m3` em CPU.
    - **Consultado em 2026-12-11:** preços e limites, nas páginas oficiais listadas em [Fontes](#fontes). Sem impostos nem câmbio.
    - **Não avaliado:** qualidade e latência de qualquer modelo remoto neste projeto.

!!! success "Decisão de 2026-12-13"
    Orçamento zero e até 5 pessoas: o grupo escolheu o **cenário A**, com tudo rodando na máquina do grupo e os modelos locais. O passo a passo está em [Produção Local](producao-local.md). A recomendação abaixo continua valendo se o piloto crescer.

O estudo serve de base para o épico [#243](https://github.com/Residencia-em-IA-Challenge-2-Grupo-12/studybuddy/issues/243) e as issues #232 a #242.

## Resposta curta

**Recomendação:** uma máquina virtual pequena, sem GPU, em São Paulo, com o mesmo Docker Compose, um proxy com TLS e os textos gerados por um LLM remoto. O `bge-m3` continua local, em CPU.

| Pergunta | Resposta |
| :-- | :-- |
| Dá para publicar hoje? | Não. Há [sete impeditivos](#impeditivos), todos de configuração, segurança ou decisão. Nenhum exige reescrever a aplicação |
| Precisa de GPU? | Só se os LLMs continuarem locais. O `bge-m3` roda bem em CPU |
| Quanto custa? | Cerca de US$ 31 por mês para 100 estudantes: US$ 24 da máquina e US$ 6,50 de LLM |
| Dá para ser de graça? | Para demonstração, sim. Para o piloto, as cotas gratuitas de LLM não cobrem 30 estudantes |
| O que decide o prazo? | A avaliação de qualidade do modelo remoto e o novo termo de consentimento, não a infraestrutura |

**Decisão que vem antes de tudo.** O [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md) diz que, em produção, todos os modelos são locais. A recomendação muda isso para os papéis de texto e precisa de um ADR novo (#242). Se o grupo mantiver o ADR-0009, o caminho é o [cenário D](#cenarios), com GPU.

**Para a banca de 14/12,** o mais seguro é continuar com a demonstração local. Nada aqui precisa estar pronto até lá.

## Ponto de partida {: #ponto-de-partida }

| Medida | Valor | O que implica |
| :-- | :-- | :-- |
| Memória em uso, parado: API, web e Postgres | 183, 110 e 69 MiB | cabem em uma máquina de 4 GB |
| Imagens: API, web e Postgres | 243, 514 e 653 MB | cerca de 1,4 GB em disco |
| Banco completo | 388 MB, sendo 337 MB do schema `rag` | passa de 75% do limite do Supabase gratuito |
| Base científica | 22.600 trechos, 1.024 dimensões, índice HNSW | trocar o modelo de embedding obriga a refazer tudo |
| Tokens por pergunta | 4.232 de entrada e 675 de saída | base do [custo](#custo) |

Memória, imagens e banco foram medidos em uma máquina de desenvolvimento Linux, sem carga.

### O `bge-m3` em CPU {: #bge-m3-em-cpu }

Esta medida define a recomendação: sem GPU, o embedding continua viável.

| Threads | Pergunta curta, p50 | p95 | 8 trechos de cerca de 1.000 caracteres |
| --: | --: | --: | --: |
| 2 | 96 ms | 97 ms | 9,0 s |
| 4 | 57 ms | 58 ms | 4,8 s |

- Memória: cerca de 1,25 GB.
- Condições: Ollama com a GPU desligada, Intel Core Ultra 9 185H, 20 perguntas por configuração, sem concorrência. **Uma vCPU de nuvem deve ser mais lenta:** repita a medida na máquina escolhida.
- Refazer os 22.600 trechos levaria de 4 a 7 horas nesse ritmo. Por isso a base deve ir pronta, com `pg_dump` do schema `rag`, e não ser recalculada no servidor.

## Impeditivos {: #impeditivos }

O que precisa ser resolvido antes de qualquer estudante acessar por link.

| # | Impeditivo | Evidência | Correção |
| --: | :-- | :-- | :-- |
| 1 | Credenciais públicas | o `docker-compose.yml` versiona a senha do Postgres e um padrão para `CREDENCIAIS_CHAVE`; `005_papel_aplicacao.sql` fixa a senha de `studybuddy_app` | segredos só no servidor; a API recusa iniciar em produção com os valores de desenvolvimento; `ALTER ROLE` depois da migração |
| 2 | Endereços fixos de desenvolvimento | `CORS_ORIGINS` e `OLLAMA_BASE_URL` estão escritos no Compose e vencem o `.env` | arquivo `compose.prod.yml` com os valores de produção |
| 3 | Sem TLS, e a API ignora o proxy | o Uvicorn sobe com `--no-proxy-headers` | proxy com TLS e `--forwarded-allow-ips` só com o endereço do proxy ([detalhe](#proxy)) |
| 4 | Login por senha sem limite de tentativas | nenhum limitador no código | limite por IP e por conta no login e no cadastro, e por estudante nas rotas com LLM |
| 5 | LLM remoto bloqueado em produção | `ProvedorLLM` exige `LLM_PERMITIR_REMOTO_DEV=true` | ADR novo e uma variável própria para produção; não reutilizar a de desenvolvimento |
| 6 | Termo não cita IA de terceiros | `TERMO_VERSAO = "2026-12-v2"` | nova versão com provedor, finalidade, dados enviados e prazo |
| 7 | Sem backup nem restauração testada | não existe rotina | `pg_dump` diário cifrado, fora da máquina, e um teste de volta |

Os itens 5 e 6 só valem para os cenários com LLM remoto.

### O que o proxy quebra sem ajuste {: #proxy }

Com `--no-proxy-headers`, atrás de um proxy a API vê todas as requisições vindas do mesmo endereço e em HTTP. Dois efeitos verificados no código:

- **Cookie sem `Secure`.** O cookie do login Google usa `request.url.scheme == "https"`, que dá falso (`jornada/router.py`).
- **Limite compartilhado.** Só 16 logins Google podem ficar pendentes por origem, em janelas de 10 minutos. Com uma origem só, o limite vale para todos os estudantes juntos.

A correção é aceitar os cabeçalhos **apenas do proxy**. Liberar para qualquer origem deixaria o cliente forjar o próprio IP e contornar o limite de tentativas.

### Não impede, mas limita {: #limites-do-codigo }

| Característica | Consequência para a hospedagem |
| :-- | :-- |
| O agendador do check-in roda dentro da API, a cada minuto | a API precisa ficar sempre ligada; plataforma que dorme perde o aviso da manhã |
| Perguntas levam dezenas de segundos | o limite de tempo do proxy ou da plataforma precisa ser maior que o pior caso |
| Travas de sessão no banco (`pg_advisory_lock`) | não funcionam com pool em modo transação, como o do Neon; use a conexão direta |
| Uma conexão nova por operação | some ao limite do banco gerenciado; não afeta o Postgres na mesma máquina |
| Embedding, imagem, PDF e voz só falam com o Ollama | levar esses papéis para fora exige código novo |
| Arquivos enviados ficam no Postgres, até 10 MiB cada | entram no backup e na cota do banco; não é preciso contratar armazenamento de arquivos no piloto |
| `/health` confere o Ollama, e não o provedor remoto | o estado ficaria `ok` com o LLM fora do ar |
| Endereço da API embutido no build da web | uma imagem da web por ambiente |
| Migrações fora da imagem da API | o deploy precisa dos scripts de `scripts/sql` na mesma versão |

## Cenários {: #cenarios }

| | A. Túnel | B. Gratuito distribuído | **C. VM sem GPU** | D. VM com GPU | E. Plataforma paga |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Onde roda | máquina do grupo | Vercel, Render, Neon | uma VM, com Compose | servidor dedicado, com Compose | Render e Neon |
| LLM de texto | local | remoto, cota gratuita | remoto, pago por uso | local | remoto, pago por uso |
| Embedding | local | remoto | local, em CPU | local | remoto |
| Custo fixo por mês | zero | zero | US$ 24 | 214 € e 209 € de instalação | cerca de US$ 51 |
| Fica em São Paulo | não se aplica | só o banco | sim | não, Helsinque | só o banco |
| Sempre ligado | enquanto a máquina estiver | não | sim | sim | sim |
| Código novo | mínimo | alto | baixo | mínimo | médio |
| Muda o ADR-0009 | não | sim | sim, só texto | não | sim |
| Serve para | banca e teste guiado | vitrine | **piloto** | piloto sem terceiros | crescimento |

### A. Túnel para a máquina do grupo

O Cloudflare Tunnel publica a aplicação local sem abrir portas e existe em todos os planos. É o caminho mais curto para mostrar um link.

- O proxy da Cloudflare encerra respostas que passam de 125 s. Uma pergunta leva cerca de 42 s no Apple M4, mas a leitura de PDF ou a fila de vários usuários pode passar disso.
- Depende de uma pessoa, da energia e da internet dela. Não é produção.

Mesmo aqui valem os impeditivos 1 a 4: o endereço é público.

### B. Gratuito distribuído

É a leitura literal do épico #243. Os problemas aparecem na soma das partes:

| Parte | Limite | Choque com o projeto |
| :-- | :-- | :-- |
| API no Render gratuito | 0,1 CPU, 512 MB, dorme após 15 min sem tráfego e leva cerca de 1 min para voltar | a API cabe, o `bge-m3` não; o agendador para; não há região na América do Sul |
| Banco no Neon gratuito | 1 GB, 100 CU-horas por mês, com São Paulo disponível | cabe. Mas, com a API acordada, o agendador consulta o banco a cada minuto e impede a suspensão: as horas acabam em cerca de 17 dias |
| Banco no Supabase gratuito | 500 MB, pausa após 1 semana parado, sem backup | sobram cerca de 110 MB |
| Web na Vercel Hobby | uso pessoal e não comercial; função de até 300 s | atende; um uso por instituição exigiria confirmar o plano |
| Front e API em domínios diferentes | cookies do OAuth são `SameSite=Lax` | o navegador descarta o cookie na chamada entre sites; exige domínio próprio com subdomínios |
| LLM gratuito | ver [cotas](#cotas-gratuitas) | não cobre o piloto |

Além disso, o embedding teria de virar remoto, com código novo. Serve como vitrine, e não como piloto.

### C. VM sem GPU (recomendado) {: #cenario-c }

[![Diagrama de implantação proposto: o navegador acessa por HTTPS um proxy Caddy em uma máquina virtual em São Paulo, que encaminha para a web e a API; a API usa o Postgres e o Ollama com bge-m3 na mesma máquina e chama o Google e um LLM remoto; o banco envia um backup cifrado para fora](../assets/diagramas/implantacao-piloto.png)](../assets/diagramas/implantacao-piloto.png)

*Implantação proposta para o piloto.*

- **Aproveita o que existe.** Compose, migrações, RLS, agendador e travas funcionam como hoje.
- **Não refaz a base.** Mesmo embedding, mesmos vetores, mesmo corte do porteiro.
- **Limita o que sai.** Só os textos dos agentes vão ao provedor. Banco, arquivos e vetores ficam em São Paulo.
- **Uma máquina só.** Se ela cair, tudo cai. Para um piloto, é aceitável com backup testado.

| Máquina | Recursos | Preço | Observação |
| :-- | :-- | :-- | :-- |
| **AWS Lightsail, São Paulo** | 2 vCPU, 4 GB, 80 GB | US$ 24 por mês | primeira opção; a soma medida fica perto de 1,6 GB, mais o sistema |
| AWS Lightsail, São Paulo | 2 vCPU, 8 GB, 160 GB | US$ 44 por mês | se homologação e produção dividirem a máquina |
| Oracle Always Free | 2 OCPU ARM, 12 GB, 200 GB | zero | imagens precisam ser construídas para ARM; instância ociosa pode ser retomada pela Oracle |

A Oracle atende à meta de custo zero do épico e pode ser testada primeiro. A disponibilidade de máquina gratuita nas regiões brasileiras não foi confirmada.

### D. VM com GPU

É a [proposta atual](producao-e-cicd.md#estratégia-de-deploy-proposta) e o único cenário, além do túnel, que mantém o ADR-0009. Nenhum dado vai para IA de terceiros.

- O Hetzner GEX45 tem 24 GB de memória de vídeo e custa 214 € por mês, sem impostos, mais 209 € de instalação. Fica em Helsinque: os dados saem do Brasil do mesmo jeito.
- Uma L4 alugada por hora tem mediana de US$ 0,80, cerca de US$ 584 por mês ligada o tempo todo.
- O Cloud Run com GPU reduz a zero quando parado, mas não oferece GPU em São Paulo.
- Poucas gerações por vez: o limite é a fila, e não o número de cadastrados.

Só compensa se a privacidade for requisito absoluto ou se a instituição ceder a máquina.

### E. Plataforma paga

Render pago (API com 2 GB por US$ 25 e web por US$ 7) e Neon Launch, estimado em US$ 19 com o banco sempre ligado. Tira a operação da máquina, mas custa o dobro do C, exige embedding remoto e deixa a API fora do Brasil. Faz sentido quando uma máquina não bastar.

## Modelos remotos {: #modelos-remotos }

A API já tem o adaptador `openai_compat`. Ele troca **todos** os papéis de texto por um único modelo.

| Candidato | Entrada / saída por 1 mi | 100 estudantes/mês | Uso dos dados, segundo o provedor |
| :-- | :-- | --: | :-- |
| **Maritaca `S5-br-sp`** | R$ 0,65 / 3,25 (a) | R$ 33,31, cerca de US$ 6,50 | não treina; guarda até 30 dias; inferência no Brasil |
| Groq `gpt-oss-20b` | US$ 0,17 / 0,36 | US$ 6,52 | não guarda por padrão, até 30 dias em investigação; retenção zero pode ser ligada; Estados Unidos |
| Groq `gpt-oss-120b` | US$ 0,33 / 0,71 | US$ 12,70 | igual ao anterior |
| Gemini 2.5 Flash-Lite, pago | US$ 0,10 / 0,40 | US$ 4,68 | não usa para melhorar produtos |
| Gemini, gratuito | zero | zero | **usa o conteúdo e pode ter revisão humana** |

(a) Preço do S5 com os 30% da versão `br-sp`. Câmbio de R$ 5,14, informado pelo próprio site.

A conta usa a fórmula e a premissa de [Custos](custos.md#custo-com-api-paga): 60 perguntas e 8 planos por estudante ao mês.

**Primeiro candidato: `S5-br-sp`,** porque mantém a inferência no Brasil. **Segundo: `gpt-oss-20b`,** que aceita JSON Schema estrito. Nenhum foi testado no projeto, e há dúvidas a resolver antes:

- a documentação da Maritaca mostra saída estruturada com o `sabia-4` e em outro formato de chamada; falta confirmar no S5 com o `response_format` que o adaptador envia;
- o modelo novo também assumiria os guardrails, escolhidos por experimento. Trocar sem medir pode liberar o que deveria ser bloqueado;
- o modelo de reserva dos guardrails seria o mesmo do principal: se o provedor cair, os dois caem juntos;
- os termos da API do Gemini exigem 18 anos ou mais, o que precisa ser comparado com o público do piloto.

### Cotas gratuitas {: #cotas-gratuitas }

Uma pergunta gasta cerca de 4.907 tokens e pelo menos três chamadas. Trinta estudantes fariam cerca de 60 perguntas por dia.

| Provedor | Cota | Perguntas por dia, no app inteiro |
| :-- | :-- | --: |
| Groq, `gpt-oss-20b` (b) | 200 mil tokens por dia e 8 mil por minuto | 40, e uma por minuto |
| OpenRouter, modelos gratuitos | 50 requisições por dia | 16 |
| OpenRouter, após US$ 10 em créditos | 1.000 requisições por dia | 333 |

(b) A tabela lida não identifica o plano; os valores coincidem com os que outras fontes atribuem ao gratuito. Confirme no console.

O custo pago é tão baixo que a cota gratuita não compensa o risco: o piloto de 30 estudantes gastaria cerca de R$ 10 por mês.

### Imagem, PDF e voz

Ficam **fora da primeira versão**. Os três dependem de modelos que não cabem em uma VM sem GPU, e enviá-los a terceiros expõe mais do que o texto. Cadastro manual de materiais e check-in por formulário continuam funcionando. A entrada deles depende da #237. A web precisa esconder esses botões, porque hoje o estudante veria um erro 503.

## Custo {: #custo }

Cenário C, por mês, com as premissas acima.

| Item | 30 estudantes | 100 estudantes |
| :-- | --: | --: |
| VM de 4 GB | US$ 24,00 | US$ 24,00 |
| LLM `S5-br-sp` | US$ 1,94 | US$ 6,48 |
| Registro de imagens (GHCR) | zero | zero |
| **Total** | **US$ 25,94** | **US$ 30,48** |

Fora da conta, por não terem sido cotados: domínio, armazenamento do backup e impostos. Defina um teto de gasto no provedor de LLM antes de abrir o acesso.

## Google: login e agenda {: #google }

| Situação do app no Google | Limite |
| :-- | :-- |
| Em teste | até 100 usuários cadastrados à mão; a autorização vence em 7 dias |
| Em teste, pedindo só nome, e-mail e perfil | sem o vencimento de 7 dias |
| Em produção, sem verificação, com escopo sensível | 100 usuários no total, por toda a vida do projeto |

Consequência: com a agenda ligada em modo de teste, cada estudante precisa reconectar toda semana.

**Proposta para o piloto:** login Google ligado e agenda desligada. O plano continua visível na web, e os compromissos são cadastrados à mão. A verificação do Google corre em paralelo. A exceção só vale se o app não pedir nenhum outro escopo, o que precisa entrar na decisão sobre o OAuth único (#227).

## Segurança e LGPD {: #seguranca-e-lgpd }

Complementa [Segurança e Privacidade](seguranca-e-privacidade.md). Sono, humor, estresse e fadiga podem ser lidos como dado de saúde, que a LGPD trata como sensível. Este estudo não é parecer jurídico.

1. **Termo novo** com provedor, finalidade, dados enviados, país e prazo de guarda. Quem já tem conta precisa aceitar de novo.
2. **Minimização.** Conferir, papel por papel, o que o prompt leva. O mascaramento atual protege a auditoria, e não o que vai ao modelo.
3. **Transferência internacional.** Provedor fora do Brasil exige um mecanismo da Resolução CD/ANPD 19/2024; o mais usado são as cláusulas-padrão. É outro motivo para começar por inferência no Brasil.
4. **Exclusão.** A conta apagada some do nosso banco na hora, mas o provedor pode guardar o texto por até 30 dias. O termo precisa dizer isso, e o backup precisa de prazo de expiração.
5. **Idade.** Definir se menores participam do piloto antes de abrir o cadastro.

## Como ficaria a configuração {: #configuracao }

Esboço. A sintaxe foi validada com `docker compose config` e `caddy validate`; nenhum servidor subiu com ele. O arquivo de produção só sobrescreve o atual:

```yaml
# compose.prod.yml: docker compose -f docker-compose.yml -f compose.prod.yml up -d --no-build --wait
services:
  proxy:
    image: caddy:2
    restart: unless-stopped
    ports: ["80:80", "443:443"]
    volumes: ["./Caddyfile:/etc/caddy/Caddyfile:ro", "caddy:/data"]
    networks:
      default:
        ipv4_address: 172.30.0.10
  api:
    image: ghcr.io/<organizacao>/studybuddy-api:${VERSAO:?}
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips 172.30.0.10
    ports: !reset []
    environment:
      CORS_ORIGINS: '["https://app.${DOMINIO:?}"]'
      OLLAMA_BASE_URL: http://ollama:11434
      CREDENCIAIS_CHAVE: ${CREDENCIAIS_CHAVE:?}
      DATABASE_URL: ${DATABASE_URL:?}
  web:
    image: ghcr.io/<organizacao>/studybuddy-web:${VERSAO:?}
    ports: !reset []
  db:
    ports: !reset []
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?}
  ollama:
    image: ollama/ollama  # fixar a versão testada
    restart: unless-stopped
    volumes: ["ollama:/root/.ollama"]
  ingestao:
    profiles: [ingestao]  # não sobe no servidor
networks:
  default:
    ipam:
      config: [{ subnet: 172.30.0.0/24 }]
volumes:
  caddy:
  ollama:
```

```text
# Caddyfile
app.exemplo.com.br {
  reverse_proxy web:3000
}
api.exemplo.com.br {
  request_body {
    max_size 11MB
  }
  reverse_proxy api:8000
}
```

- `app.` e `api.` no mesmo domínio mantêm os cookies do OAuth funcionando.
- `${VAR:?}` faz o Compose falhar se o segredo não existir, em vez de usar o padrão público.
- O `!reset` tira as portas publicadas; web, API, banco e Ollama ficam só na rede interna.
- O serviço `ingestao` não sobe no servidor. A coleta e a publicação continuam fora, e a base chega por `pg_dump`.

## Plano por fases {: #plano }

Cada fase termina em uma condição verificável. Esforço: P é até um dia, M são alguns dias, G passa de uma semana. São estimativas.

| Fase | O que fazer | Issues | Esforço | Pronto quando |
| :-- | :-- | :-- | :-: | :-- |
| 0. Decidir | recorte do piloto, público, orçamento, cenário e agenda | #232 | P | respostas às [decisões do grupo](#decisoes) registradas |
| 1. Medir o modelo | rodar o gabarito e os guardrails com dois candidatos | #236, #238 | M | relatório dentro das metas, ou cenário D escolhido |
| 2. Preparar o código | impeditivos 1 a 5, `/health` do provedor, botões de mídia escondidos, imagens no GHCR | #234, #239, #240 | M | `compose.prod.yml` sobe limpo em uma máquina vazia |
| 3. Homologar | VM, domínio, TLS, migração, base por `pg_dump`, backup e volta testados, com dados fictícios | #235, #239 | M | `make smoke` passa pelo endereço público |
| 4. Formalizar | termo novo, ADR aprovado, alerta de indisponibilidade e teto de gasto | #240, #241, #242 | P | [lista de abertura](#lista-de-abertura) completa |
| 5. Piloto | 5 a 10 estudantes por uma semana, depois até 30 | #242 | M | uma semana sem incidente grave |
| 6. Rever | imagem e voz, agenda verificada, mais capacidade | #237, #227 | G | decisão com dados reais de uso |

As fases 1 e 2 podem andar juntas. A issue #233 (hospedagem separada da web) deixa de ser necessária no cenário C.

### Lista de abertura {: #lista-de-abertura }

- [ ] Nenhum segredo de desenvolvimento em uso.
- [ ] Só as portas 80 e 443 abertas; SSH por chave e restrito.
- [ ] Limite de tentativas no login e limite por estudante no LLM.
- [ ] Guardrails do modelo remoto medidos e aprovados.
- [ ] Termo novo publicado e aceito no cadastro.
- [ ] Backup restaurado em outra máquina, com o tempo anotado.
- [ ] Volta para a versão anterior testada uma vez.
- [ ] Alerta de queda chegando a uma pessoa definida.
- [ ] Teto de gasto configurado no provedor.
- [ ] Exclusão de conta testada em produção com conta fictícia.

### Se algo der errado

| Falha | Resposta |
| :-- | :-- |
| Versão nova com defeito | subir a tag anterior; as migrações só acrescentam, então o esquema novo aceita o código antigo |
| Provedor de LLM fora | `MAESTRO_LLM=false` mantém o plano só com regras; o assistente avisa que está indisponível |
| Máquina perdida | VM nova, mesmo Compose e o último `pg_dump`; perde-se até um dia de dados |
| Segredo vazado | trocar a chave; mudar `CREDENCIAIS_CHAVE` invalida as conexões com a agenda |

## Riscos

| Risco | Chance | Impacto | O que reduz |
| :-- | :-: | :-: | :-- |
| Modelo remoto pior nos guardrails | média | alto | fase 1 antes da infraestrutura; cenário D como reserva |
| Saída estruturada incompatível | média | médio | teste de contrato com cada candidato |
| Embedding lento na vCPU | média | baixo | medir na homologação; subir para 8 GB |
| Abuso gastando crédito de LLM | média | médio | limite por estudante e teto no provedor |
| Perda da máquina única | baixa | alto | backup externo e volta ensaiada |
| Preço ou cota mudar | alta | baixo | adaptador compatível permite trocar de provedor por configuração |

## Decisões do grupo {: #decisoes }

1. **Aceitar LLM remoto em produção?** Recomendado: sim, só para texto, com ADR e termo novos.
2. **Orçamento?** Recomendado: até US$ 35 por mês. Se precisar ser zero, testar a Oracle; o LLM ainda custaria cerca de R$ 10 para 30 estudantes.
3. **Agenda do Google no piloto?** Recomendado: desligada até a verificação.
4. **Imagem e voz?** Recomendado: fora da primeira versão.
5. **Quem participa?** Recomendado: até 30 pessoas, maiores de 18 anos.
6. **Quem responde** pelo servidor, pelos segredos e pelos alertas?

## Limitações do estudo

- Nenhum serviço foi contratado nem testado. Os preços vêm das páginas públicas e podem mudar.
- O uso por estudante é uma premissa, e os tokens vêm de 62 chamadas.
- O preço do Cloud Run não pôde ser lido. Railway, Fly.io, Koyeb, Hugging Face Spaces, Netlify e Aiven, citados nas issues, não foram avaliados; nos critérios do piloto, teriam de vencer a VM única.
- A soma de memória foi feita com a aplicação parada. Falta um teste de carga.

## Fontes {: #fontes }

Consultadas em 2026-12-11.

- **Hospedagem:** [Lightsail, preços](https://aws.amazon.com/lightsail/pricing/) e [regiões](https://docs.aws.amazon.com/lightsail/latest/userguide/understanding-regions-and-availability-zones-in-amazon-lightsail.html); [Oracle Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm); [Render, gratuito](https://render.com/docs/free), [preços](https://render.com/pricing) e [regiões](https://render.com/docs/regions); [Vercel Hobby](https://vercel.com/docs/plans/hobby) e [uso justo](https://vercel.com/docs/limits/fair-use-guidelines); [Hetzner GPU](https://www.hetzner.com/dedicated-rootserver/matrix-gpu/); [GPU L4, mediana](https://getdeploying.com/gpus/nvidia-l4); [Cloud Run com GPU](https://docs.cloud.google.com/run/docs/configuring/services/gpu).
- **Banco:** [Neon, planos](https://neon.com/docs/introduction/plans), [regiões](https://neon.com/docs/introduction/regions) e [pool](https://neon.com/docs/connect/connection-pooling); [Supabase](https://supabase.com/pricing).
- **Modelos:** [Maritaca, planos](https://www.maritaca.ai/planos), [modelos](https://docs.maritaca.ai/pt/modelos), [saída estruturada](https://docs.maritaca.ai/pt/structured-outputs) e [dados](https://www.maritaca.ai/tratamento-de-dados); [Groq, limites](https://console.groq.com/docs/rate-limits), [modelos](https://console.groq.com/docs/models), [saída estruturada](https://console.groq.com/docs/structured-outputs) e [dados](https://console.groq.com/docs/your-data); [Gemini, termos](https://ai.google.dev/gemini-api/terms) e [preços](https://ai.google.dev/gemini-api/docs/pricing); [OpenRouter](https://openrouter.ai/pricing).
- **Rede e identidade:** [Cloudflare Tunnel](https://developers.cloudflare.com/tunnel) e [limites de conexão](https://developers.cloudflare.com/fundamentals/reference/connection-limits/); [Caddy, HTTPS automático](https://caddyserver.com/docs/automatic-https); [Google, público do app](https://support.google.com/cloud/answer/15549945) e [OAuth](https://developers.google.com/identity/protocols/oauth2); [GitHub Packages](https://docs.github.com/en/billing/concepts/product-billing/github-packages).
- **LGPD:** [regulamento de transferência internacional, ANPD](https://www.gov.br/anpd/pt-br/assuntos/assuntos-internacionais/international-affairs).
