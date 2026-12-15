---
titulo: Decisões de arquitetura
descricao: Os três modos do /fluxo:arquitetura — registrar uma decisão, mapear o sistema como ele é e revisar contra requisitos de qualidade.
secao: Guias
ordem: 5
tipo: guia
---
`/fluxo:arquitetura` tem três modos. O agente `arquiteto` só recomenda complexidade quando um requisito a exige.

| Modo | Para quê | O que gera |
| --- | --- | --- |
| `adr <decisão>` | Registrar uma decisão com alternativas e consequências | `docs/adr/NNNN-titulo.md`, de proposta a aceita |
| `mapa` | Documentar o sistema como ele é | `docs/arquitetura.md`: contexto, containers, componentes, fluxos críticos e operação |
| `revisar` | Auditar contra requisitos de qualidade | Relatório com achados por severidade; cada recomendação estrutural vira ADR ou demanda |

ADR aceita não se edita: uma nova a substitui, e as duas apontam uma para a outra. O porquê está em [Decisões registradas](../principios/decisoes-registradas.md).

## Quando usar

- Surgiu uma decisão estrutural fora de uma demanda: fila ou chamada direta, um banco ou dois.
- O sistema não tem documentação, ou a que existe não bate com o código.
- Um requisito novo de volume, latência ou disponibilidade põe o desenho à prova.

Dentro de uma demanda você não precisa chamar: a etapa técnica aciona o `arquiteto` quando há decisão estrutural.
