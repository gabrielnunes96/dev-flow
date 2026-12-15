---
titulo: Commits por tarefa
descricao: Uma tarefa, um commit, uma entrega verificável — com mensagem que explica o porquê e permissão humana antes de gravar.
secao: Princípios
ordem: 4
tipo: principio
---
## O que é

Cada tarefa do plano termina em **um commit**: pequeno, atômico (compila e passa nos testes sozinho) e com mensagem que diz o que muda e por quê, no presente. O formato vem do perfil do projeto (o padrão é `{mensagem} (#{id})`), e convenções como os Conventional Commits podem ser adotadas pelo mesmo campo.

## Por que no dev-flow

- **Revisão possível**: um diff de uma tarefa cabe na cabeça de quem revisa. Um commit com três tarefas e uma refatoração não cabe.
- **Reversão barata**: se uma tarefa quebrou algo, `git revert` desfaz só ela.
- **Rastreabilidade**: a mensagem cita o id da tarefa ou do work item; o card da tarefa cita o hash. Do requisito ao código e de volta.
- **Diagnóstico**: `git bisect` só ajuda quando cada commit é uma mudança coerente que compila.
- **Controle humano**: o agente prepara o stage e **para**. O commit só acontece com a permissão de quem é dono do repositório. Com perfil, o push é do humano; se o perfil liberar o push, o forçado e o que atinge a branch base continuam bloqueados.

## Quando não aplicar

- Correção depois do commit vira um novo commit com o mesmo id; não se reescreve histórico já publicado.
- Mudança transversal (renomear, atualizar pacote) é uma tarefa própria, com commit próprio — não carona numa tarefa funcional.
- Em spike ou prova de conceito descartável, vale commitar livremente numa branch que não será integrada.

## Onde o fluxo garante

- O passo 6 do [ciclo da tarefa](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md): `git add` só dos arquivos da tarefa, parar e pedir permissão; uma permissão não vale para a próxima.
- O [plano](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/plano/SKILL.md) corta as tarefas pela regra "uma tarefa = um commit = uma entrega verificável".
- O [guard](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/hooks/guard.py) bloqueia todo push quando o perfil deixa o push com o humano (o padrão) e, quando o libera, ainda barra o push forçado e o que atinge a branch base.
- A [skill de Git](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/stack-git/skills/git/SKILL.md) traz o método: commits atômicos, conflito resolvido com teste, histórico publicado intocável.
