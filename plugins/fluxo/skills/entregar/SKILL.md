---
name: entregar
description: Conduz uma demanda de ponta a ponta — funcional, técnica, plano, todas as tarefas, PR e pipeline — parando nos pontos de aprovação do usuário. Use quando o usuário passar uma demanda e pedir para "fazer tudo", "levar até o PR" ou automatizar o fluxo inteiro.
argument-hint: "[descrição da demanda ou slug existente]"
---

# Demanda de ponta a ponta

Esta skill só orquestra: cada etapa é a skill correspondente, com as aprovações dela. Retoma de onde parou olhando os arquivos em `{docs}/{slug}/`.

| Etapa | Pronto quando | Skill |
| --- | --- | --- |
| 1. Funcional | `01-funcional.md` aprovada | `fluxo:demanda` |
| 2. Técnica | `02-tecnica.md` aprovada | `fluxo:tecnica` |
| 3. Plano | `tarefas.json` válido e `03-plano.md` aprovado | `fluxo:plano` |
| 4. Tarefas | `plano.py proxima` diz "fila concluída" | `fluxo:task todas` |
| 5. Limpeza | `limpeza.py listar --demanda {slug}` sem descartáveis, dúvidas respondidas e aplicação local encerrada | `python -I ../../scripts/servico.py derrubar` (se houver `servico`) e `fluxo:limpar {slug}` |
| 6. PR | `pr.md` pronto (e PR aberto, se o usuário fizer o push) | `fluxo:pr` |
| 7. Pipeline | pipeline verde ou falhas diagnosticadas | skill do `ci.provedor`: `azure-pipelines:pipeline`, `github-actions:actions` ou `gitlab-ci:gitlab` |

## Regras
- Descobrir a etapa atual pelos arquivos (aprovação no topo, estados em tarefas.json) e começar dali. Dizer ao usuário em uma linha onde está.
- **Aprovações são do usuário**: não aprovar funcional/técnica/plano por ele, nem "assumir aprovado" para ganhar tempo. Entre uma aprovação e outra, seguir sem pedir confirmação.
- Enquanto espera uma aprovação, nada de implementar à frente.
- A limpeza não trava a entrega: item em dúvida sem resposta fica no disco e entra no fechamento. Resto de depuração no diff, sim, sai antes do PR.
- Push, merge e deploy em produção são do usuário.
- Ao terminar cada etapa, uma linha de status: etapa, artefato, próximo passo.
- No fim: sugerir a skill `aprender` para registrar o que esta demanda ensinou.
