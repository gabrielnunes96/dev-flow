---
titulo: Conhecimento sempre atual
descricao: Como o dev-flow mantém versões e novidades das stacks em dia sem copiar números para o texto das skills — e por que novidade vira sugestão.
secao: Princípios
ordem: 9
tipo: principio
---
## O que é

O que um modelo sabe de uma tecnologia pode estar velho — ou adiantado demais para o projeto. O dev-flow separa **método** (como trabalhar com uma stack, que muda pouco) de **conhecimento volátil** (versões, LTS, fim de suporte, novidades, que mudam todo mês):

- O método fica nas skills e nos agentes, com exemplos neutros, sem número de versão.
- O volátil fica num arquivo por stack, `referencias/atual.md`, com data de revisão e fonte.
- Antes de recomendar algo, todo especialista segue **projeto primeiro**: o padrão do projeto, a versão em uso, a documentação *daquela* versão e só então a novidade.

## Por que no dev-flow

Copiar "use a versão X" no texto de uma skill envelhece em meses e ninguém percebe. E aplicar a novidade mais recente num projeto que está numa versão anterior quebra o build. O ciclo de atualização resolve os dois lados:

1. **Levantamento**: um script consulta o endoflife.date e aponta o que mudou nas tabelas de versão de cada `atual.md`. Todo mês, um workflow roda esse levantamento só para avisar: com achados, abre uma issue — não grava nada.
2. **Curadoria**: uma pessoa (ou agente) roda a skill de atualização, que grava as tabelas, lê as fontes oficiais das mudanças apontadas e propõe o texto.
3. **Suíte de comportamento**: os casos de avaliação dos especialistas rodam de novo, para provar que a mudança não piorou o comportamento.
4. **Pull request com aprovação humana**: nada vai para a branch principal sem alguém aprovar.

Novidade que o projeto não usa vira **sugestão** no fechamento, com ganho, custo e risco — porque mudar a stack é decisão do time, não efeito colateral de uma tarefa.

## Quando não aplicar

- Projeto novo, ou que pediu para acompanhar novidades, pode trocar `sugerir` por `aplicar` no perfil (`conhecimento.novidades`): aí o agente usa a versão suportada mais recente, registrando a escolha.
- Quando a demanda pede explicitamente a novidade, ela é aplicada — seguindo os mesmos passos.

## Onde o fluxo garante

- O procedimento [projeto primeiro](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/conhecimento.md), lido por todo especialista.
- O [levantamento de versões](https://github.com/gabrielnunes96/dev-flow/blob/main/scripts/atualizar_conhecimento.py) e a [suíte de comportamento](https://github.com/gabrielnunes96/dev-flow/blob/main/scripts/avaliar_agentes.py).
- A [skill de atualização](https://github.com/gabrielnunes96/dev-flow/blob/main/.claude/skills/atualizar-conhecimento/SKILL.md) e o [workflow mensal, que só avisa](https://github.com/gabrielnunes96/dev-flow/blob/main/.github/workflows/conhecimento.yml).
- Um exemplo de arquivo de conhecimento volátil: o [atual.md de Python](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/stack-python/referencias/atual.md).
