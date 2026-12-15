// Busca no cliente, sem fetch e sem dependências (ADR 0004).
// - O índice (<idioma>/busca-indice.js, window.BUSCA_INDICE=[{t,u,s,x}]) só é carregado no primeiro foco do campo.
// - Normalização: minúsculas, sem acento, termos [a-z0-9]+ (a mesma de slug() em scripts/markdown_site.py).
// - Todos os termos precisam casar como prefixo de palavra; título pesa 10, texto 1; empate: mais ocorrências.
// - Resultado é uma lista de links comuns (Tab, setas ou comando de voz), montada com textContent.
// - Atalhos: Ctrl+K (Cmd+K no Mac) leva ao campo; Esc fecha os resultados. Sem atalho de tecla única: ele
//   dispara sem querer com ditado e comando de voz (WCAG 2.1.4).
(function () {
  "use strict";
  var MAXIMO = 12;

  function termos(texto) {
    return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().match(/[a-z0-9]+/g) || [];
  }
  function contar(palavras, termo) {
    var n = 0;
    for (var i = 0; i < palavras.length; i++) if (palavras[i].indexOf(termo) === 0) n++;
    return n;
  }
  function preparar(indice) {
    return indice.map(function (p) { return { pagina: p, titulo: termos(p.t), texto: termos(p.x) }; });
  }
  function trecho(texto, procurados) {  // ~30 palavras em volta da primeira que casa
    var palavras = texto.split(/\s+/), alvo = -1;
    for (var i = 0; i < palavras.length && alvo < 0; i++) {
      var partes = termos(palavras[i]);
      if (procurados.some(function (t) { return contar(partes, t) > 0; })) alvo = i;
    }
    var inicio = Math.max(0, alvo - 8), fim = inicio + 30;
    return (inicio > 0 ? "… " : "") + palavras.slice(inicio, fim).join(" ") + (fim < palavras.length ? " …" : "");
  }
  function buscar(preparado, consulta) {  // {total, itens}: todos contam, só os MAXIMO primeiros ganham trecho
    var procurados = termos(consulta);
    if (!procurados.length) return { total: 0, itens: [] };
    var achados = [];
    preparado.forEach(function (item) {
      var peso = 0, vezes = 0;
      for (var i = 0; i < procurados.length; i++) {
        var noTitulo = contar(item.titulo, procurados[i]), noTexto = contar(item.texto, procurados[i]);
        if (!noTitulo && !noTexto) return;
        peso += (noTitulo ? 10 : 0) + (noTexto ? 1 : 0);
        vezes += noTexto;
      }
      achados.push({ pagina: item.pagina, peso: peso, vezes: vezes });
    });
    achados.sort(function (a, b) { return b.peso - a.peso || b.vezes - a.vezes; });
    return { total: achados.length, itens: achados.slice(0, MAXIMO).map(function (a) {
      return { t: a.pagina.t, u: a.pagina.u, s: a.pagina.s, trecho: trecho(a.pagina.x, procurados) };
    }) };
  }

  if (typeof module !== "undefined" && module.exports) {  // testes com node
    module.exports = { termos: termos, preparar: preparar, buscar: buscar };
    return;
  }

  var caixa = document.querySelector(".busca");
  if (!caixa) return;
  var campo = caixa.querySelector("input");
  var painel = caixa.querySelector(".busca-painel");
  var estado = caixa.querySelector(".busca-estado");
  var anuncio = caixa.querySelector("[role=status]");  // sempre na página: região viva escondida não é anunciada
  var lista = caixa.querySelector("ul");
  var preparado = null, pedido = false, falhou = false;
  document.documentElement.classList.add("js-busca");  // o CSS só mostra o campo depois daqui

  function carregar() {
    if (pedido) return;
    pedido = true;
    falhou = false;
    var script = document.createElement("script");
    script.src = caixa.getAttribute("data-indice");
    script.onload = function () { preparado = preparar(window.BUSCA_INDICE || []); mostrar(); };
    script.onerror = function () { pedido = false; falhou = true; script.remove(); mostrar(); };  // nova tentativa no próximo foco
    document.head.appendChild(script);
  }
  function abrir(sim) { painel.hidden = !sim; }
  function dizer(texto) { estado.textContent = texto; anuncio.textContent = texto; }
  function mostrar() {
    lista.textContent = "";
    if (!campo.value.trim()) { dizer(""); abrir(false); return; }
    abrir(true);
    if (!preparado) { dizer(caixa.getAttribute(falhou ? "data-erro" : "data-carregando")); return; }  // onload chama de novo
    var achados = buscar(preparado, campo.value);
    dizer(!achados.total ? caixa.getAttribute("data-vazio")
      : caixa.getAttribute(achados.total > MAXIMO ? "data-achados-corte" : "data-achados")
        .replace("{n}", achados.total).replace("{m}", MAXIMO));
    var base = caixa.getAttribute("data-base");
    achados.itens.forEach(function (a) {
      var li = document.createElement("li"), link = document.createElement("a");
      var titulo = document.createElement("strong"), secao = document.createElement("span"), texto = document.createElement("span");
      link.href = base + a.u;
      titulo.textContent = a.t;
      secao.className = "busca-secao";
      secao.textContent = a.s;
      texto.className = "busca-trecho";
      texto.textContent = a.trecho;
      link.append(titulo, " ", secao, " ", texto);
      li.appendChild(link);
      lista.appendChild(li);
    });
  }

  campo.addEventListener("focus", function () { carregar(); if (campo.value.trim()) mostrar(); });
  campo.addEventListener("input", function () { if (!falhou) carregar(); mostrar(); });
  caixa.addEventListener("keydown", function (ev) {
    var links = Array.prototype.slice.call(lista.querySelectorAll("a"));
    var pos = links.indexOf(document.activeElement);
    if (ev.key === "Escape" && !painel.hidden) {
      ev.preventDefault();
      campo.focus();
      abrir(false);
    } else if (ev.key === "ArrowDown" && !painel.hidden && links.length) {
      ev.preventDefault();
      links[Math.min(pos + 1, links.length - 1)].focus();
    } else if (ev.key === "ArrowUp" && pos >= 0) {
      ev.preventDefault();
      (pos ? links[pos - 1] : campo).focus();
    } else if (ev.key === "Enter" && document.activeElement === campo && !painel.hidden && links.length) {
      ev.preventDefault();
      links[0].click();
    }
  });
  document.addEventListener("click", function (ev) { if (!caixa.contains(ev.target)) abrir(false); });
  caixa.addEventListener("focusout", function (ev) {
    if (ev.relatedTarget && !caixa.contains(ev.relatedTarget)) abrir(false);
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key.toLowerCase() !== "k" || !(ev.ctrlKey || ev.metaKey) || ev.altKey || ev.shiftKey) return;
    ev.preventDefault();
    campo.focus();
  });
})();
