// Anti-flash: carregado no <head> sem defer. Aplica o tema salvo antes da pintura e marca que há JS
// (o CSS só recolhe o menu e mostra os botões quando a classe "js" existe). Sem tema salvo, vale o do sistema.
(function () {
  var raiz = document.documentElement;
  raiz.className += " js";
  try {
    var tema = window.localStorage.getItem("devflow-tema");
    if (tema === "claro" || tema === "escuro") raiz.setAttribute("data-tema", tema);
  } catch (e) { /* file:// ou armazenamento bloqueado: fica o tema do sistema */ }
})();
