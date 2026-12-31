# Stacks mobile: iOS e Android — Especificação técnica

> Demanda: `stacks-mobile` · Base: funcional v1 · 30/12/2026 · Situação: **aprovada em 31/12/2026**

## 1. Visão da solução
Dois plugins no formato de `docs/novo-plugin-de-stack.md`: uma skill e um `atual.md` cada. O núcleo os encontra pelo nome em `stacks`.

## 2. Componentes afetados
| Componente | O que muda |
| --- | --- |
| `plugins/stack-ios/`, `plugins/stack-android/` (novos) | `plugin.json`, `skills/<nome>/SKILL.md`, `referencias/atual.md` |
| `plugins/fluxo/scripts/perfil.py`, `schema/projeto.schema.json` | `ios` e `android` em `STACKS` e no enum |
| `plugins/fluxo/skills/iniciar/SKILL.md` | Sinais das duas stacks; linha do `java` passa a excluir projeto com plugin Android |
| `scripts/atualizar_conhecimento.py` | `PADROES` de `ios`, `android` e `kotlin`; extensões `.kts`, `.gradle` e `.swift` na varredura |
| `plugins/fluxo/evals/revisor/` | `ios-ciclo-de-retencao` e `android-coleta-sem-ciclo-de-vida` |
| `marketplace.json`, `.cursor-plugin/`, `docs/site/grupos.json` | Registro e grupo `linguagem` |
| README, site nos dois idiomas e `catalogo.json` | Documentação |

## 3. Contratos
| Contrato | Antes | Depois | Compatibilidade |
| --- | --- | --- | --- |
| `stacks` do perfil | 19 stacks e `outra` | mais `ios` e `android` | aditivo |
| Detecção de `build.gradle(.kts)` | sempre `java` | `android` se houver `com.android.application`, `com.android.library` ou `AndroidManifest.xml`; senão `java` | só afeta perfis novos |

Projeto com app Android e back-end JVM recebe as duas stacks.

## 4. Dados
`atual.md` do iOS com `produtos=ios`; do Android, com `produtos=android,kotlin`. As tabelas são geradas pelo script. Swift, Xcode, Android Gradle Plugin e requisitos das lojas entram em "O que acompanhar", com fonte oficial, sem versão escrita de memória.

## 5. Integrações externas
Só o endoflife.date, já usado. O catálogo de MCP não muda: o `context7` já vale para todas as stacks.

## 6. Segurança
As skills cobrem dado sensível em Keychain/Keystore, tráfego sem TLS, dados em log e backup, deep link como entrada não confiável, WebView, componentes exportados do Android e chaves que ficam extraíveis no binário. Assinatura e envio às lojas são do usuário.

## 7. Observabilidade
Não se aplica: as skills não rodam em produção.

## 8. Estratégia de testes
| Critério | Teste |
| --- | --- |
| CA-1, CA-2, CA-6 | `test_marketplace.py`, `test_perfil.py`, `test_portabilidade.py` e `validacao.comando`, que já percorrem todas as stacks |
| CA-3 | `atualizar_conhecimento.py --verificar` |
| CA-4 | `test_conhecimento.py`: "iOS 16", "Android 12" e "Kotlin 2.2" viram achado conforme o ciclo; "API 34" e "a partir do iOS 16", não |
| CA-5 | teste novo da tabela da skill `iniciar` |
| CA-7 | os casos novos são carregados com prompt e verificadores em `test_avaliar_agentes.py`; execução com modelo, se o usuário quiser |

## 9. Riscos e decisões
| # | Decisão ou risco | Motivo |
| --- | --- | --- |
| D-1 | Skill por stack, sem agente novo | É o padrão das 19 stacks; o `revisor` e o `testador` já leem a skill |
| D-2 | Casos de avaliação no `revisor` do `fluxo` | A suíte exige o especialista no mesmo plugin do caso |
| R-1 | Exemplos sem compilação em iOS, por falta de macOS aqui | Conferir as APIs na documentação oficial e manter os exemplos curtos |

## 10. Implantação e rollback
Plugins novos em 0.1.0 e `fluxo` com nova versão menor, depois de `limpeza-no-fim`.

## 11. CI/CD
Sem mudança. Modelos de pipeline mobile ficam fora desta demanda.
