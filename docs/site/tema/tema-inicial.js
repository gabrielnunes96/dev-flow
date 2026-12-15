// Anti-flash: carregado no <head> sem defer. Aplica o tema salvo antes da pintura e marca que há JS
// com a classe "js". Sem tema salvo, vale o do sistema.
// "js-espera" vale até os scripts com defer rodarem: o CSS já desenha o topo e o menu recolhido como vão ficar, sem
// empurrar a página. No DOMContentLoaded ela sai; se o site.js falhou, o menu volta a ficar aberto e os botões somem.
(function () {
  var raiz = document.documentElement;
  raiz.className += " js js-espera";
  document.addEventListener("DOMContentLoaded", function () { raiz.classList.remove("js-espera"); });
  try {
    var tema = window.localStorage.getItem("devflow-tema");
    if (tema === "claro" || tema === "escuro") raiz.setAttribute("data-tema", tema);
  } catch (e) { /* file:// ou armazenamento bloqueado: fica o tema do sistema */ }
})();
