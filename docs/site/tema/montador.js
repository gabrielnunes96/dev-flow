// Montador de instalação (página "Comece aqui"): das opções marcadas saem os comandos de instalação, o começo do
// perfil (.claude/projeto.json) e o .claude/settings.json do time. As opções vêm prontas no HTML, geradas do catálogo.
(function () {
  "use strict";
  var REPO = "gabrielnunes96/dev-flow";

  function montar(stacks, provedor, extras) {  // nomes de plugins extras; stacks sem o prefixo stack-
    var plugins = ["fluxo"].concat(stacks.map(function (s) { return "stack-" + s; }));
    if (provedor !== "nenhum") plugins.push(provedor);
    plugins = plugins.concat(extras);

    var perfil = { nome: "meu-projeto", stacks: stacks.length ? stacks : ["outra"] };
    if (extras.indexOf("azure-boards") >= 0) {
      perfil.rastreador = { tipo: "azure-boards", org: "https://dev.azure.com/minha-organizacao", projeto: "MeuProjeto" };
    }
    perfil.ci = { provedor: provedor };
    if (provedor !== "nenhum") perfil.ci.ambientes = ["dev", "hml", "prd"];
    var infra = {};
    if (stacks.indexOf("kubernetes") >= 0) infra.execucao = ["kubernetes"];
    if (stacks.indexOf("terraform") >= 0) infra.iac = "infra/terraform";
    if (Object.keys(infra).length) perfil.infra = infra;

    var ligados = {};
    plugins.forEach(function (p) { ligados[p + "@dev-flow"] = true; });
    var settings = {
      extraKnownMarketplaces: { "dev-flow": { source: { source: "github", repo: REPO } } },
      enabledPlugins: ligados
    };
    return {
      comandos: ["claude plugin marketplace add " + REPO].concat(plugins.map(function (p) {
        return "claude plugin install " + p + "@dev-flow";
      })).join("\n"),
      perfil: JSON.stringify(perfil, null, 2),
      settings: JSON.stringify(settings, null, 2)
    };
  }

  if (typeof module !== "undefined" && module.exports) {  // testes com node
    module.exports = { montar: montar };
    return;
  }

  var form = document.querySelector(".montador form");
  if (!form) return;
  function marcados(nome) {
    return Array.prototype.map.call(form.querySelectorAll('input[name="' + nome + '"]:checked'), function (i) { return i.value; });
  }
  var aviso = document.getElementById("aviso");
  function atualizar(ev) {
    var saida = montar(marcados("stack"), form.elements.ci.value, marcados("extra"));
    Object.keys(saida).forEach(function (k) {
      document.getElementById("montador-" + k).querySelector("code").textContent = saida[k];
    });
    if (ev && aviso) aviso.textContent = form.getAttribute("data-atualizado") + " " + saida.comandos.split("\n").length;
    window.dispatchEvent(new Event("resize"));  // site.js reavalia quais blocos rolam
  }
  form.addEventListener("submit", function (ev) { ev.preventDefault(); });
  form.addEventListener("change", atualizar);
  document.documentElement.classList.add("js-montador");  // o CSS só mostra o montador depois daqui
  atualizar();
})();
