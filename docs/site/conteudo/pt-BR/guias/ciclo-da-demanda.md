---
titulo: Ciclo de uma demanda
descricao: Da demanda em texto ao pull request, etapa por etapa — o que cada uma gera, quem participa e onde você aprova.
secao: Guias
ordem: 2
tipo: guia
---
Faça tudo de uma vez com `/fluxo:entregar` e a demanda em texto livre, ou vá etapa por etapa. Cada etapa grava um arquivo em `{docs}/{slug}/`, então o trabalho sobrevive a sessões novas.

| Etapa | Comando | O que gera | Quem participa | Você |
| --- | --- | --- | --- | --- |
| Funcional | `/fluxo:demanda` | `01-funcional.md`: regras (RN), requisitos (RF), critérios de aceite (CA) em Dado/Quando/Então, fora de escopo e dúvidas | — | Responde até 4 perguntas por rodada e aprova |
| Técnica | `/fluxo:tecnica` | `02-tecnica.md`: componentes, contratos antes e depois, dados, segurança, testes por critério, riscos, implantação; ADRs | `analista` por repositório; `arquiteto` se há decisão estrutural; `seguranca` se há superfície de ataque | Decide custo, prazo e produto; aprova |
| Plano | `/fluxo:plano` | `tarefas.json` e `03-plano.md`: uma tarefa = um commit = uma entrega verificável | Cards no Boards, se configurado | Aprova a ordem e o corte |
| Tarefas | `/fluxo:task todas` | Código, testes, um card e um commit por tarefa | `testador`, `revisor`, `seguranca`, `validador`, `depurador` | Autoriza cada commit |
| Limpeza | `/fluxo:limpar` | Temporários e logs antigos apagados, aplicação local encerrada | `limpador` | Decide sobre os itens em dúvida |
| PR | `/fluxo:pr` | `pr.md` e o pull request aberto depois do seu push | Skill do CI, para acompanhar a pipeline | Faz o push e o merge |

> [!WARNING]
> As aprovações são suas. Nada é implementado antes de funcional, técnica e plano aprovados. A aprovação fica registrada no topo de cada documento (“aprovada em dd/mm/aaaa”). Entre uma e outra, o fluxo segue sem pedir confirmação.

## Como escrever uma boa demanda

Explique o problema e para quem, não a solução. Diga o que é sucesso, o que fica de fora e qualquer restrição de prazo ou volume. Exemplo:

> Os analistas precisam exportar os chargebacks do mês em CSV para conciliar com o banco. Hoje copiam da tela. Precisa respeitar o filtro de loja e não pode passar de 50 mil linhas por arquivo.

O fluxo pergunta o que falta (colunas, formato de data, permissão) e transforma em critérios verificáveis.

## Documentos de uma demanda

```text
{docs}/{slug}/
  00-demanda.md     texto original do pedido
  01-funcional.md   regras, requisitos, critérios de aceite, fora de escopo, dúvidas
  02-tecnica.md     componentes, contratos, dados, segurança, testes, riscos, implantação
  03-plano.md       ordem, paralelismo, definição de pronto
  tarefas.json      fila (fonte da verdade): critérios, dependências, estado, commit
  cards/{id}.html   descrição final de cada tarefa
  pr.md             descrição do pull request
docs/adr/NNNN-*.md  decisões de arquitetura
```

## Próximo passo

Com o plano aprovado, cada tarefa segue o [Ciclo da tarefa](ciclo-da-tarefa.md).
