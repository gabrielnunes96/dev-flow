# Stacks mobile: iOS e Android — Especificação funcional

> Demanda: `stacks-mobile` · Versão 1 · 30/12/2026 · Situação: **aprovada em 30/12/2026**

## 1. Objetivo
Dar ao ciclo da tarefa e aos especialistas as convenções de desenvolvimento nativo para iOS e Android, que hoje não têm stack no dev-flow.

## 2. Contexto
- O fluxo carrega a skill `stack-X:X` de cada stack do perfil. No dev-flow, os "desenvolvedores" de tecnologia são essas skills, e as duas novas seguem o mesmo formato.
- Hoje um projeto Android com Gradle é detectado como `java`, stack voltada a Spring Boot e back-end. Um projeto iOS não é detectado.
- O endoflife.date publica ciclos de `ios`, `android` e `kotlin`, mas não de Swift nem de Xcode (consultado em 30/12/2026).

## 3. Atores
| Ator | Papel |
| --- | --- |
| Sessão que implementa a tarefa | Segue a skill da stack |
| Especialistas do `fluxo` | Usam as seções de teste e o checklist |
| Mantenedor do dev-flow | Revisa o `atual.md` periodicamente |

## 4. Escopo
**Dentro:**
- Plugin `stack-ios`: Swift, SwiftUI e UIKit.
- Plugin `stack-android`: Kotlin, Jetpack Compose e Views/XML.
- Perfil, detecção na skill `iniciar`, catálogos, README, site nos dois idiomas e casos de avaliação.

**Fora (explícito):**
- React Native e Flutter (em `docs/backlog.md`), Kotlin Multiplatform e .NET MAUI.
- Publicar nas lojas: a skill orienta o preparo; o envio é do usuário.
- Modelos de pipeline mobile e tipo de validação próprio para simulador/emulador.
- watchOS, tvOS, visionOS, Wear OS e Android TV.

## 5. Regras de negócio
| ID | Regra | Origem |
| --- | --- | --- |
| RN-1 | Perfil e convenções do projeto vencem a skill; projeto em UIKit ou Views não é migrado sem a técnica prever | convenção do repositório |
| RN-2 | Versões e novidades ficam só no `atual.md`, com data e fonte | convenção do repositório |
| RN-3 | Certificado, perfil de provisionamento, keystore e senha não vão para o Git nem para o chat | proposta |
| RN-4 | Assinatura de produção, envio às lojas e mudança de identificador do app são do usuário | proposta |
| RN-5 | Compilar e testar iOS exige macOS com Xcode; sem isso, registrar "não validado: motivo", nunca dar como validado | proposta |

## 6. Requisitos funcionais
| ID | Requisito | Regras |
| --- | --- | --- |
| RF-1 | `stack-ios`: estado e navegação, concorrência do Swift, ciclo de vida, memória, persistência, Keychain, permissões, dependências por SPM/CocoaPods, testes e checklist | RN-1, RN-3, RN-5 |
| RF-2 | `stack-android`: estado e navegação, corrotinas e Flow, ciclo de vida e recriação de tela, Room, Keystore, permissões, Gradle e R8, testes e checklist | RN-1, RN-3 |
| RF-3 | As duas tratam rede instável, modo offline, acessibilidade, tamanhos de tela, tema claro/escuro e compatibilidade com a versão mínima do sistema | RN-1 |
| RF-4 | `atual.md` com tabela gerada (`ios`; `android` e `kotlin`) e fontes oficiais para Swift, Xcode e requisitos das lojas | RN-2 |
| RF-5 | `iniciar` detecta iOS (`.xcodeproj`, `.xcworkspace`, `Podfile`) e Android (plugin Android no Gradle ou `AndroidManifest.xml`), sem marcar o app Android como `java` | RN-1 |
| RF-6 | Casos de avaliação com defeitos típicos de cada plataforma | — |

## 7. Requisitos não funcionais
- Skills sem dado específico de projeto e utilizáveis em qualquer host suportado.
- Scripts só com a biblioteca padrão do Python.

## 8. Critérios de aceite
- **CA-1** (RF-1, RF-2) — Dado o marketplace, quando `test_marketplace` roda, então `stack-ios` e `stack-android` têm as seções exigidas e checklist com 5 itens ou mais.
- **CA-2** (RF-1, RF-2) — Dado um perfil com `ios` e `android`, quando `perfil.py validar` roda, então não há erro nem aviso de stack sem plugin.
- **CA-3** (RF-4) — Dado o repositório, quando `atualizar_conhecimento.py --verificar` roda, então as duas stacks passam.
- **CA-4** (RF-4) — Dada uma citação de versão de iOS, Android ou Kotlin sem suporte, quando o levantamento roda, então ela vira achado; citação do nível de API não é confundida com a versão do Android.
- **CA-5** (RF-5) — A tabela de detecção da skill `iniciar` lista os sinais das duas stacks e separa Android de `java`.
- **CA-6** (RF-1, RF-2) — Os catálogos dos dois hosts estão sincronizados, e `claude plugin validate .` e `gerar_site.py --check` passam.
- **CA-7** (RF-6) — Cada stack tem ao menos um caso aceito pela suíte de avaliação.

## 9. Impacto em consumidores
Stacks opcionais, sem quebra. Projeto Android que hoje usa `java` pode trocar para `android` no perfil.

## 10. Dúvidas em aberto
| # | Dúvida | Para quem | Resposta |
| --- | --- | --- | --- |
| D-1 | Só nativo nesta entrega, com React Native e Flutter em demanda futura? (recomendado: sim) | Usuário | Sim, em 30/12/2026; React Native e Flutter vão para o backlog |
