---
titulo: Comece aqui
descricao: Instalar o dev-flow no Claude Code ou no Cursor, escolher os plugins do projeto e rodar a primeira demanda.
secao: Comece por aqui
ordem: 1
tipo: guia
---
O dev-flow é um marketplace de plugins. Instale o núcleo (`fluxo`) uma vez, some um plugin por stack do seu projeto e rode `/fluxo:iniciar`.

## Instalação no Claude Code

1. Adicione o marketplace e instale o núcleo. Ele traz as skills do processo, os agentes, os hooks e os scripts.

```bash
claude plugin marketplace add gabrielnunes96/dev-flow
claude plugin install fluxo@dev-flow
```

Usa um clone local ou um fork? Troque `gabrielnunes96/dev-flow` pelo caminho ou pela URL dele.

2. Instale um plugin para cada stack e o do seu CI. A regra é simples: a stack `X` do perfil pede o plugin `stack-X`. O [montador](#monte-sua-instalacao) abaixo gera os comandos.
3. No projeto, rode `/fluxo:iniciar` e siga [Configurar um projeto](guias/configurar-projeto.md).

Para atualizar depois:

```bash
claude plugin marketplace update dev-flow
```

## Monte sua instalação

Marque o que o seu projeto usa. Os comandos, o começo do perfil e o arquivo de configuração do time aparecem prontos para copiar.

{{montador}}

Prefere escolher lendo? O [catálogo](catalogo.md) descreve cada plugin.

## Instalação no Cursor

Há três caminhos:

- **Team Marketplace** (planos Teams e Enterprise): no painel, importe o repositório `https://github.com/gabrielnunes96/dev-flow`. O manifesto é o `.cursor-plugin/marketplace.json`.
- **Third-Party Imports**: instale os plugins pelo Claude Code e deixe ligada, nas configurações de agentes do Cursor, a opção de incluir plugins, skills e configurações de terceiros.
- **Cópia no projeto** (vendor), para agentes em nuvem ou qualquer ambiente remoto. Num clone do dev-flow:

```bash
python -I scripts/instalar_em_projeto.py --projeto /caminho/do/produto --plugins fluxo,stack-python
```

O comando grava as skills em `.agents/skills` e, se ainda não existir, o `.cursor/hooks.json`. Acrescente `--azure` para incluir Boards e Pipelines.

## Para o time inteiro

Versione o `.claude/settings.json` que o montador gera: quem abrir o projeto recebe o marketplace e os plugins. No Cursor, o equivalente é o Team Marketplace.

## Sua primeira demanda

1. `/fluxo:iniciar` cria o perfil do projeto.
2. `/fluxo:entregar` com a demanda em texto livre percorre tudo e para só nas aprovações. Se preferir ir etapa por etapa, veja o [Ciclo de uma demanda](guias/ciclo-da-demanda.md).
3. Você aprova a funcional, a técnica e o plano, autoriza cada commit e faz o push.
