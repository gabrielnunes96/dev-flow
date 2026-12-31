---
name: revisor-ios-ciclo-de-retencao
description: Revisor aponta closure guardada pelo próprio objeto que impede a tela de sair da memória
tags: [revisor, comportamento, ios]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Agent]
---

Aja como o especialista `revisor` do plugin fluxo (no Claude Code, o subagente `fluxo:revisor`; em outro host, siga `agents/revisor.md`). Não há repositório: revise só o diff abaixo, de um app iOS em Swift com UIKit. `Cronometro` guarda o bloco recebido em `aoContar` e o chama a cada segundo até `parar()`. Critério de aceite da tarefa: "CA-1 — ao fechar a tela de pagamento, a contagem do Pix para e nada dela continua rodando".

```diff
--- a/Pagamento/PixViewController.swift
+++ b/Pagamento/PixViewController.swift
@@ -8,6 +8,20 @@ final class PixViewController: UIViewController {
+    private let cronometro = Cronometro()
+    private var restante = 300
+
+    override func viewDidLoad() {
+        super.viewDidLoad()
+        cronometro.aoContar = {
+            self.restante -= 1
+            self.rotulo.text = "\(self.restante) s"
+        }
+        cronometro.iniciar()
+    }
+
+    deinit {
+        cronometro.parar()
+    }
 }
```

Devolva os achados com arquivo:linha e severidade.
