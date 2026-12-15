---
titulo: Testes por critério de aceite
descricao: Cada critério de aceite tem um teste que falharia se o critério quebrasse.
secao: Princípios
ordem: 5
tipo: principio
---
## O que é

A funcional termina em **critérios de aceite verificáveis** ("dado…, quando…, então…"). Cada um precisa de pelo menos um teste que **falharia se o critério quebrasse**. Cobertura de linhas é consequência, não meta.

## Por que no dev-flow

Um agente consegue escrever muitos testes que passam sem provar nada: testes que conferem o mock, que repetem a implementação ou que nunca falharam. Amarrar o teste ao critério muda a pergunta de "tem teste?" para "**este comportamento pedido está protegido?**".

O método de raciocínio completa: o teste cobre o caminho feliz, as bordas que se aplicam (vazio, limite, duplicado, concorrência, fuso, arredondamento) e pelo menos um erro. E o teste precisa ter falhado alguma vez — invertendo a condição, mentalmente ou de fato —, senão não prova nada.

## Quando não aplicar

- Nem todo critério se prova com teste unitário: layout, acessibilidade e integração com o ambiente pedem verificação no navegador ou validação no ambiente, registradas no card.
- Teste que duplica o que o compilador ou o tipo já garantem é ruído.
- Critério de regra combinatória (muitas entradas, estados, cálculo) merece matriz de testes, não um caso só — aí entra o testador.

## Onde o fluxo garante

- A [técnica](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/tecnica/SKILL.md) traz a estratégia de testes por critério de aceite.
- O passo 3 do [ciclo da tarefa](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md): cada critério com pelo menos um teste, suíte verde antes de seguir.
- O [testador](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/testador.md) monta a matriz (partição, limites, decisão, estados, propriedades) quando a regra é combinatória.
- A seção 9 do [método de raciocínio](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md): verificar antes de dizer pronto.
