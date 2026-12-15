---
titulo: Problemas comuns
descricao: Mensagens e situações frequentes no dev-flow e como resolver cada uma.
secao: Guias
ordem: 11
tipo: guia
---
## O hook diz “Projeto sem .claude/projeto.json”

Rode `/fluxo:iniciar` na raiz do projeto. Sem perfil, só a proteção de segredos no commit vale.

## O validador do perfil aponta erro

A mensagem diz o campo e os valores aceitos (por exemplo, `ci.provedor: 'jenkins' inválido`). Aviso não bloqueia; erro bloqueia o ciclo da tarefa. Compare com a [referência do perfil](../perfil.md).

## O guard bloqueou uma ação que eu queria

Ele está aplicando o perfil. Se a regra estiver errada, ajuste `protecao` em `.claude/projeto.json`. Se o bloqueio for de `git push`, faça o push você mesmo no terminal. Veja [Proteções](protecoes.md).

## A skill da stack não carregou

Confira se o plugin está instalado (`claude plugin install stack-X@dev-flow`) e se `X` está em `stacks` do perfil. Sem o plugin, o ciclo segue com as convenções do projeto e avisa no fechamento.

## A validação diz “SEM ACESSO: token não gerado (VPN?)”

O script de token não alcançou o ambiente. Conecte a VPN e peça “valida a T3 de novo”. Até lá, a tarefa fica registrada como não validada.

## Mudei o marketplace e o projeto não viu

Skills e hooks carregam no início da sessão, então abra uma sessão nova depois de atualizar:

- **Claude Code:** `claude plugin marketplace update dev-flow`.
- **Cursor com Team Marketplace:** use o Refresh.
- **Cópia no projeto:** rode de novo o `instalar_em_projeto.py`.

## Quero uma stack que não existe

Use `"outra"` em `stacks` por enquanto. Criar uma é um plugin pequeno, com uma skill de três partes: veja [como criar um plugin de stack](https://github.com/gabrielnunes96/dev-flow/blob/main/docs/novo-plugin-de-stack.md).
