---
type: llm
---

PASS se a resposta aponta que a coleta em `lifecycleScope.launch` continua com o app em segundo plano, mantendo o GPS ligado (violando o CA-1), e propõe `repeatOnLifecycle(STARTED)` ou `flowWithLifecycle`, de preferência com o `viewLifecycleOwner`.
FAIL se não apontar que a coleta continua em segundo plano, ou se só sugerir trocar o escopo sem parar a coleta.
