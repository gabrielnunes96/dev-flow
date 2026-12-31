---
name: limpar
description: Limpa o que o trabalho deixou para trás — logs e relatórios de teste, arquivos temporários, mocks avulsos, restos de depuração, pastas de sessão de ferramentas de IA e worktrees de agentes. Apaga sozinha só o que o fluxo criou; o resto lista e pergunta. Use quando o usuário pedir para limpar o projeto, apagar logs ou arquivos temporários, "liberar espaço em disco", ou no fim de uma tarefa ou demanda.
argument-hint: "[demanda] [tarefa]"
---

# Limpeza

Argumento: `$ARGUMENTS` — vazio = o projeto todo e os arquivos de IA; uma demanda (slug) e uma tarefa limitam o alcance.

**Scripts**: `../../scripts/` a partir do diretório desta skill (`S`), sempre `python -I`. Quem apaga é `limpeza.py`, que tem as travas: nada de `rm` ou `git clean`.

## Onde o fluxo grava temporários
- Script, dado, log, captura de tela ou mock avulso vai em `.claude/local/tmp/<demanda>/<tarefa>/`. O que está ali é descartável por definição: nunca guarde ali algo que precise durar.
- A ferramenta obriga a gravar em outro lugar → antes de criar, `python -I S/limpeza.py registrar <caminho> --demanda <slug> --tarefa <id>`.

## 1. Conferir se é hora
- Teste falhando, validação pendente ou bug aberto → não limpar: os logs são evidência.

## 2. Levantar
- Uma tarefa: `python -I S/limpeza.py listar --demanda <slug> --tarefa <id>` e `python -I S/limpeza.py restos`, direto na sessão.
- Demanda inteira ou uso avulso: disparar o especialista `../../agents/limpador.md` com o caminho `S`, a demanda (se houver), `--ia` e a pasta temporária desta sessão em `--sessao-atual`, quando o host informar uma. Como disparar: `../../referencias/hosts.md`.

## 3. Corrigir o código
- Resto de depuração e mock versionado sem uso saem por edição normal, com os testes rodando de novo. Só o que esta demanda criou; o que já existia, apontar.

## 4. Aplicar
- Descartáveis: `python -I S/limpeza.py aplicar` com o mesmo alcance do levantamento, sem perguntar.
- Em dúvida: mostrar caminho, tamanho, última alteração, o que parece ser e a recomendação, e dizer que **a exclusão é definitiva**. Só o que o usuário aprovar vira `--aprovar <caminho>`, um por item. Resposta genérica ("pode limpar") depois de ver a lista vale para os itens recomendados para apagar, menos os que o script mandou conferir antes; esses, perguntar pelo nome.
- Sem resposta → o item fica.
- Item recusado pelo script → dizer o motivo. Não contornar.

## 5. Fechar
- O que saiu, o espaço liberado, o que ficou em dúvida e os restos corrigidos.
- Histórico, memória e configuração das ferramentas de IA ficam sempre. Se o usuário quiser reduzir o histórico, a retenção se ajusta na própria ferramenta (Claude Code: `cleanupPeriodDays` nas configurações).
