# 0007. Publicar por rsync com chave restrita (rrsync) e servir com Caddy

> Situação: **aceita em 14/12/2026** · Demanda: `site-e-guias`

## Contexto
RN-9, RN-10, CA-18 e CA-19. A VM Oracle já roda outra aplicação do mantenedor; não se sabe o que ocupa 80/443 (D-4). Uma chave de deploy vazada não pode dar shell nem acesso à outra aplicação.

## Decisão
Usuário `site-deploy` sem sudo nem grupos privilegiados, com chave dedicada `restrict,command="/usr/bin/rrsync -wo /srv/dev-flow-site"`; o workflow roda `rsync -rz --no-links --delete-after --delay-updates --chmod=D755,F644` com `known_hosts` fixo vindo de segredo. O Caddy serve a pasta com os cabeçalhos de segurança: (a) sozinho se 80/443 estiverem livres; (b) como bloco no Caddy existente; (c) servida direto pelo proxy que já estiver em 443.

## Alternativas consideradas
| Opção | Prós | Contras |
| --- | --- | --- |
| rsync + rrsync (escolhida) | Menor privilégio sem shell; `--delete` atende CA-18 | Troca quase atômica, não totalmente |
| Pastas de release + symlink | Troca atômica | Exige shell ou script remoto |
| scp/tar com shell | Simples | Usuário com shell (contra CA-19) |

## Consequências
- **Positivas**: chave comprometida só escreve na pasta do site.
- **Negativas / custo**: configuração inicial da VM pelo mantenedor (`docs/site/servidor/LEIAME.md`).
- **Riscos e como monitorar**: rrsync `-wo` exige rsync ≥ 3.2.x (conferir `rsync --version`); `curl -sI` no fim do workflow confere `version.txt` e cabeçalhos.
- **Reversão**: remover a chave e o bloco do Caddy.
