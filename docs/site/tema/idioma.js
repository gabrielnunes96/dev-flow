// Página raiz: leva ao idioma do navegador; sem JS, os dois links continuam visíveis.
(function () {
  var idioma = (navigator.language || "").toLowerCase().indexOf("pt") === 0 ? "pt-BR" : "en";
  if (location.pathname.slice(-1) === "/" || /\/index\.html$/.test(location.pathname)) {
    location.replace(idioma + "/index.html");
  }
})();
