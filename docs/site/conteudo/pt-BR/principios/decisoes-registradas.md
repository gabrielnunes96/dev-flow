---
titulo: Decisões registradas (ADR)
descricao: Toda decisão estrutural vira um ADR com contexto, alternativas, trade-offs e consequências — para quem chega depois.
secao: Princípios
ordem: 8
tipo: principio
---
## O que é

Um **ADR** (Architecture Decision Record) é um texto curto que registra uma decisão de arquitetura: o contexto, as alternativas consideradas (no mínimo duas), o critério, a escolha e as consequências — positivas, negativas, riscos e como reverter.

## Por que no dev-flow

Seis meses depois, ninguém lembra por que a fila não foi usada, por que o cache tem aquele tempo de vida ou por que o site não é versionado. Sem registro, a decisão é refeita (às vezes ao contrário) ou vira tabu que ninguém ousa tocar.

Com agentes, há um motivo a mais: o modelo não tem memória entre sessões. O ADR é a memória do projeto, lida pelo arquiteto antes de propor algo novo. E ele obriga a comparar alternativas de verdade, o que evita a primeira ideia virar desenho por inércia.

## Quando não aplicar

- Decisão pequena e reversível (nome de variável, formato de log local) não precisa de ADR; o commit e a revisão bastam.
- ADR não é especificação: o que o sistema faz fica na funcional e na técnica; o ADR guarda só o porquê de uma escolha estrutural.
- Decisão de produto, custo ou prazo é do responsável humano; o ADR registra, não decide.

## Onde o fluxo garante

- A skill de [arquitetura](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/arquitetura/SKILL.md) gera ADRs no [modelo do fluxo](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/templates/adr.md).
- O [arquiteto](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/arquiteto.md) compara alternativas por consistência, falhas, escala, segurança, custo e reversibilidade e devolve ADRs prontos.
- A seção 7 do [método de raciocínio](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md): opções reais, critério, escolha e motivo.
- Os ADRs do próprio dev-flow ficam em [docs/adr](https://github.com/gabrielnunes96/dev-flow/tree/main/docs/adr).
