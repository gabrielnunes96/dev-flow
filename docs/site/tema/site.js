// Comportamentos do site, sem dependências e sem script inline (CSP script-src 'self').
// - Botão de tema: alterna claro/escuro e persiste em localStorage "devflow-tema". Escolher o mesmo
//   tema do sistema apaga a escolha (volta a seguir o sistema).
// - Menu: em telas < 64rem o menu lateral recolhe; o botão controla com aria-expanded. Sem JS, menu sempre aberto.
//   Em telas largas, a rolagem do menu começa na página atual.
// - Blocos de código ganham o botão de copiar.
// - Faixa do fluxo (home): o trilho se desenha uma vez, quando entra na tela; o movimento em si está no estilo.css.
// - Blocos de código e tabelas com rolagem horizontal ganham tabindex para rolar pelo teclado.
(function () {
  "use strict";
  var raiz = document.documentElement;
  var CHAVE = "devflow-tema";
  var escuroSistema = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  var largo = window.matchMedia ? window.matchMedia("(min-width: 64rem)") : null;
  var reduzido = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;

  function sistema() { return escuroSistema && escuroSistema.matches ? "escuro" : "claro"; }
  function atual() { return raiz.getAttribute("data-tema") || sistema(); }
  function salvar(valor) {
    try {
      if (valor) window.localStorage.setItem(CHAVE, valor); else window.localStorage.removeItem(CHAVE);
    } catch (e) { /* file:// sem armazenamento: vale só nesta página */ }
  }

  // ---------- tema ----------
  var botaoTema = document.querySelector(".botao-tema");
  function refletirTema() {
    if (botaoTema) botaoTema.setAttribute("aria-pressed", atual() === "escuro" ? "true" : "false");
  }
  if (botaoTema) {
    botaoTema.addEventListener("click", function () {
      var novo = atual() === "escuro" ? "claro" : "escuro";
      if (novo === sistema()) {
        raiz.removeAttribute("data-tema");
        salvar(null);
      } else {
        raiz.setAttribute("data-tema", novo);
        salvar(novo);
      }
      refletirTema();
    });
    if (escuroSistema && escuroSistema.addEventListener) escuroSistema.addEventListener("change", refletirTema);
    refletirTema();
  }

  // ---------- menu ----------
  var botaoMenu = document.querySelector(".botao-menu");
  var menu = botaoMenu && document.getElementById(botaoMenu.getAttribute("aria-controls"));
  function abrirMenu(aberto) {
    menu.classList.toggle("aberta", aberto);
    botaoMenu.setAttribute("aria-expanded", aberto ? "true" : "false");
  }
  if (botaoMenu && menu) {
    abrirMenu(false);
    raiz.classList.add("js-pronto");  // o CSS só recolhe o menu depois daqui: se este arquivo falhar, o menu fica aberto
    botaoMenu.addEventListener("click", function () {
      abrirMenu(botaoMenu.getAttribute("aria-expanded") !== "true");
    });
    document.addEventListener("keydown", function (ev) {  // Esc fecha com o foco no menu ou no botão
      var foco = document.activeElement;
      if ((ev.key === "Escape" || ev.key === "Esc") && !(largo && largo.matches) && menu.classList.contains("aberta")
          && (foco === botaoMenu || menu.contains(foco))) {
        abrirMenu(false);
        botaoMenu.focus();
      }
    });
  }

  // Menu lateral com rolagem própria: se a página atual ficou fora da vista, leva até ela (sem rolar a página)
  var itemAtual = menu && menu.querySelector('[aria-current="page"]');
  if (itemAtual && largo && largo.matches) {
    var caixaMenu = menu.getBoundingClientRect(), caixaItem = itemAtual.getBoundingClientRect();
    if (caixaItem.top < caixaMenu.top || caixaItem.bottom > caixaMenu.bottom) {
      menu.scrollTop += caixaItem.top - caixaMenu.top - (caixaMenu.height - caixaItem.height) / 2;
    }
  }

  // ---------- copiar blocos de código ----------
  var principal = document.querySelector("main");
  var rotuloCopiar = principal && principal.getAttribute("data-copiar");
  var aviso = document.getElementById("aviso");  // região viva da página, lida por leitor de tela
  function selecionar(alvo) {  // sem acesso à área de transferência: deixa o texto selecionado para Ctrl+C
    var faixa = document.createRange(), selecao = window.getSelection();
    faixa.selectNodeContents(alvo);
    selecao.removeAllRanges();
    selecao.addRange(faixa);
  }
  if (rotuloCopiar) {
    Array.prototype.forEach.call(principal.querySelectorAll("pre"), function (pre) {
      var caixa = document.createElement("div"), botao = document.createElement("button"), volta = null;
      caixa.className = "bloco-codigo";
      botao.type = "button";
      botao.className = "copiar";
      botao.textContent = rotuloCopiar;
      function avisar(atributo) {
        botao.textContent = principal.getAttribute(atributo);
        botao.classList.toggle("copiado", atributo === "data-copiado");
        if (aviso) aviso.textContent = botao.textContent;
        window.clearTimeout(volta);
        volta = window.setTimeout(function () {
          botao.textContent = rotuloCopiar;
          botao.classList.remove("copiado");
          if (aviso) aviso.textContent = "";
        }, 2000);
      }
      botao.addEventListener("click", function () {
        var falha = function () { selecionar(pre); avisar("data-selecionado"); };
        if (!navigator.clipboard) { falha(); return; }
        navigator.clipboard.writeText(pre.textContent.replace(/\n$/, "")).then(function () { avisar("data-copiado"); }, falha);
      });
      pre.parentNode.insertBefore(caixa, pre);
      caixa.append(botao, pre);
    });
  }

  // ---------- faixa do fluxo ----------
  var passos = document.querySelector(".passos");
  if (passos && window.IntersectionObserver && reduzido && !reduzido.matches) {
    new IntersectionObserver(function (entradas, observador) {
      var entrada = entradas[entradas.length - 1];
      if (entrada.isIntersecting) {
        passos.classList.remove("a-percorrer");
        passos.classList.add("percorrendo");
        observador.disconnect();
      } else if (entrada.boundingClientRect.top > 0) {
        passos.classList.add("a-percorrer");  // ainda abaixo da tela: só a linha do trilho espera
      } else {
        passos.classList.remove("a-percorrer");  // a leitura já passou daqui: fica pronto
        observador.disconnect();
      }
    }, { rootMargin: "0px 0px -20% 0px" }).observe(passos);
  }

  // ---------- rolagem horizontal acessível por teclado ----------
  var pendente = false;
  function marcarRolaveis() {
    pendente = false;
    var blocos = document.querySelectorAll("main pre, main .tabela");
    for (var i = 0; i < blocos.length; i++) {
      var b = blocos[i];
      if (b.scrollWidth > b.clientWidth + 1) {
        b.setAttribute("tabindex", "0");
        b.setAttribute("data-rola", "");
      } else if (b.hasAttribute("data-rola")) {
        b.removeAttribute("tabindex");
        b.removeAttribute("data-rola");
      }
    }
  }
  window.addEventListener("resize", function () {
    if (!pendente) { pendente = true; window.requestAnimationFrame(marcarRolaveis); }
  });
  marcarRolaveis();
})();
