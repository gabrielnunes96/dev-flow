---
titulo: Simplicidade (sem overengineering)
descricao: Por que o dev-flow escreve o menor código que atende os critérios de aceite e recusa abstração "para o futuro".
secao: Princípios
ordem: 1
tipo: principio
---
## O que é

Simplicidade é entregar **o menor código que atende os critérios de aceite**, no padrão que o projeto já usa. É o que os princípios YAGNI ("você não vai precisar disso") e KISS defendem: complexidade só entra quando um requisito escrito pede, **hoje**.

O teste rápido do fluxo: *se eu apagar isto, qual critério de aceite falha?* Se a resposta é "nenhum", não crie.

## Por que no dev-flow

Agentes de IA escrevem código rápido — inclusive código que ninguém pediu. Uma interface com uma única implementação, uma fábrica, um "motor" configurável ou uma camada que só repassa chamadas parecem organização, mas custam em toda leitura, teste e mudança futura. Com agentes, esse custo cresce sem que ninguém perceba, porque a abstração chega pronta e bem nomeada.

Por isso o método de raciocínio do fluxo lista o que **não** fazer sem requisito: abstração especulativa, camada nova, configuração no lugar de código, infraestrutura antecipada (fila, cache, microsserviço), dependência nova para o que dez linhas resolvem e tratamento de caso impossível. Duplicação pequena e óbvia é preferível a uma abstração errada: código simples é fácil de generalizar depois; abstração errada é cara de desfazer.

## Quando não aplicar

- Quando o requisito existe: a funcional pede três formatos de exportação, ou uma ADR decidiu por fila porque há volume medido. Aí a complexidade é a solução, não o excesso.
- Simplicidade não é atalho. Validação na fronteira, tratamento de erro real, testes, segurança e as regras da stack continuam obrigatórios — "simples" é pouca coisa, bem feita.
- Na terceira repetição de um mesmo trecho, extrair passa a ser o simples.

## Onde o fluxo garante

- A seção 8 do [método de raciocínio](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md) define a regra e a lista do que não fazer.
- O [ciclo da tarefa](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md) manda implementar só os critérios da tarefa e cita o método no passo de implementação.
- O [revisor](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md) aponta overengineering como achado antes do commit.
- O [arquiteto](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/arquiteto.md) prefere a opção mais simples e reversível que atende os critérios.
