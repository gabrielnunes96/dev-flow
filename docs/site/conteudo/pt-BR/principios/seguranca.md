---
titulo: Segurança desde a técnica
descricao: Modelagem de ameaças com STRIDE na especificação técnica, revisão contra OWASP no diff e um guard que bloqueia o que o perfil proíbe.
secao: Princípios
ordem: 7
tipo: principio
---
## O que é

Segurança no dev-flow acontece em três momentos:

- **Na especificação técnica**, modelagem de ameaças com **STRIDE** (falsificação, adulteração, repúdio, vazamento, negação de serviço, elevação de privilégio) em cada fronteira de confiança, com a mitigação e o teste que a prova.
- **No diff**, revisão contra o **OWASP Top 10** e o **OWASP API Top 10**: injeção, autenticação, autorização por recurso, dados sensíveis, configuração, dependências e infraestrutura como código.
- **Sempre**, um **guard** que bloqueia ações perigosas sem depender da memória do modelo.

## Por que no dev-flow

Um agente com acesso ao terminal pode ler um `.env`, colar um token numa mensagem ou fazer push na branch errada — não por malícia, por pressa. Regras escritas no prompt são esquecidas; um hook que bloqueia não é. Por isso o perfil do projeto declara arquivos de segredo, textos proibidos e diretórios fora de alcance, e o guard os aplica antes de cada ferramenta.

Modelar ameaças na especificação técnica, e não depois, é o que torna a mitigação barata: ela entra no desenho e vira critério de aceite, em vez de remendo no pull request.

## Quando não aplicar

- Não existe "não aplicar" segurança, mas existe proporcionalidade: uma tarefa que só muda texto de documentação não precisa de modelagem STRIDE; o agente de segurança entra quando o diff toca autenticação, dados pessoais, pagamento, upload, segredo ou infraestrutura.
- Achado de risco aceito pelo responsável fica registrado por escrito; o fluxo não decide risco de negócio sozinho.

## Onde o fluxo garante

- O [agente de segurança](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/seguranca.md): modo ameaças (técnica) e modo revisão (diff).
- O [guard](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/hooks/guard.py) bloqueia leitura de segredo, textos proibidos, edição de arquivo gerado e push perigoso; os [testes do guard](https://github.com/gabrielnunes96/dev-flow/blob/main/tests/test_guard.py) provam cada regra.
- O [ciclo da tarefa](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md): achado crítico ou alto bloqueia o commit.
