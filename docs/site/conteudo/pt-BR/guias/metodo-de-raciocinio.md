---
titulo: Método de raciocínio
descricao: A sequência de perguntas que implementar, revisar, testar e depurar seguem no dev-flow.
secao: Guias
ordem: 9
tipo: guia
---
Implementar, revisar, testar e depurar seguem o mesmo método, escrito em [raciocinio.md](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md). A qualidade não depende de o modelo lembrar de pensar nisso.

- **Modelar antes de mexer.** Entrada, transformação e saída numa frase. Onde há estado e quem mais escreve nele. Onde estão as fronteiras de confiança.
- **Contrato de cada unidade.** Pré-condição, pós-condição, invariante e o que acontece no erro. O que você não consegue escrever é critério faltando.
- **Casos de borda.** Cardinalidade (nenhum, um, muitos, o máximo mais um), ausência, números, texto, tempo e fuso, ordem, concorrência, falha parcial, dependência fora do ar, permissão e volume.
- **Custo.** A complexidade do caminho principal. Uma ida ao banco ou à rede custa mais que milhares de operações em memória. Consulta dentro de laço e tudo em memória são os suspeitos de sempre. Otimizar só com número na mão.
- **Execução simulada.** Caminho feliz, uma borda e um erro, percorridos com os valores. Diferença do esperado é bug antes de existir.
- **Depurar por hipóteses.** Reproduzir, observar o literal, listar hipóteses, derrubar a mais barata primeiro, achar a causa raiz e provar com teste.
- **Decidir entre alternativas.** Pelo menos duas opções reais, com critério e motivo. Na dúvida, a mais simples e a mais fácil de reverter.
- **Sem overengineering.** O menor código que atende os critérios, no padrão do projeto. Teste rápido: se eu apagar isto, qual critério falha? Veja [Simplicidade](../principios/simplicidade.md).

## Antes de dizer “pronto”

1. Cada critério tem um teste que falharia se o critério quebrasse.
2. Build, lint e testes verdes *nesta* execução.
3. Validação no ambiente feita, ou registrada como pendente com o motivo.
4. Dito o que não foi verificado.
