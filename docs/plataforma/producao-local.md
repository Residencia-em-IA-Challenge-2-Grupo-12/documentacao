# Produção Local

Como pôr o MVP no ar a partir da máquina do grupo, com um link público, sem custo. É o [cenário A](estudo-de-producao.md#cenarios) do estudo de produção.

!!! info "Estado"
    - **Decidido em 2026-12-13:** orçamento zero, até 5 pessoas, tudo rodando localmente com os modelos no Ollama. Nenhum dado de estudante sai para um provedor de IA, então o [ADR-0009](../decisoes/0009-modelos-locais-no-ollama.md) e o termo de consentimento continuam valendo.
    - **Implementado na branch `feat/prod` da `plataform`:** `compose.prod.yml`, `scripts/prod.sh`, limite de tentativas no login, recusa de segredos de desenvolvimento e backup cifrado.
    - **Testado na máquina local:** subida limpa, cadastro e login pelo proxy, limite de tentativas com IP forjado, https vindo do Funnel, backup, rotação, restauração e cópia da base científica. Nenhum túnel público foi aberto.

## Recorte do MVP {: #recorte }

| Item | Decisão |
| :-- | :-- |
| Usuários | até 5 pessoas, maiores de 18 anos, convidadas pelo grupo |
| Orçamento | zero |
| Onde roda | a máquina do grupo, com GPU e Ollama |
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

O limite fica na memória do processo: serve porque a API roda com um único worker. Ao reiniciar, a contagem zera.

## Passo a passo {: #passo-a-passo }

Na pasta da `plataform`, na branch com o `compose.prod.yml`:

1. **Ollama.** Com os modelos de `api/.env.example` baixados. No Linux, faça o Ollama escutar só na ponte do Docker (`OLLAMA_HOST=172.17.0.1:11434`), e não em `0.0.0.0`, que o expõe para a rede local.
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

- [ ] `.env.prod` preenchido, sem nenhum valor de exemplo.
- [ ] Ollama escutando só na ponte do Docker.
- [ ] `subir local` testado: cadastro, login, plano e uma pergunta ao assistente.
- [ ] Base científica copiada (`/api/health` com `indice.existe: true`).
- [ ] Backup agendado e uma restauração ensaiada.
- [ ] As 5 pessoas sabem que é um piloto, que os dados ficam na máquina do grupo e como pedir a exclusão.
- [ ] Uma pessoa responsável por manter a máquina ligada e trocar o link quando ele mudar.
