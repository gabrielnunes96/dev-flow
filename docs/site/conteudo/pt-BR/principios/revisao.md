---
titulo: Revisão antes do commit
descricao: Um especialista que não escreveu o código confere critério a critério, simula a execução e procura bugs reais antes de gravar.
secao: Princípios
ordem: 6
tipo: principio
---
## O que é

Antes de cada commit, um revisor que **não escreveu o código** confere o diff contra os critérios de aceite da tarefa, as convenções do projeto e o checklist da stack. Ele simula a execução (caminho feliz, borda e erro), procura bugs reais — N+1, concorrência, erro engolido, contrato quebrado — e devolve achados com `arquivo:linha`.

## Por que no dev-flow

Quem escreve o código vê o que pretendia escrever, não o que escreveu. Com agentes, isso piora: o mesmo contexto que produziu o erro tende a confirmá-lo. Um especialista separado, com instruções próprias e somente leitura, quebra esse ciclo.

Revisar **antes** do commit também é mais barato que revisar no pull request: o achado volta para a mesma tarefa, o teste roda de novo e o commit já nasce corrigido. Quando o diff toca autenticação, dado pessoal, pagamento, upload, segredo ou infraestrutura, o agente de segurança revisa em paralelo.

## Quando não aplicar

- A revisão automática não substitui a revisão humana do pull request; ela a deixa mais curta e focada em decisão, não em bug óbvio.
- Achado que não procede é descartado com motivo registrado no fechamento — não se corrige por obediência.
- Em mudança puramente mecânica e gerada (arquivo sincronizado por script), revise a fonte e o gerador, não a saída.

## Onde o fluxo garante

- O passo 4 do [ciclo da tarefa](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md) dispara o revisor (e a segurança, quando cabe) antes do commit.
- O [revisor](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md) define o método: critério a critério, execução simulada, checklist da stack.
- A [suíte de comportamento](https://github.com/gabrielnunes96/dev-flow/tree/main/plugins/fluxo/evals/revisor) mede se o revisor acha bugs reais e se deixa de inventar exigência (por exemplo, migrar o projeto para uma tecnologia nova).
