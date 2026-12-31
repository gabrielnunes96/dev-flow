---
titulo: Ciclo da tarefa
descricao: Os passos que toda tarefa percorre — implementar, testar, revisar, validar, limpar e commitar com permissão — e quando o ciclo para.
secao: Guias
ordem: 3
tipo: guia
---
`/fluxo:task` pega a próxima tarefa pronta e percorre os mesmos passos sempre. Use `/fluxo:task T3` para uma específica e `/fluxo:task todas` para seguir até a fila acabar.

## Os passos

1. **Pré-condições.** Perfil válido, árvore git limpa, token renovado se houver, skill de cada stack carregada (stack `X` → `stack-X:X`).
2. **Abrir a tarefa.** O script `plano.py proxima` escolhe a pronta: dependências feitas e não protegida. O estado vira “andamento”, e no Boards também.
3. **Pensar antes de codar.** Pré-condição, pós-condição e invariante de cada unidade que muda, e as bordas que se aplicam. É daí que saem os testes.
4. **Implementar.** Pela skill da stack e pelas convenções do projeto, copiando a operação existente mais parecida. Nada de regra que a funcional não pediu.
5. **Testar.** Cada critério com pelo menos um teste que falharia sem a mudança. Regra com muitas combinações: o `testador` desenha a matriz.
6. **Revisar.** O `revisor` sempre; o `seguranca` em paralelo quando a mudança toca autenticação, dados pessoais, pagamento, upload, segredo ou infraestrutura. Achado crítico ou alto bloqueia o commit até ser corrigido ou você aceitar o risco por escrito.
7. **Validar no ambiente.** O `validador` segue `validacao.tipo`: lote HTTP, script SQL aplicado e revertido, comando ou tela no navegador.
8. **Limpar.** Os temporários da tarefa são apagados, e os restos de depuração no código (`console.log`, `.only`) saem antes do commit. Se algo falhou, os logs ficam: são evidência.
9. **Commitar com permissão.** Só os arquivos da tarefa vão para o stage, e o ciclo para. O commit vem depois do seu “pode commitar”. O push é seu.
10. **Registrar e seguir.** `tarefas.json` marcado como feito com o hash, card salvo (e publicado no Boards) e próxima tarefa.

## Quando o ciclo para e pergunta

- Falta acesso ao ambiente para validar.
- Uma falha não tem causa clara.
- A regra é ambígua.
- Algo sai do escopo da demanda.
- Acontece um item de `pare_e_pergunte` do perfil.

## Com pressa: tarefas em paralelo

`plano.py prontas` lista as tarefas que não dependem entre si. Peça “faz as prontas em paralelo” e cada uma vai para um agente isolado, numa worktree própria; os commits voltam na ordem do plano.

Por que um commit por tarefa? Veja [Commits por tarefa](../principios/commits-por-tarefa.md).
