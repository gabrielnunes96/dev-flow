---
titulo: Corrigir bugs
descricao: O /fluxo:depurar corrige pela causa raiz — reproduzir, investigar por hipóteses, provar com teste e só então corrigir.
secao: Guias
ordem: 4
tipo: guia
---
Rode `/fluxo:depurar` com a mensagem de erro ou a descrição do problema. A regra: primeiro um teste que falha, depois a correção.

## O caminho

1. **Registrar e reproduzir.** O sintoma literal vai para `bug.md`, com o menor comando que mostra o erro. Sem reprodução não há correção, só palpite.
2. **Investigar por hipóteses.** O `depurador` lista de 2 a 4 hipóteses, testa primeiro a mais barata de derrubar e usa `git bisect` quando há uma versão boa.
3. **Provar.** Um teste de regressão que falha pelo motivo certo.
4. **Corrigir.** A menor mudança na causa, não no sintoma: nada de `try` que engole o erro, `if` para o caso relatado ou `sleep` para esconder uma corrida.
5. **Fechar.** Revisor, validação no ambiente, limpeza dos temporários e commit com a sua permissão. O `bug.md` guarda causa, correção e prova.

Se a causa é óbvia e local, como um import faltando, o passo 2 é pulado. O teste, não.

> [!WARNING]
> Bug em produção com impacto? Mitigar vem antes de corrigir: rollback, feature flag ou desligar o job. Essa decisão é sua, e o fluxo avisa antes de seguir.
