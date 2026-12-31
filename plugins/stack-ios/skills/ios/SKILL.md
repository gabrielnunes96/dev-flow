---
name: ios
description: Convenções e armadilhas de iOS nativo para implementar, testar e revisar tarefas do fluxo — Swift, SwiftUI e UIKit, estado e navegação, concorrência (async/await, actors, MainActor), ciclo de vida e memória, persistência e Keychain, rede instável, permissões, acessibilidade, SPM e CocoaPods, Swift Testing/XCTest, assinatura e App Store. Use ao criar ou revisar código de app iOS ou iPadOS num projeto com stack ios.
---

# iOS no fluxo

As convenções do **projeto** (CLAUDE.md, SwiftLint/swift-format, arquitetura e módulos) vencem estas quando conflitarem.

Versões com suporte e mudanças recentes: `../../referencias/atual.md` (veja a data de revisão). Antes de usar API ou recurso, siga o procedimento *projeto primeiro* do fluxo (`referencias/conhecimento.md` do plugin `fluxo`): padrão do projeto → versão em uso → documentação daquela versão → novidade como sugestão.

## Antes de começar
- Descubra a versão mínima (`IPHONEOS_DEPLOYMENT_TARGET` ou `platforms` no `Package.swift`), a versão e o modo da linguagem (`SWIFT_VERSION`) e o Xcode do CI. API mais nova que a versão mínima só com `if #available` e um caminho alternativo que funcione.
- Projeto em UIKit continua em UIKit: migrar para SwiftUI só se a técnica previr. Os dois convivem por `UIHostingController` e `UIViewRepresentable`.
- Compilar e testar exige macOS com Xcode. Sem isso, implemente, registre "não validado: sem macOS" e não marque a validação como feita.

## Implementar
- Copie a tela ou o módulo existente mais parecido (MVVM, TCA, Coordinator…). Não introduza arquitetura nem biblioteca nova.
- **Estado no SwiftUI**: um dono só. `@State` para o que é da view, e sempre `private`; `@Binding` para o que vem de fora; modelo observável pelo padrão do projeto (`@Observable` ou `ObservableObject`). Com `ObservableObject`, quem cria usa `@StateObject`; `@ObservedObject` com o objeto criado na própria view o recria a cada redesenho.
- `body` sem efeito colateral nem trabalho pesado: carregamento em `.task`, que é cancelado quando a view some. Identidade estável em `ForEach` (id do dado, não o índice).
- **Concorrência**: interface só no `@MainActor`. `Task` não estruturada precisa de dono que a cancele. `CancellationError` não é erro para mostrar ao usuário. Não silencie o compilador com `@unchecked Sendable` ou `nonisolated(unsafe)` sem explicar o que garante a segurança. Actor é reentrante: confira o estado de novo depois de cada `await`.
- **Memória**: `[weak self]` em closure guardada pelo próprio objeto ou por algo que ele retém (timer, observador, assinatura do Combine); delegate `weak`. Closure que não é guardada não precisa.
- **Ciclo de vida**: o sistema pode encerrar o app em segundo plano a qualquer momento. Salve o que o usuário digitou ao sair do primeiro plano e não conte com o término do app para gravar.
- **Rede**: trate sem conexão, lentidão e resposta depois de a tela fechar. Confira o status HTTP: o `URLSession` não lança erro em 4xx e 5xx. Repetição só do que é idempotente. Campo novo ou ausente no JSON não derruba o app: versões antigas dele continuam em uso depois de cada mudança do back.
- **Dados**: token e senha no Keychain, com a acessibilidade mais restrita que atende; `UserDefaults` só para preferência. Mudança de modelo (Core Data ou SwiftData) exige migração testada com a base da versão anterior.
- **Permissões**: peça no momento do uso, com o motivo no `Info.plist` (sem a chave, o app fecha ao pedir), e trate a recusa. API ou SDK que coleta dado → conferir o manifesto de privacidade.
- **Entrada externa**: deep link, universal link, notificação e mensagem de `WKWebView` são entradas não confiáveis: validar destino e parâmetros, e exigir sessão onde a tela exige.
- Nada de `!`, `try!` ou `as!` novo fora de teste. Texto pelo mecanismo de tradução do projeto; data, número e moeda com formatador de localidade.
- `project.pbxproj` conflita fácil: mude só o necessário e confira que o arquivo novo entrou no target certo. `Package.resolved` ou `Podfile.lock` vai no commit; com CocoaPods, abrir o `.xcworkspace`.
- **Só o usuário faz**: certificados, perfis de provisionamento, identificador do app, assinatura de produção e envio ao TestFlight ou à App Store. Nada disso vai para o Git ou para o chat.

## Testar
- `comandos.teste` (ex.: `xcodebuild test -scheme <esquema> -destination 'platform=iOS Simulator,name=<aparelho>'`) e `comandos.lint` verdes. `swift test` só serve para pacote que não depende do UIKit.
- Use o framework que o projeto já tem (XCTest ou Swift Testing).
- Regra fora da view, testada sem simulador. Relógio, rede e armazenamento injetados; `URLProtocol` de teste para o cliente HTTP.
- Assíncrono: `await` no resultado ou `fulfillment(of:)`; nunca `sleep`. Teste também o cancelamento.
- Interface (XCUITest): poucos fluxos críticos, elementos por `accessibilityIdentifier`, espera por `waitForExistence`.
- Validação no simulador: a menor e a maior tela suportadas, tema claro e escuro, texto no maior tamanho, VoiceOver no fluxo principal, sem rede, e ida e volta do segundo plano. Câmera, push e biometria: conferir em aparelho ou registrar que não foi.

## Checklist de revisão
1. API mais nova que a versão mínima está protegida por `#available`, com alternativa.
2. Interface no `@MainActor`; `Task` cancelada com a tela; sem `@unchecked Sendable` sem justificativa.
3. Sem ciclo de retenção em closure guardada, timer, observador ou delegate.
4. Um dono por estado; `ForEach` com id estável; `body` sem efeito colateral.
5. Carregando, vazio, erro e sem rede tratados; status HTTP conferido; JSON tolerante a mudança do back.
6. Segredo no Keychain; nada sensível em `UserDefaults`, log ou binário; TLS sem exceção nova.
7. Deep link, notificação e WebView validados como entrada externa.
8. Permissão com motivo e recusa tratada; manifesto de privacidade em dia.
9. VoiceOver, tamanho de texto, tema escuro e telas pequenas funcionam.
10. Migração de dados testada a partir da versão anterior; lockfile no commit; arquivo no target certo.
