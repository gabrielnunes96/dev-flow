## Limpeza no fim do fluxo

Cada demanda passa a terminar com uma etapa de limpeza, feita pelo especialista `limpador`, pela skill `/fluxo:limpar` e pelo script `limpeza.py`. O script apaga sozinho só o que o fluxo criou; o resto ele lista para o usuário decidir. O `fluxo` vai para 0.7.0.

### O que muda
| Tarefa | O que muda para quem usa | Commit |
| --- | --- | --- |
| T1 | Campo opcional `limpeza` no perfil: `descartaveis`, `manter` e `dias_log` | `63d680e` |
| T2 | `limpeza.py`: `listar` não altera nada, `registrar` anota temporários e `aplicar` apaga | `a2e2a24` |
| T3 | `limpeza.py restos`: `console.log`, `.only`, mock sem uso e log que entrou na branch | `f5ddf59` |
| T4 | Pastas de sessão de IA e worktrees de agentes, sempre com aprovação item a item | `2740c6e` |
| T5 | Especialista, skill e a etapa em `task`, `depurar`, `entregar` e `pr` | `7363fa2` |
| T6 | README, guias do site nos dois idiomas e versão | `5c02ee6` |
| — | Correções da revisão | `07dd3f0` |

### O que nunca é apagado
Arquivo versionado, especificação, segredo, configuração do host e do Git, histórico e memória das ferramentas de IA, e tudo fora do projeto. A única exceção fora do projeto são as pastas de sessão de IA aprovadas; a sessão atual, as que estão em uso e as alteradas nas últimas 24 horas são recusadas mesmo com aprovação.

### Impacto em consumidores
- Nada quebra: o campo do perfil é opcional. Quem atualizar o plugin ganha a etapa.
- Na skill `task`, o commit passou do passo 6 para o 7.

### Como foi validado
- 344 testes, `claude plugin validate . --strict`, `gerar_site.py --check` e `sincronizar_hosts.py --check`.
- Com a proteção de versionados desligada numa cópia, dois testes falham, como esperado.
- `listar --ia` rodado numa máquina real, só em leitura.
- Revisão feita na própria sessão, sem o especialista `revisor`.

### Limites
- Arquivos de IA: só o formato do Claude Code em Linux e macOS. No macOS e no Windows, nada foi executado.
- A detecção de pasta em uso por processo só existe no Linux.
- `restos` aponta por padrão de texto e pode acusar um trecho legítimo.

### Implantação
Merge e `claude plugin marketplace update dev-flow`. Rollback: reverter o merge; o que já foi apagado não volta.

Especificações: `docs/demandas/limpeza-no-fim/`
