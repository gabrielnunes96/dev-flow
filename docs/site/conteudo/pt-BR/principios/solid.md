---
titulo: SOLID
descricao: Os cinco princípios de desenho orientado a objetos, como o dev-flow os usa e quando eles atrapalham.
secao: Princípios
ordem: 2
tipo: principio
---
## O que é

SOLID reúne cinco princípios de desenho de código:

- **S — responsabilidade única**: uma unidade tem um motivo para mudar.
- **O — aberto/fechado**: dá para acrescentar comportamento sem reescrever o que já funciona.
- **L — substituição de Liskov**: quem implementa um contrato pode ocupar o lugar de outro sem surpresa.
- **I — segregação de interfaces**: contratos pequenos, do tamanho do que cada cliente usa.
- **D — inversão de dependência**: o domínio depende de abstrações que ele define, não de detalhes de infraestrutura.

## Por que no dev-flow

O dev-flow **não impõe SOLID** nem tem uma checagem com esse nome. Ele cobra as ideias por trás de alguns dos princípios por outros caminhos, que valem em qualquer linguagem e paradigma:

- **Decompor antes de codar** (seção 1 do método de raciocínio): um passo que decide **e** executa efeito colateral é separado — a decisão vira função pura, o efeito fica na borda. É a responsabilidade única aplicada ao fluxo de dados.
- **Contrato de cada unidade** (seção 2): pré-condição, pós-condição e invariante escritos antes de mudar o código — o que, entre outras coisas, mostra quando uma implementação deixaria de cumprir o contrato que diz cumprir.
- **Legibilidade na revisão**: o revisor aponta função fazendo duas coisas, nome que mente e duplicação que vai divergir.
- **Acoplamento e coesão no desenho**: o arquiteto compara alternativas também por esses critérios.

Isso importa mais com agentes: o modelo tende a colocar a lógica onde o arquivo já está aberto. Unidades pequenas e com contrato claro mantêm cada mudança testável e fácil de revisar — e é isso que permite **um commit por tarefa**.

## Quando não aplicar

- Quando o princípio vira abstração especulativa. Interface com uma implementação só, "para poder trocar depois", fere a [simplicidade](simplicidade.md); a inversão de dependência só se paga quando há um segundo consumidor real ou um teste que precisa do substituto.
- Em scripts pequenos, código de cola e protótipos, uma função direta é melhor que cinco classes.
- Quando o padrão do projeto é outro (funcional, procedural, por pastas de recurso): o padrão do projeto vence.

## Onde o fluxo garante

- As seções 1 e 2 do [método de raciocínio](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md): decomposição e contrato de cada unidade; a seção 8 limita a abstração ao que um requisito pede.
- O item de legibilidade do [revisor](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md), antes de cada commit.
- O [arquiteto](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/arquiteto.md), que avalia acoplamento e coesão ao comparar alternativas.
