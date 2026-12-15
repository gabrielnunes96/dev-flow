# Servidor do site de documentação

Como preparar o servidor e o GitHub para o workflow [`publicar.yml`](../../../.github/workflows/publicar.yml) colocar o site no ar. É feito uma vez, à mão, por quem administra o servidor. Desenho e motivos: [ADR 0007](../../adr/0007-publicar-rsync-rrsync-caddy.md).

```text
push em main → GitHub Actions gera o site → rsync por SSH (chave que só escreve na pasta) → /srv/dev-flow-site → Caddy (HTTPS)
```

> Este repositório é público. IP, nome interno do servidor, usuário de administração e chaves **não** entram aqui, nem em issue, nem em log. Ainda assim, quem conhece o domínio descobre o IP por DNS: o que protege o servidor é o firewall e o SSH só por chave, não o segredo do endereço.

Os comandos valem para Ubuntu e Debian e usam `sudo` com o seu usuário de administração. Mantenha uma segunda sessão SSH aberta enquanto mexe no `sshd`.

## 1. Conferir o que já existe

```bash
rsync --version | head -1        # 3.2.4 ou mais novo
grep -c munge "$(command -v rrsync)"   # maior que zero; o rrsync vem com o pacote rsync e precisa do python3
df -h /srv                       # espaço livre na partição
sudo ss -ltnp '( sport = :80 or sport = :443 )'
getent hosts devflow-docs.duckdns.org
```

- O domínio precisa apontar para o IP público do servidor. No DuckDNS isso é feito no painel; se o IP mudar, atualize lá.
- O que ocupa 80 e 443 decide o passo 4.

## 2. Usuário e pasta

```bash
sudo useradd --system --create-home --home-dir /var/lib/site-deploy --shell /bin/sh site-deploy
sudo usermod -p '*' site-deploy     # sem senha válida, mas ainda aceita chave
sudo install -d -o site-deploy -g site-deploy -m 755 /srv/dev-flow-site
id site-deploy                   # só o próprio grupo: nada de sudo, docker ou adm
```

O shell é `/bin/sh` porque o `sshd` executa o comando forçado através dele; ninguém chega a um shell interativo.

Risco aceito: não há limite de disco para essa pasta. Se `/srv` divide a partição com outra aplicação, uma chave vazada poderia enchê-la; para eliminar o risco, monte em `/srv/dev-flow-site` um volume pequeno só do site.

## 3. Chave que só escreve na pasta

Na **sua máquina**, crie uma chave só para isto, sem senha (quem a usa é o workflow):

```bash
d=$(mktemp -d)                   # fora de qualquer repositório, para a chave nunca ir parar num commit
ssh-keygen -t ed25519 -N "" -C "deploy do site dev-flow" -f "$d/site-deploy"
cat "$d/site-deploy.pub"
```

Use o mesmo terminal até o fim do passo 6: os comandos seguintes usam `$d`.

No **servidor**, grave a chave pública num arquivo do root, fora do alcance do `site-deploy`:

```bash
sudo install -d -m 755 /etc/ssh/authorized_keys.d
echo 'restrict,command="/usr/bin/rrsync -wo -munge /srv/dev-flow-site" <conteúdo de site-deploy.pub>' \
  | sudo tee /etc/ssh/authorized_keys.d/site-deploy
sudo chmod 644 /etc/ssh/authorized_keys.d/site-deploy
```

O `-wo` impede ler e o `-munge` inutiliza links simbólicos. Sem o `-munge`, quem roubasse a chave publicaria um link para fora da pasta, e o Caddy serviria o arquivo apontado, inclusive os de outros sites.

Crie `/etc/ssh/sshd_config.d/60-site-deploy.conf`:

```text
Match User site-deploy
    AuthorizedKeysFile /etc/ssh/authorized_keys.d/site-deploy
    AuthenticationMethods publickey
    PermitTTY no
    AllowTcpForwarding no
    AllowAgentForwarding no
    AllowStreamLocalForwarding no
    X11Forwarding no
    PermitTunnel no
Match all
```

Confira e recarregue:

```bash
sudo sshd -t && sudo systemctl reload ssh
```

Para o servidor inteiro, veja `sudo sshd -T | grep -Ei '^(passwordauthentication|kbdinteractiveauthentication|permitrootlogin)'`. O recomendado é `no` nos três. Antes de mudar algum, confirme que **você** entra por chave e que nada mais no servidor depende de senha ou de root por SSH; a mudança vai em outro arquivo de `/etc/ssh/sshd_config.d/`, com `sudo sshd -t` antes de recarregar.

## 4. Caddy

O bloco pronto está em [`Caddyfile`](Caddyfile).

**a) 80 e 443 livres.** Instale o Caddy pelo pacote oficial, copie o bloco para `/etc/caddy/Caddyfile` e recarregue com `sudo systemctl reload caddy`.

**b) Já existe um Caddy em contêiner** (a variante escolhida na ADR 0007). O site vira mais um bloco nele, sem mexer nos outros:

1. Guarde uma cópia do Caddyfile e do arquivo do compose, e confirme que `/data` do Caddy está num volume. É onde ficam os certificados de **todos** os sites; sem volume, recriar o contêiner os apaga:

   ```bash
   cp Caddyfile Caddyfile.antes && cp compose.yaml compose.yaml.antes
   docker inspect -f '{{range .Mounts}}{{.Destination}} {{end}}' <contêiner>   # tem de listar /data
   ```

2. Acrescente o bloco ao Caddyfile existente.
3. No `compose` desse Caddy, monte a pasta só para leitura:

   ```yaml
   volumes:
     - /srv/dev-flow-site:/srv/dev-flow-site:ro
   ```

4. Valide **antes** de aplicar, para não derrubar o que já roda. Troque `<caddy>` pelo nome do serviço no compose, e confira no `config` que não há outra mudança pendente:

   ```bash
   docker compose config
   docker compose run --rm --no-deps <caddy> caddy validate --config /etc/caddy/Caddyfile
   ```

5. Recrie só esse contêiner, necessário por causa da pasta nova. Os sites atendidos por ele ficam alguns segundos fora do ar:

   ```bash
   docker compose up -d --no-deps --force-recreate <caddy>
   docker compose logs --tail 30 <caddy>
   ```

6. Abra a outra aplicação e confirme que ela responde. Se algo quebrou, volte: restaure as duas cópias e rode o comando do item 5 de novo.

**c) Outro proxy em 443** (nginx, Traefik). Sirva `/srv/dev-flow-site` por ele e repita os cabeçalhos do bloco. O último passo do workflow confere os principais.

O certificado HTTPS é emitido sozinho no primeiro acesso, desde que o domínio aponte para o servidor e 80 e 443 estejam abertas no firewall do sistema **e** na rede da nuvem.

## 5. GitHub

Em *Settings → Environments*, crie `producao`:

- *Deployment branches and tags*: somente `main`.
- *Required reviewers*: opcional; ligado, cada publicação espera o seu “ok”.

Nesse environment (não nos segredos do repositório), cadastre:

| Segredo | Valor |
| --- | --- |
| `DEPLOY_HOST` | o IP do servidor: o log mascara exatamente este valor, e com um nome aqui o `ssh` ainda poderia mostrar o IP |
| `DEPLOY_USER` | `site-deploy` |
| `DEPLOY_KEY` | conteúdo de `$d/site-deploy` (a chave privada) |
| `DEPLOY_KNOWN_HOSTS` | a linha de host do servidor, montada como abaixo |

A linha do `known_hosts` sai do **próprio servidor**, pela sessão em que você já confia, e não de um `ssh-keyscan` pela internet:

```bash
awk '{print "<mesmo valor de DEPLOY_HOST>", $1, $2}' /etc/ssh/ssh_host_ed25519_key.pub
```

Se o SSH não estiver na porta 22, a publicação precisa de ajuste no workflow.

O limite a `main` é essencial: sem ele, um workflow alterado em outra branch alcançaria a chave. Recomendado também, em *Settings* do repositório: proteger `main` exigindo o workflow `CI`, pedir aprovação para rodar workflows de quem é de fora e, se houver mais gente com escrita, um `CODEOWNERS` para `.github/workflows/`.

## 6. Publicar e conferir

Rode *Actions → Publicar o site → Run workflow* em `main`. Depois:

```bash
curl -sI https://devflow-docs.duckdns.org/pt-BR/index.html   # 200 e os cabeçalhos de segurança
curl -s https://devflow-docs.duckdns.org/version.txt         # o commit publicado
```

Com a chave ainda na sua máquina, confirme que ela só serve para isso. O primeiro comando é o controle e tem de funcionar; os outros têm de ser recusados:

```bash
s="ssh -i $d/site-deploy -o IdentitiesOnly=yes"; alvo=site-deploy@<servidor>
echo ok > "$d/teste.txt"; ln -s /etc/hostname "$d/link.txt"

rsync -e "$s" "$d/teste.txt" "$alvo:./"            # controle: envia
$s "$alvo"                                         # sem shell
$s "$alvo" 'cat /etc/passwd'                       # sem comando
$s -W localhost:80 "$alvo"                         # sem túnel
rsync -r -e "$s" "$alvo:./" "$d/copia"             # sem leitura
rsync -e "$s" "$d/teste.txt" "$alvo:../"           # sem sair da pasta
rsync -l -e "$s" "$d/link.txt" "$alvo:./"          # o link é aceito, mas inutilizado:
curl -sI https://devflow-docs.duckdns.org/link.txt | head -1   # 404
```

A próxima publicação apaga esses arquivos de teste. Por fim, apague a chave da sua máquina com `rm -rf "$d"`: a única cópia fica no segredo do GitHub.

## Voltar atrás

- **Versão anterior do site**: reverta o commit em `main`; a publicação roda de novo.
- **Cortar o acesso do deploy**: apague `/etc/ssh/authorized_keys.d/site-deploy`.
- **Tirar o site do ar**: remova o bloco do Caddyfile e aplique (variante b: itens 4 e 5 do passo 4).

## Trocar a chave

Repita o passo 3 com uma chave nova, atualize `DEPLOY_KEY` e apague a antiga. Se o servidor for recriado, atualize também `DEPLOY_KNOWN_HOSTS`.
