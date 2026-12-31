# Limpeza no fim do fluxo — Especificação técnica

> Demanda: `limpeza-no-fim` · Base: funcional v2 · 30/12/2026 · Situação: **aprovada em 31/12/2026**

## 1. Visão da solução
As travas ficam num script testável. O especialista só interpreta e explica; a sessão principal fala com o usuário.

```text
skill (task, depurar, entregar, limpar)
  → limpador.md → limpeza.py listar | restos        (não altera nada)
  → sessão mostra as dúvidas e recebe a aprovação
  → limpeza.py aplicar [--aprovar CAMINHO ...]      (reclassifica tudo antes de apagar)
```

O fluxo passa a gravar temporários em `.claude/local/tmp/<demanda>/<tarefa>/`. O que está ali é descartável por definição. Arquivo que a ferramenta obriga a criar em outro lugar é registrado **antes** de existir.

## 2. Componentes afetados
| Componente | O que muda |
| --- | --- |
| `plugins/fluxo/scripts/limpeza.py` (novo) | Classificação, registro, remoção, pastas de IA e worktrees |
| `plugins/fluxo/agents/limpador.md` (novo) | Especialista; ferramentas `Read, Grep, Glob, Bash`; `model: inherit` até haver caso medido |
| `plugins/fluxo/skills/limpar/SKILL.md` (nova) | Uso avulso |
| `skills/task/SKILL.md` | Nova etapa entre a validação (5) e o commit (6), só com a tarefa atual |
| `skills/depurar/SKILL.md` | Mesma etapa no passo 5, antes do commit |
| `skills/entregar/SKILL.md` | Etapa "Limpeza" entre Tarefas e PR, com `servico.py derrubar` e busca de IA |
| `skills/pr/SKILL.md` | Conferência de sobras nos commits, no passo 1 |
| `agents/testador.md`, `depurador.md`, `validador.md` | Temporários na pasta padrão |
| `scripts/perfil.py`, `schema/projeto.schema.json` | Campo opcional `limpeza` |
| `referencias/hosts.md`, `medicao.md`, README, `docs/conceitos.md`, site e `catalogo.json` | Documentação do especialista, da skill e do campo |

## 3. Contratos
**Comandos** (`python -I limpeza.py ...`)

| Comando | Efeito |
| --- | --- |
| `listar [--demanda S] [--tarefa T] [--ia] [--json]` | Itens com caminho, tamanho, idade, classe e motivo |
| `registrar CAMINHO --demanda S [--tarefa T]` | Anota em `.claude/local/limpeza.jsonl`; recusa caminho que já existe, protegido ou fora do projeto |
| `aplicar [--demanda S] [--tarefa T] [--ia] [--aprovar CAMINHO ...]` | Apaga descartáveis e aprovados |
| `restos [--base BRANCH]` | Restos de depuração nas linhas novas e sobras adicionadas na branch, com `arquivo:linha` |

Saída: 0 sucesso; 1 item recusado, falha ao apagar ou resto encontrado; 2 uso inválido.

**Perfil** (opcional)

```json
"limpeza": { "descartaveis": ["test-results/**"], "manter": ["test-results/base/**"], "dias_log": 7 }
```

Os padrões são relativos à raiz e aceitam `*`, `?` e `**`. `perfil.py validar` recusa caminho absoluto, `..`, padrão que casa com tudo e `dias_log` que não seja inteiro maior que zero.

**Ordem de classificação** (a primeira que casar vence)
1. Protegido: versionado, `docs`, `.git`, `.claude/projeto.json`, configurações do host, `protecao.segredos`, `validacao.dados`, `validacao.token`, fora da raiz.
2. `limpeza.manter`: fica.
3. Descartável: pasta padrão de temporários, registro ou `limpeza.descartaveis`. Log de execução anterior (`servico.log` incluído) só depois de `dias_log`.
4. Dúvida: outro arquivo não versionado e não ignorado, ou outro item de `.claude/local/`.

Projeto sem Git: não dá para saber o que é versionado, então só a pasta padrão e o registro são descartáveis.

## 4. Dados
`limpeza.jsonl`, uma linha por registro (caminho relativo, demanda, tarefa, data). A linha sai quando o arquivo é apagado. Linha corrompida é ignorada com aviso.

## 5. Integrações externas
**Pastas de sessão de IA.** O script tem uma lista fechada de formatos conhecidos. Começa com o do Claude Code em Linux e macOS, `<temporário>/claude-<uid>/`, uma entrada por sessão. É um formato interno, que pode mudar: o que não for reconhecido é ignorado, nunca adivinhado. Cursor e Windows entram quando o formato for conferido numa instalação real.

**Worktrees.** `git worktree list --porcelain`, só os de `.claude/worktrees/`; remoção por `git worktree remove`, sem `--force`. A branch permanece.

## 6. Segurança
- O caminho é resolvido e conferido de novo na hora de apagar. Link simbólico é removido como link, sem seguir o destino.
- Pasta de IA precisa pertencer ao usuário atual e não pode ser link.
- "Em uso" combina alteração nas últimas 24 horas com, no Linux, processo cujo diretório atual ou arquivo aberto está na pasta. Em outros sistemas, vale a regra das 24 horas mais a aprovação.
- O script mostra nomes e tamanhos, nunca conteúdo. Nomes que sugerem cópia de trabalho ou segredo (`*.bak`, `*.patch`, `*env*`) são destacados antes da aprovação.
- Nada vai para a lixeira: a exclusão é definitiva, e a skill diz isso ao pedir aprovação.

## 7. Observabilidade
O resumo final traz o que saiu, o espaço liberado, o que foi recusado e por quê. Vai para o fechamento da tarefa.

## 8. Estratégia de testes
`tests/test_limpeza.py`, com projetos Git e diretórios temporários criados pelo próprio teste. Nenhum teste toca pastas reais do usuário.

| Critério | Teste |
| --- | --- |
| CA-1 a CA-3 | registrado sai; `listar` não altera a árvore; desconhecido fica como dúvida |
| CA-4, CA-5 | recusa de protegidos; link para fora preserva o destino |
| CA-6, CA-7 | relógio injetado com 6 e 8 dias; `manter` vence |
| CA-8, CA-9 | `restos` em repositório temporário |
| CA-10, CA-17 | texto e ordem das etapas nas skills, em `test_marketplace.py` |
| CA-11 | `test_perfil.py`, um caso por valor inválido, e schema de acordo com `perfil.py` |
| CA-12 a CA-15 | raiz de IA falsa: recente, em uso, atual, aprovada, protegida e inexistente |
| CA-16 | worktree sujo, com commit exclusivo e limpo |

## 9. Riscos e decisões
| # | Decisão | Alternativa | Motivo |
| --- | --- | --- | --- |
| D-1 | Pasta padrão mais registro prévio | Descobrir por nome ou data | Nome e data não provam quem criou |
| D-2 | Script apaga, especialista explica | Especialista com `rm` | A trava não depende da memória do modelo |
| D-3 | Pasta de IA sempre pede aprovação | Apagar após N dias | A maior pasta medida tem cópias de código e de ambiente |
| D-4 | Exclusão definitiva | Mover para uma quarentena | Quarentena não libera espaço |
| R-1 | O modelo esquecer a pasta padrão ou o registro | — | O arquivo cai em dúvida: sobra lixo, mas nada se perde |

## 10. Implantação e rollback
`fluxo` 0.7.0. Sem migração. Para desfazer, voltar à versão anterior do plugin; o que foi apagado não volta.

## 11. CI/CD
Sem mudança: os testes novos rodam na suíte atual.
