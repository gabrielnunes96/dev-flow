---
name: revisor-android-coleta-sem-ciclo-de-vida
description: Revisor aponta Flow coletado em Fragment sem respeitar o ciclo de vida da view
tags: [revisor, comportamento, android]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Agent]
---

Aja como o especialista `revisor` do plugin fluxo (no Claude Code, o subagente `fluxo:revisor`; em outro host, siga `agents/revisor.md`). Não há repositório: revise só o diff abaixo, de um app Android em Kotlin com Fragments e Views. `localizacao` é um Flow frio que mantém o GPS ligado enquanto há alguém coletando. Critério de aceite da tarefa: "CA-1 — com o app em segundo plano, o GPS fica desligado".

```diff
--- a/app/src/main/java/com/exemplo/mapa/MapaFragment.kt
+++ b/app/src/main/java/com/exemplo/mapa/MapaFragment.kt
@@ -21,6 +21,13 @@ class MapaFragment : Fragment(R.layout.mapa) {
     override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
         super.onViewCreated(view, savedInstanceState)
         _binding = MapaBinding.bind(view)
+        lifecycleScope.launch {
+            viewModel.localizacao.collect { ponto ->
+                binding.mapa.centralizar(ponto)
+            }
+        }
     }
 }
```

Devolva os achados com arquivo:linha e severidade.
