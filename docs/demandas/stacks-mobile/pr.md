## Stacks mobile: iOS e Android

Dois plugins novos, `stack-ios` e `stack-android`, com as convenções de desenvolvimento nativo no formato das outras stacks. O `fluxo` vai para 0.8.0.

### O que muda
| Tarefa | O que muda para quem usa | Commit |
| --- | --- | --- |
| T1 | O levantamento de versões reconhece iOS, Android e Kotlin sem confundir versão do Android com nível de API | `22616a8` |
| T2 | `stack-ios`: Swift, SwiftUI e UIKit | `8712254` |
| T3 | `stack-android`: Kotlin, Compose e Views | `f1ec664` |
| T4 | A skill `iniciar` detecta as duas; app Android deixa de ser detectado como `java` | `4baba85` |
| T5 | Um caso de avaliação por plataforma para o `revisor`, e versões | `fe870c8` |

As exigências atuais da App Store e do Google Play estão no `atual.md` de cada stack, com data e fonte.

### Impacto em consumidores
Nada quebra. Projeto Android que usa `java` no perfil pode trocar para `android`.

### Como foi validado
- 346 testes, `claude plugin validate --strict`, `gerar_site.py --check`, `sincronizar_hosts.py --check` e `atualizar_conhecimento.py --verificar`.
- Exigências das lojas conferidas nas páginas oficiais em 31/12/2026.
- Revisão feita na própria sessão, sem o especialista `revisor`.

### O que não foi validado
- Os casos de avaliação foram conferidos na estrutura, mas não executados com um modelo.
- Nenhum código foi compilado em Xcode ou Android Studio.

### Fora desta entrega
React Native e Flutter estão em `docs/backlog.md`.

### Implantação
Merge, `claude plugin marketplace update dev-flow` e instalação da stack desejada. Rollback: reverter o merge.

Especificações: `docs/demandas/stacks-mobile/`
