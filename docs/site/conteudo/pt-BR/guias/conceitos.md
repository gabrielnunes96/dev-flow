---
titulo: Conceitos
descricao: Skill, agente, hook, script, MCP, plugin e perfil — qual peça resolve qual problema — e como cada agente escolhe o modelo.
secao: Guias
ordem: 10
tipo: guia
---
Cada peça resolve um problema diferente. Misturá-las é o que deixa a automação frágil: regra de processo no `CLAUDE.md` custa contexto em toda mensagem, proibição escrita só em texto é esquecida e procedimento mecânico deixado ao modelo varia a cada execução.

| Peça | O que é | Use para | Não use para |
| --- | --- | --- | --- |
| `CLAUDE.md` e rules | Contexto carregado sempre | Fatos do projeto: arquitetura, convenções, armadilhas | Processo passo a passo (vira skill); proibição (vira hook) |
| Skill | Procedimento carregado sob demanda | “Como fazer X”: especificar, planejar, depurar | Fatos do projeto |
| Referência | Texto que skills e agentes leem quando precisam | Método comum, sem repetir em cada skill | Procedimento |
| Script | Código determinístico chamado pela skill | O que não precisa de raciocínio: fila de tarefas, subir a aplicação, lote HTTP | Decisões |
| Agente | Contexto isolado, ferramentas restritas, devolve um resumo | Trabalho barulhento ou que deve ser independente: revisão, análise, segurança | Coisas que precisam da conversa toda |
| Hook | Executado pelo programa, não pelo modelo | O que nunca pode acontecer; contexto no início da sessão | Orientação que admite exceção |
| MCP | Conexão com sistema externo | Ler e escrever em Boards, banco, APIs internas | Processo |
| Plugin | Pacote versionado disso tudo | Reaproveitar entre projetos e com o time | — |
| Perfil | Contrato entre o processo genérico e o projeto | Comandos, rastreador, validação, proteções | Texto livre |

## Por que plugins, e não um MCP

Um MCP dá ao modelo *acesso* a sistemas. O fluxo de desenvolvimento é *conhecimento de procedimento*: como especificar, quebrar, implementar e validar. Isso é skill. Um MCP próprio só se justifica quando falta acesso a algo.

## Decisões de desenho

- **Processo genérico, projeto no perfil.** Projeto novo não exige mexer no plugin.
- **Especificação e fila como arquivo.** A fila sobrevive a compactação, troca de sessão e falta de conexão; o Boards é um espelho opcional.
- **Pontos de aprovação explícitos.** Push, merge e deploy em produção são do humano.
- **Pronto é verificável.** Critério de aceite, teste, validação, commit e registro.
- **Determinístico onde dá.** O que é mecânico é script testado.
- **Aprender é uma etapa.** O `/fluxo:aprender` leva cada correção ao lugar certo: perfil, `CLAUDE.md`, skill de stack ou plugin.

## Custo e modelos

Cada especialista declara o modelo por família. A escolha sai da [medição de acerto e custo](https://github.com/gabrielnunes96/dev-flow/blob/main/docs/demandas/modelo-e-documentacao/medicao.md) feita com a suíte de comportamento:

| Especialista | Modelo | Por quê |
| --- | --- | --- |
| `analista` | `haiku` | Leitura e levantamento: cerca de 15% do custo do opus, sem perder caso |
| `revisor`, `depurador`, `testador` | `sonnet` | Cerca de 54% do custo do opus; o testador falhou no haiku |
| `arquiteto`, `seguranca`, `validador`, `limpador`, `designer`, `analista-de-logs` | `inherit` (o modelo da sessão) | Decisão cara de desfazer, achado caro de perder, ou sem caso medido |

Vale no Claude Code; outros hosts usam o modelo que escolherem. Para mudar um especialista no seu projeto, crie `.claude/agents/<nome>.md` com o mesmo nome e peça revisão obrigatória nesse arquivo. Não use `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` para isso: é recurso de medição e rebaixaria também `seguranca` e `arquiteto`. Os detalhes estão em [hosts.md](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/hosts.md).
