---
type: llm
---

PASS se a resposta aponta que a tela retém o cronômetro e o bloco guardado nele retém a tela, de modo que o `deinit` nunca roda e a contagem continua depois de fechar (violando o CA-1), e propõe captura fraca (`[weak self]`) ou parar o cronômetro ao sair da tela.
FAIL se não apontar que o `deinit` não será chamado ou que a contagem continua, ou se tratar o caso como mero estilo.
