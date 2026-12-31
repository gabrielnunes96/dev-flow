---
titulo: Dia a dia
descricao: Os comandos mais usados do dev-flow e pedidos em linguagem natural que funcionam.
secao: Guias
ordem: 6
tipo: guia
---
## Comandos

| Você quer… | Comando |
| --- | --- |
| Configurar um projeto | `/fluxo:iniciar` |
| Levar uma demanda até o pull request | `/fluxo:entregar <demanda>` |
| Só a funcional, a técnica ou o plano | `/fluxo:demanda` · `/fluxo:tecnica` · `/fluxo:plano` |
| Saber onde parou | `/fluxo:status` |
| Próxima tarefa, uma específica, ou até acabar | `/fluxo:task` · `/fluxo:task T3` · `/fluxo:task todas` |
| Corrigir um bug pela causa raiz | `/fluxo:depurar <erro>` |
| Registrar uma decisão de arquitetura | `/fluxo:arquitetura adr <decisão>` |
| A fala da daily | `/fluxo:daily` |
| Limpar temporários e liberar espaço em disco | `/fluxo:limpar` |
| Descrição do pull request | `/fluxo:pr` |
| Transformar uma correção sua em regra | `/fluxo:aprender` |
| Criar, ajustar ou diagnosticar a pipeline | `/azure-pipelines:pipeline` · `/github-actions:actions` · `/gitlab-ci:gitlab` |
| Tema ou revisão de interface | `/design:design` |

A lista completa, com a descrição de cada skill e agente, está no [catálogo](../catalogo.md).

## Pedidos em linguagem natural

Você não precisa decorar comando, e pode chamar qualquer agente pelo nome. Estes pedidos funcionam:

- “Chama o arquiteto: vale usar fila ou chamada direta para notificar o estoque?” Você recebe alternativas, prós e contras e uma ADR pronta.
- “Passa o agente de segurança no diff antes de eu commitar.” Vêm achados OWASP por severidade, com arquivo e linha.
- “Monta a matriz de testes da regra de desconto da T4.” O testador cruza partições, limites e combinações.
- “A pipeline do PR quebrou, descobre por quê.” A skill do seu CI lê o log e separa problema de código de problema de configuração.
