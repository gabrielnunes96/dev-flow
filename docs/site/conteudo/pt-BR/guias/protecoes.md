---
titulo: Proteções
descricao: O que o hook guard bloqueia de verdade, onde cada bloqueio é configurado e o que fazer quando ele barra você.
secao: Guias
ordem: 8
tipo: guia
---
Regra escrita em texto o modelo pode esquecer. As proteções abaixo são aplicadas pelo hook `guard`, que roda antes de cada ferramenta e bloqueia de verdade.

| Bloqueia | Configurado em |
| --- | --- |
| Todo `git push` | `git.push = "humano"` (o padrão com perfil) |
| Push forçado (`-f`, `--force*`, `+refspec`, `--mirror`, `--all`) e push que atualiza ou apaga a branch base | `git.push = "permitido"` e `git.branch_base` |
| Commit com JWT, chave privada, chave AWS ou token do GitHub nas linhas adicionadas | Sempre, mesmo sem perfil |
| Ler, buscar ou editar dentro de diretórios proibidos | `protecao.diretorios_proibidos` |
| Texto proibido na entrada de qualquer ferramenta | `protecao.textos_proibidos` |
| Editar à mão código gerado (SDK, proxy, migration gerada) | `protecao.gerados` |
| Ler arquivo de segredo pelo chat | `protecao.segredos` |

> [!NOTE]
> Se o perfil não puder ser lido, o guard avisa e deixa a ferramenta seguir. Mantenha o perfil válido com `perfil.py validar`.

## Regras do processo

Estas não dependem do hook, mas o fluxo as segue em todo passo:

- commit só com o seu “pode commitar”;
- `terraform apply` e deploy em produção, nunca pela sessão;
- validação de banco só em base de desenvolvimento.

## O que a limpeza nunca apaga

O script de limpeza confere cada item de novo na hora de apagar. A exclusão é definitiva, por isso estas travas valem mesmo com a sua aprovação:

- arquivos versionados, especificações, segredos e dados de validação do perfil;
- configurações do Git e do agente, e tudo fora do projeto;
- histórico e memória das ferramentas de IA.

Pastas temporárias de sessões de IA costumam ocupar muito espaço. Elas aparecem em `/fluxo:limpar` com tamanho e data, e só saem as que você aprovar. A sessão atual, as pastas em uso e as alteradas nas últimas 24 horas não são oferecidas. Por enquanto, isso reconhece o Claude Code em Linux e macOS.

Worktrees de agentes também pedem aprovação, e ficam se tiverem alteração pendente ou commit que só existe ali.

## Quando ele bloqueia você

O guard está aplicando o perfil. Se a regra estiver errada, ajuste `protecao` em `.claude/projeto.json`. Se o bloqueio for de `git push`, faça o push você mesmo no terminal.

A segurança começa antes do hook: veja [Segurança desde a técnica](../principios/seguranca.md).
