# Conhecimento atual: Android
<!-- dev-flow:conhecimento revisado_em=2026-12-31 produtos=android,kotlin -->

> Parte volátil da stack, separada do método (a skill). A tabela de versões é gerada por `scripts/atualizar_conhecimento.py` no repositório do dev-flow; as mudanças a observar entram pela revisão periódica (skill `atualizar-conhecimento`), sempre com aprovação humana. Antes de usar qualquer item, siga o procedimento *projeto primeiro* (`referencias/conhecimento.md` do plugin `fluxo`): a versão do projeto manda.

## Fontes oficiais
- https://developer.android.com/about/versions (mudanças de comportamento por versão)
- https://developer.android.com/google/play/requirements/target-sdk (nível de API exigido pelo Google Play)
- https://developer.android.com/build/releases/gradle-plugin (Android Gradle Plugin)
- https://developer.android.com/jetpack/androidx/versions
- https://kotlinlang.org/docs/releases.html
- https://source.android.com/docs/security/bulletin
- https://endoflife.date/android (suporte e fim de vida; fonte da tabela abaixo)
- https://endoflife.date/kotlin (suporte e fim de vida; fonte da tabela abaixo)

## Versões
<!-- versoes:inicio -->
Gerado em 2026-12-31 por `scripts/atualizar_conhecimento.py` a partir de endoflife.date (ciclos com suporte e os 2 últimos sem suporte). Não editar à mão.

| Produto | Ciclo | Situação | Lançado | Suporte ativo até | Fim de suporte | Última |
| --- | --- | --- | --- | --- | --- | --- |
| android | 17 | suportado | 2026-06-16 | — | — | — |
| android | 16 | suportado | 2025-06-10 | — | — | — |
| android | 15 | suportado | 2024-09-03 | — | — | — |
| android | 14 | suportado | 2023-10-04 | — | — | — |
| android | 13 | sem suporte | 2022-08-15 | — | 2026-02-02 | — |
| android | 12.1 | sem suporte | 2022-03-07 | — | 2025-03-03 | — |
| kotlin | 2.5 | suportado | 2026-12-02 | — | 2028-06-02 | 2.5.0 |
| kotlin | 2.4 | suportado | 2026-06-03 | — | 2027-12-03 | 2.4.21 |
| kotlin | 2.3 | sem suporte | 2025-12-16 | — | 2026-06-03 | 2.3.21 |
| kotlin | 2.2 | sem suporte | 2025-06-23 | — | 2025-12-16 | 2.2.21 |
<!-- versoes:fim -->

## O que acompanhar
- Nível de API exigido pelo Google Play: sobe todo ano, com mudanças de comportamento.
- Compatibilidade entre Android Gradle Plugin, Gradle, Kotlin e JDK antes de subir qualquer um.
- `minSdk`: a tabela diz o que o Google ainda corrige; o que cortar é decisão do produto, com os dados de uso.

## Mudanças a observar
- 31/12/2026: desde 31/08/2026, app novo e atualização no Google Play precisam ter como alvo o Android 16 (API 36) ou mais novo; Wear OS, Automotive, TV e XR têm exigência menor. App já publicado com alvo abaixo da API 35 deixa de aparecer para usuários novos em aparelhos com Android mais novo que o alvo. Fonte: https://developer.android.com/google/play/requirements/target-sdk
- 31/12/2026: as APIs do `androidx.security:security-crypto` (`EncryptedSharedPreferences`, `EncryptedFile`) estão obsoletas, em favor das APIs da plataforma e do uso direto do Android Keystore. Código novo não deve adotá-las. Fonte: https://developer.android.com/jetpack/androidx/releases/security
