# Insumos da demanda site-e-guias (respostas do mantenedor, 14/12/2026)

Detalhes da VM ficam fora do repositório (público): só o que o desenho precisa está aqui.

## About (D-1)
Fonte: portfólio (`gabrielnunes96/resume-gabriel`) e LinkedIn (https://www.linkedin.com/in/gabriel-nunes-304024126/).
O texto do site deve sair desses dados, sem inventar nada.

- Nome de exibição: Gabriel Nunes Campos
- Papel: desenvolvedor back-end .NET, com foco em meios de pagamento e DevOps; Belo Horizonte, trabalho remoto.
- Trajetória (B2 Pagamentos): trainee (abr/2022) → júnior (mai/2024) → pleno (mar/2025 até hoje).
- Destaques: migração do robô de disputas do SDK da Mastercard para a API de bandeira interna (22 operações, 530+ testes);
  POC de conciliação Visa/Mastercard (8–10h → 3–5h por dia, 50k–100k registros/dia; participação, não liderança).
- Projetos públicos: dev-flow, ToFalany (app desktop de texto, voz, vídeo e tela com servidor próprio), CustomersService.
- Links: GitHub https://github.com/gabrielnunes96 · LinkedIn acima · portfólio publicado pelo GitHub Pages do
  `resume-gabriel`: https://gabrielnunes96.github.io/resume-gabriel/ (confirmado).
- Foto: a enviada pelo mantenedor, sem metadados, movida na T9 para `docs/site/midia/autor.jpg`. A `foto-portfolio.jpg`
  (a do portfólio) não é usada pelo site.

## Acessibilidade
Requisito do mantenedor: acessibilidade de verdade, não só formal — o site precisa funcionar bem por teclado e por
comando de voz (alvos grandes, rótulos visíveis iguais ao nome acessível, nada que dependa de gesto fino ou de mouse).

## Vídeo (D-2)
- `apresentacao.mp4`: o vídeo do LinkedIn (1138×640, 3min04, 5,6 MB), feito com o plugin `video` do próprio dev-flow;
  sem metadados além do encoder.
- `apresentacao.pt-BR.vtt`: legenda gerada junto com o vídeo (mesma duração). Não há legenda em inglês ainda.
- Decisão da técnica: o `.mp4` entra no Git em `docs/site/midia/` (teto de 15 MB).
- Na T5 o vídeo e a legenda foram movidos para `docs/site/midia/`, com o pôster `apresentacao.jpg` (quadro do próprio vídeo, sem metadados).

## Servidor (D-3 e D-4)
- Ubuntu 24.04 aarch64. Já existe um Caddy em contêiner ocupando 80/443 para outra aplicação do mantenedor.
- Consequência: variante **b** da ADR 0007 — o site entra como mais um bloco de site nesse Caddy, servindo
  `/srv/dev-flow-site` montada no contêiner como somente leitura; o deploy faz rsync para essa pasta.
  Mexer no Caddyfile e no compose da outra aplicação é feito pelo humano.
- Domínio do site (D-3, decidido em 14/12): `devflow-docs.duckdns.org`, criado no DuckDNS e já resolvendo para a VM
  (`devflow` e `dev-flow` já resolvem para outros IPs). O mantenedor cria o nome em duckdns.org e o aponta para o IP
  da VM; a VM não atualiza IP sozinha (`vm.sh dominio` roda à mão), então o IP fica fixo. No Caddyfile vira um
  bloco próprio, separado do `{$DOMINIO}` do ToFalany.
