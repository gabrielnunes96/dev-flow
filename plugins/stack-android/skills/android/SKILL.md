---
name: android
description: Convenções e armadilhas de Android nativo para implementar, testar e revisar tarefas do fluxo — Kotlin, Jetpack Compose e Views/XML, ViewModel, corrotinas e Flow com ciclo de vida, recriação de tela e morte de processo, Room e migrações, Keystore, rede instável, WorkManager, permissões, Gradle e R8, testes JUnit, Compose e instrumentados, assinatura e Google Play. Use ao criar ou revisar código de app Android num projeto com stack android.
---

# Android no fluxo

As convenções do **projeto** (CLAUDE.md, ktlint/detekt, arquitetura e módulos) vencem estas quando conflitarem.

Versões com suporte e mudanças recentes: `../../referencias/atual.md` (veja a data de revisão). Antes de usar API ou recurso, siga o procedimento *projeto primeiro* do fluxo (`referencias/conhecimento.md` do plugin `fluxo`): padrão do projeto → versão em uso → documentação daquela versão → novidade como sugestão.

## Antes de começar
- Leia `minSdk`, `targetSdk` e `compileSdk`, o catálogo de versões (`gradle/libs.versions.toml`) e a versão do Kotlin. API acima do `minSdk` só com checagem de `Build.VERSION.SDK_INT` ou a equivalente do AndroidX. Subir o `targetSdk` muda comportamento: é tarefa própria.
- Projeto em Views/XML continua assim: migrar para Compose só se a técnica previr. Os dois convivem por `ComposeView` e `AndroidView`.
- Build sempre pelo `./gradlew` do projeto.

## Implementar
- Copie a tela ou o módulo existente mais parecido (ViewModel, repositório, injeção com Hilt ou Koin). Não introduza arquitetura nem biblioteca nova.
- **Estado**: o ViewModel expõe um estado de tela imutável (`StateFlow`) e a interface devolve eventos. `Context`, `Activity`, `View` ou `Fragment` guardado no ViewModel ou em objeto estático vaza a tela.
- **Recriação e morte de processo**: girar a tela recria a Activity, e o sistema pode matar o processo em segundo plano. O ViewModel sobrevive só ao primeiro caso; o que o usuário não pode perder vai em `SavedStateHandle`, `rememberSaveable` ou disco.
- **Coleta de Flow na interface**: `collectAsStateWithLifecycle()` no Compose; `repeatOnLifecycle(STARTED)` nas Views, com o `viewLifecycleOwner` em Fragment. Coleta direta em `lifecycleScope.launch` continua com o app em segundo plano.
- **Corrotinas**: escopo com dono (`viewModelScope`), nunca `GlobalScope`; I/O com o dispatcher injetado. `catch (e: Exception)` engole `CancellationException`: relance-a. Trabalho que precisa terminar com o app fechado vai no WorkManager, e precisa ser idempotente.
- **Compose**: composable sem efeito colateral fora de `LaunchedEffect`/`DisposableEffect`, com a chave certa; `key` estável em lista; estado elevado para quem decide; `Modifier` como parâmetro.
- **Rede**: trate sem conexão, lentidão e corpo de erro. Repetição só do que é idempotente. Campo novo ou ausente no JSON não derruba o app: versões antigas dele continuam em uso depois de cada mudança do back. Com Gson, campo ausente vira `null` até em tipo não nulo.
- **Dados**: mudança no Room exige `Migration` e esquema exportado; `fallbackToDestructiveMigration` apaga os dados do usuário. Nada de banco ou arquivo na thread principal.
- **Segredos**: chave criptográfica no Android Keystore; token cifrado com ela, fora do backup automático. Chave de API no APK é pública, mesmo ofuscada.
- **Manifesto e entrada externa**: `android:exported` explícito e `false` por padrão; `PendingIntent` imutável, salvo motivo. Extras de `Intent`, deep link e mensagem de WebView são entradas não confiáveis. `addJavascriptInterface` só com conteúdo próprio.
- **Permissões**: a menor possível, pedida no momento do uso, tratando a recusa e a recusa permanente.
- **R8**: classe usada por reflexão ou serialização precisa de regra `keep`. O erro só aparece no build de release: teste-o.
- Kotlin: sem `!!` novo, `when` exaustivo em `sealed`. Texto em `strings.xml`, com `plurals`; tamanho de texto em `sp` e o resto em `dp`.
- **Só o usuário faz**: keystore e senhas, `applicationId`, assinatura de produção e envio ao Google Play. Nada disso vai para o Git ou para o chat; `local.properties` também não.

## Testar
- `comandos.teste` (ex.: `./gradlew testDebugUnitTest`) e `comandos.lint` (`./gradlew lint`, detekt ou ktlint) verdes.
- ViewModel e regra em teste local, com `runTest` e dispatcher de teste injetado; nunca `Thread.sleep` nem `delay` real. Flow com o que o projeto usa (Turbine ou coleta em `backgroundScope`).
- HTTP com MockWebServer: sucesso, erro, corpo malformado e queda de conexão.
- Room: teste de cada migração com `MigrationTestHelper`, com dados da versão anterior.
- Interface: `composeTestRule` ou Espresso nos fluxos críticos, localizando por semântica ou texto. Instrumentados (`./gradlew connectedDebugAndroidTest`) exigem emulador ou aparelho; sem um, registrar "não validado: sem emulador".
- Validação no emulador: menor e maior tela suportadas, o `minSdk` e a versão mais nova, girar a tela, tema escuro, fonte grande, TalkBack no fluxo principal, sem rede e morte do processo (`adb shell am kill <pacote>` com o app em segundo plano).

## Checklist de revisão
1. API acima do `minSdk` protegida; `targetSdk` não mudou de carona.
2. Flow coletado respeitando o ciclo de vida; em Fragment, com `viewLifecycleOwner`.
3. O que o usuário digitou sobrevive à rotação e à morte do processo.
4. Sem `Context` ou `View` retido; sem `GlobalScope`; `CancellationException` relançada.
5. Efeitos do Compose com a chave certa; listas com `key` estável.
6. Carregando, vazio, erro e sem rede tratados; JSON tolerante a mudança do back.
7. Migração do Room testada; sem migração destrutiva; sem I/O na thread principal.
8. Componentes não exportados sem motivo; `Intent`, deep link e WebView validados.
9. Segredo fora do APK, do log e do backup; permissão mínima e recusa tratada.
10. Build de release testado quando há reflexão, serialização ou dependência nova.
11. TalkBack, fonte grande, tema escuro e telas pequenas funcionam.
