# Produção Local

Como pôr o MVP no ar a partir da máquina do grupo, com um link público, sem custo. É o [cenário A](estudo-de-producao.md#cenarios) do estudo de produção.

!!! info "Estado"
    - **Decidido em 2026-12-13:** orçamento zero, até 5 pessoas, tudo rodando localmente com os modelos no Ollama. Nenhum dado de estudante sai para um provedor de IA, então o [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md) e o termo de consentimento continuam valendo.
    - **Implementado na branch `feat/prod` da `plataform`:** `compose.prod.yml`, `scripts/prod.sh`, limite de tentativas no login, recusa de segredos de desenvolvimento, cadastro por convite, cota e fila do LLM e backup cifrado.
    - **Testado na máquina local:** subida limpa, cadastro e login pelo proxy, limite de tentativas com IP forjado, convite, cota do LLM e limite de upload atrás do `/api`, https vindo do Funnel, backup, rotação, restauração e cópia da base científica. Nenhum túnel público foi aberto.

## Recorte do MVP {: #recorte }

| Item | Decisão |
| :-- | :-- |
| Usuários | até 5 pessoas, maiores de 18 anos, convidadas pelo grupo |
| Orçamento | zero |
| Onde roda | um Mac Apple Silicon da residência, com o Ollama usando a GPU pelo Metal ([por quê](#host-mac)) |
| Uso do LLM | até 2 pedidos simultâneos e 40 por hora por pessoa; até 4 simultâneos no total |
| Modelos | os mesmos de hoje, todos locais. A API do Gemini foi descartada: só cobriria os papéis de texto e, no plano gratuito, o Google usa o conteúdo enviado |
| Endereço | sem domínio próprio: [Tailscale Funnel](#funnel), com endereço fixo `*.ts.net`, ou túnel rápido da Cloudflare (`*.trycloudflare.com`), que muda a cada reinício |
| Login | e-mail e senha. Login Google e agenda só com endereço fixo (Funnel ou túnel com domínio), porque o Google exige um endereço de retorno estável |
| Disponibilidade | enquanto a máquina, a energia e a internet estiverem ligadas |

As issues #233 a #237 (hospedagem gratuita e modelos remotos) deixam de ser necessárias neste recorte.

## Como funciona {: #arquitetura }

```text
navegador → Cloudflare (https) → cloudflared ────┐
navegador → Tailscale Funnel (https) → tailscale ┴→ Caddy :80 ─┬─ /api/* → API :8000 (sem o prefixo)
                                                    └─ /*     → web :3000
                                         API → Ollama no host, Postgres na rede interna
```

- **Um endereço só.** A web chama a API em `/api`, na mesma origem. Os cookies do OAuth funcionam sem domínio próprio e a mesma imagem da web serve para qualquer endereço de túnel.
- **Nenhuma porta aberta.** O túnel sai da máquina. Só o Caddy escuta, em `127.0.0.1:8080`, para teste local.
- **Projeto separado.** A produção roda como `studybuddy-prod`, com containers e volume do banco próprios. O ambiente de desenvolvimento (`make up`) continua intacto, e os dois podem rodar juntos, dividindo o Ollama.

## O que mudou no código {: #mudancas }

| Impeditivo do estudo | Correção |
| :-- | :-- |
| 1. Credenciais públicas | `AMBIENTE=producao` faz a API recusar iniciar com a chave ou as senhas de desenvolvimento, com `AUTH_OBRIGATORIA=false`, `DEBUG=true`, o token único da agenda ou LLM remoto. As senhas vêm do `.env.prod`, e `prod.sh senhas` aplica `ALTER ROLE` nos dois papéis |
| 2. Endereços fixos de desenvolvimento | `compose.prod.yml` substitui CORS, `FRONTEND_URL`, `DATABASE_URL` e a URL da API na web, e ignora o `.env` de desenvolvimento |
| 3. API ignora o proxy | Uvicorn com `--root-path /api` e `--proxy-headers`, confiando só no IP fixo do Caddy. O Caddy aceita `Cf-Connecting-Ip` só do cloudflared e **substitui** o `X-Forwarded-For`, então o cliente não forja o próprio IP. Os cookies do OAuth levam o prefixo `/api` no caminho |
| 4. Login sem limite | por IP, 10 tentativas a cada 5 min; por conta, 5 falhas a cada 15 min; cadastro, 5 por hora por IP. Acima disso, `429` com `Retry-After`. Vale para `/conta` e `/api/v1/auth` |
| 7. Sem backup | `prod.sh backup`: `pg_dump` cifrado com AES-256 (gpg), rotação dos mais novos e `prod.sh restaurar` num banco separado |

Os impeditivos 5 e 6 só valiam para LLM remoto.

Além dos impeditivos, três controles para um link público com uma GPU só:

| Controle | Como funciona |
| :-- | :-- |
| Cadastro só por convite | `CADASTRO_CONVITES` lista os e-mails, ou domínios inteiros (`@exemplo.com`), que podem criar conta. Vale para o cadastro por senha (`/conta` e `/api/v1/auth`) e para o login Google, que também cria conta. Quem não está na lista recebe `403`. Em produção a lista é obrigatória: o link pode vazar sem que um estranho use a GPU do grupo |
| Cota de LLM por pessoa | 40 pedidos por hora por estudante (`LLM_LIMITE_POR_HORA`) nas rotas que chamam modelo: assistente, plano e recálculo, extração de material, check-in por voz e transcrição. Acima disso, `429` com `Retry-After` |
| Até 2 simultâneos por pessoa e fila | cada estudante tem no máximo 2 pedidos ao LLM em andamento (`LLM_CONCORRENCIA_POR_ESTUDANTE`), e o app inteiro, 4 (`LLM_CONCORRENCIA`). O pedido que não acha vaga espera até 20 s; depois recebe `429`, que a web já mostra como "ocupado, tente de novo em instantes" |

A fila evita que vários pedidos juntos dividam a GPU, fiquem todos lentos e passem dos 125 s do túnel. O teto por pessoa impede que uma aba esquecida ou um script com o token de alguém ocupe todas as vagas.

Os limites ficam na memória do processo: serve porque a API roda com um único worker. Ao reiniciar, as contagens zeram.

**Correção no caminho das rotas.** Com o `--root-path /api`, o Uvicorn põe o prefixo no caminho da requisição. As regras que comparam caminhos (limite de upload, bloqueio por consentimento LGPD pendente e sessão da jornada) passavam a não reconhecer `/api/multimodal/...` e deixavam de valer atrás do proxy. Agora elas usam o caminho sem o prefixo. Há testes simulando o proxy.

## Por que um Mac da residência {: #host-mac }

- **A GPU já está lá.** No Apple Silicon a memória é unificada: os modelos do projeto (até `llama3.1:8b`, com `bge-m3` e os de 4B) cabem juntos na memória que a GPU usa. Um PC equivalente precisaria de uma placa de vídeo com pelo menos 12 GB.
- **Custo zero.** A máquina é da residência. Nenhum provedor de nuvem, nenhum LLM pago, nenhum dado de estudante saindo para terceiros, e o ADR-0009 continua valendo.
- **Já medido.** O projeto foi desenvolvido e medido em Mac: uma pergunta leva cerca de 42 s no M4. Os modelos foram escolhidos por experimento nesse hardware.
- **Silencioso e econômico.** Pode ficar ligado o dia todo com baixo consumo, o que um túnel exige.
- **Docker Desktop.** O `host.docker.internal` chega no Ollama do Mac sem mudar o `OLLAMA_HOST`, e o Ollama continua escutando só em `127.0.0.1`.

**Por que o limite de 2 por pessoa torna isso viável.** A GPU atende bem poucos pedidos ao mesmo tempo. Com 5 pessoas e 2 pedidos por pessoa, a fila geral de 4 mantém o tempo de resposta perto do medido. O pior caso é esperar até 20 s por vaga e tentar de novo, em vez de todos ficarem lentos juntos. Para uma versão limitada, de piloto, é suficiente. Para mais gente, o caminho é o [cenário C ou D](estudo-de-producao.md#cenarios).

**Cuidados no Mac.**

- Desligar o repouso: `sudo pmset -a sleep 0 disksleep 0` (ou **Ajustes > Bateria/Energia > Evitar repouso automático**), e ligar **Iniciar automaticamente após falta de energia**.
- Abrir o Docker Desktop e o Ollama no login do usuário.
- `brew install gnupg` para o backup. O `scripts/prod.sh` funciona com o `bash` 3.2 do macOS.
- Combinar com a residência quem pode reiniciar a máquina e onde ela fica.

## Passo a passo {: #passo-a-passo }

Na pasta da `plataform`, na branch com o `compose.prod.yml`:

1. **Ollama.** Com os modelos de `api/.env.example` baixados. No Mac, nada a ajustar. No Linux, faça o Ollama escutar só na ponte do Docker (`OLLAMA_HOST=172.17.0.1:11434`), e não em `0.0.0.0`, que o expõe para a rede local.
2. **Segredos.** `cp .env.prod.example .env.prod` e preencha. Gere cada valor com `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`. Guarde a `BACKUP_SENHA` fora da máquina: sem ela, nenhum backup abre.
3. **Testar localmente.** `scripts/prod.sh subir local` sobe o banco, aplica as migrações e as senhas, e sobe a API, a web e o Caddy. Abra `http://127.0.0.1:8080`.
4. **Base científica.** Com o banco de desenvolvimento ligado (`make db`), `scripts/prod.sh copiar-base` copia só o schema `rag`. Contas e dados de dev não vão junto.
5. **Abrir o link.** `scripts/prod.sh subir rapido`, ou `make prod-subir`. O endereço aparece no fim e em `make prod-url`.
6. **Backup diário.** Agende no `crontab -e`:

    ```text
    0 3 * * * cd /caminho/da/plataform && scripts/prod.sh backup >> /tmp/studybuddy-backup.log 2>&1
    ```

    Use em `BACKUP_DIR` uma pasta sincronizada com outra máquina. Um backup na mesma máquina não protege contra a perda dela.
7. **Ensaiar a volta uma vez.** `scripts/prod.sh restaurar ARQUIVO` restaura num banco à parte (`studybuddy_restaurado`) e mostra o tempo e o número de contas.

Outros comandos: `scripts/prod.sh status`, `logs [serviço]` e `descer`.

## Tailscale Funnel {: #funnel }

Dá um endereço fixo e gratuito, `https://studybuddy.<sua-tailnet>.ts.net`, sem domínio próprio. O plano Personal do Tailscale é gratuito para uso não comercial. Roda como um container do Compose (`tailscale/tailscale`), sem instalar nada na máquina.

1. Criar uma conta no Tailscale.
2. Em **Access controls**, liberar o Funnel na política da tailnet: o atributo `funnel` em `nodeAttrs`. Sem ele, o container entra na tailnet, mas o site só abre para quem está nela.
3. Em **Settings > Keys**, gerar uma chave de autenticação e pôr em `TS_AUTHKEY` no `.env.prod`. `TS_HOSTNAME` define o começo do endereço (padrão `studybuddy`).
4. `scripts/prod.sh subir funnel` (ou `make prod-subir-funnel`). O endereço aparece no fim e em `make prod-url`.
5. Copiar o endereço para `URL_PUBLICA` e rodar `subir funnel` de novo, para a API aceitar o endereço nos redirects.

A identidade do nó fica no volume `tailscale-estado`. Por isso o endereço não muda ao reiniciar.

Diferenças em relação à Cloudflare:

- **IP do visitante.** Não confirmamos se o Funnel substitui um `X-Forwarded-For` forjado, então o Caddy não confia nele para o IP. Pelo Funnel, as 5 pessoas aparecem com o mesmo IP e dividem o limite de 10 tentativas de login a cada 5 minutos. O limite de 5 falhas por conta continua individual.
- **https.** O Caddy avisa a API que o acesso foi por https só quando o pedido vem do IP fixo do container do Funnel. Testado com um container nesse IP e com outro tentando forjar o cabeçalho.
- **Banda.** O Tailscale limita a banda do Funnel e não divulga quanto.

O container do Funnel não foi testado com uma conta real: falta a chave.

## Túnel fixo da Cloudflare {: #tunel-fixo }

Exige um domínio próprio, que custa. Só faz sentido se o Funnel não servir.

1. Ter um domínio na conta Cloudflare.
2. No painel Zero Trust, criar um túnel, copiar o token para `TUNNEL_TOKEN` e apontar o hostname público para `http://caddy:80`.
3. Preencher `URL_PUBLICA` e os redirects do Google, com o prefixo `/api`. Por exemplo, `https://studybuddy.exemplo.com/api/conta/google/callback`.
4. Rodar `scripts/prod.sh subir fixo`.

## Limites conhecidos {: #limites }

- A Cloudflare corta respostas que passam de 125 s. Uma pergunta leva cerca de 42 s, mas a leitura de um PDF grande, ou várias pessoas ao mesmo tempo dividindo a GPU, pode passar disso.
- O Funnel e o túnel rápido não têm garantia de disponibilidade. O túnel rápido serve para teste, e o endereço dele muda a cada reinício e precisa ser reenviado às pessoas.
- Ninguém é avisado se a máquina cair. Com 5 pessoas convidadas, o combinado é avisar no grupo.

## Lista de abertura {: #lista-de-abertura }

- [ ] `.env.prod` preenchido, sem nenhum valor de exemplo, com os 5 e-mails em `CADASTRO_CONVITES`.
- [ ] Repouso do Mac desligado e religamento automático após falta de energia.
- [ ] Ollama escutando só na ponte do Docker.
- [ ] `subir local` testado: cadastro, login, plano e uma pergunta ao assistente.
- [ ] Base científica copiada (`/api/health` com `indice.existe: true`).
- [ ] Backup agendado e uma restauração ensaiada.
- [ ] As 5 pessoas sabem que é um piloto, que os dados ficam na máquina do grupo e como pedir a exclusão.
- [ ] Uma pessoa responsável por manter a máquina ligada e trocar o link quando ele mudar.
