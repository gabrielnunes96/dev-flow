---
titulo: Código limpo
descricao: Nomes, funções pequenas, erros tratados e código que se lê sem o autor por perto — e por que isso pesa mais com agentes.
secao: Princípios
ordem: 3
tipo: principio
---
## O que é

Código limpo é código que outra pessoa entende e altera sem medo: **nomes** que dizem o que a coisa é, **funções** que fazem uma coisa, **erros** tratados onde dá para tratar, sem código morto nem comentário que repete o código. O critério não é estética; é o custo da próxima mudança.

## Por que no dev-flow

No dev-flow quem escreve é, muitas vezes, um agente — e quem mantém é o time. Código que só faz sentido com a conversa que o gerou é dívida: a conversa some, o código fica. O fluxo cobra parte disso de forma explícita:

- **Seguir o padrão do projeto**: o código novo copia o estilo do código mais parecido que já existe; não introduz um segundo estilo, mesmo que "mais moderno".
- **Ler antes de escrever**: antes de escolher uma API, o agente lê o código real; não inventa membros nem nomes.
- **Legibilidade na revisão**: o revisor aponta nome que mente sobre o que faz, função fazendo duas coisas e duplicação que vai divergir.
- **Regras da stack**: cada skill de stack traz seu checklist — a de Python, por exemplo, cobra tipagem, erro que não é engolido e nada de `print` de depuração.

O resto — comentário que repete o código, código morto, código comentado — é boa prática que este guia recomenda, não uma checagem automática do fluxo.

## Quando não aplicar

- Não reescreva código que funciona só para deixá-lo "mais limpo" dentro de uma tarefa que não pediu isso: o diff cresce, a revisão fica difícil e o risco sobe. Refatoração é tarefa própria, com commit próprio.
- Regras de estilo pessoais não valem mais que a convenção do projeto. Se o projeto usa nomes curtos num domínio consolidado, mantenha.

## Onde o fluxo garante

- O procedimento [projeto primeiro](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/conhecimento.md) manda seguir o padrão do projeto antes de qualquer preferência.
- O item de legibilidade e o de escopo do [revisor](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md), antes de cada commit.
- O checklist de revisão de cada stack — por exemplo, o de [Python](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/stack-python/skills/python/SKILL.md).
