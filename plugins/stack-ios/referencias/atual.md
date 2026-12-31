# Conhecimento atual: iOS
<!-- dev-flow:conhecimento revisado_em=2026-12-31 produtos=ios -->

> Parte volátil da stack, separada do método (a skill). A tabela de versões é gerada por `scripts/atualizar_conhecimento.py` no repositório do dev-flow; as mudanças a observar entram pela revisão periódica (skill `atualizar-conhecimento`), sempre com aprovação humana. Antes de usar qualquer item, siga o procedimento *projeto primeiro* (`referencias/conhecimento.md` do plugin `fluxo`): a versão do projeto manda.

## Fontes oficiais
- https://developer.apple.com/news/upcoming-requirements/ (exigências da App Store, com data)
- https://developer.apple.com/support/xcode/ (Xcode, Swift e SDK de cada versão)
- https://www.swift.org/blog/ (versões do Swift)
- https://developer.apple.com/app-store/review/guidelines/
- https://support.apple.com/100100 (atualizações de segurança)
- https://endoflife.date/ios (suporte e fim de vida; fonte da tabela abaixo)

## Versões
<!-- versoes:inicio -->
Gerado em 2026-12-31 por `scripts/atualizar_conhecimento.py` a partir de endoflife.date (ciclos com suporte e os 2 últimos sem suporte). Não editar à mão.

| Produto | Ciclo | Situação | Lançado | Suporte ativo até | Fim de suporte | Última |
| --- | --- | --- | --- | --- | --- | --- |
| ios | 27 | suportado | 2026-09-14 | sim | — | 27.3.1 |
| ios | 26 | suporte ativo encerrado | 2025-09-15 | 2026-09-14 | — | 26.7.4 |
| ios | 18 | suporte ativo encerrado | 2024-09-16 | 2025-09-15 | — | 18.7.13 |
| ios | 16 | suporte ativo encerrado | 2022-09-12 | 2023-09-18 | — | 16.7.16 |
| ios | 15 | suporte ativo encerrado | 2021-09-20 | 2022-09-12 | — | 15.8.8 |
| ios | 17 | sem suporte | 2023-09-18 | 2024-09-16 | 2025-05-13 | 17.7.7 |
| ios | 14 | sem suporte | 2020-09-16 | 2021-09-20 | 2021-10-26 | 14.8.1 |
<!-- versoes:fim -->

## O que acompanhar
- SDK e Xcode mínimos para enviar à App Store: mudam todo ano e atingem o CI.
- Versão mínima do app: a tabela diz o que a Apple ainda mantém; o que cortar é decisão do produto, com os dados de uso.
- Swift e Xcode não têm ciclos no endoflife.date: conferir nas fontes acima.

## Mudanças a observar
- 31/12/2026: app enviado ao App Store Connect precisa ser compilado com Xcode 26 ou mais novo e SDK do iOS 26, e ter como alvo o iOS 13 ou mais novo. Fonte: https://developer.apple.com/news/upcoming-requirements/
- 31/12/2026: uso de certas APIs, inclusive por SDK de terceiros, exige motivo aprovado no manifesto de privacidade. Fonte: https://developer.apple.com/documentation/bundleresources/privacy-manifest-files
