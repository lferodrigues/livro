/* Vozes, Memórias e Afetos — livro digital folheável
   Usa a biblioteca StPageFlip (MIT) para a virada de página. */
(function () {
  "use strict";

  var DADOS = window.LIVRO;
  var TOTAL = DADOS.totalPaginas;
  var RAZAO = DADOS.proporcao[0] / DADOS.proporcao[1]; // largura / altura de uma página
  var CHAVE = "vozes-memorias-afetos:pagina";

  var $ = function (s) { return document.querySelector(s); };
  var livroEl = $("#livro");
  var mesa = $("#mesa");
  var barra = $("#barra");
  var indicador = $("#indicador");
  var pageFlip = null;
  var tamanho = "sm";
  var paisagem = true;
  var imagens = [];

  function caminho(n, t) {
    return "paginas/" + t + "/" + String(n).padStart(3, "0") + ".webp";
  }

  function capituloDa(n) {
    var atual = null;
    DADOS.capitulos.forEach(function (c) { if (c.pagina <= n) atual = c; });
    return atual;
  }

  function nomePagina(n) {
    if (n === 1) return "Capa";
    if (n === TOTAL) return "Contracapa";
    return "Página " + n;
  }

  /* ---------- monta as páginas */
  for (var i = 1; i <= TOTAL; i++) {
    var p = document.createElement("div");
    p.className = "pagina";
    if (i === 1 || i === TOTAL) p.setAttribute("data-density", "hard");
    p.setAttribute("role", "img");
    var img = document.createElement("img");
    img.alt = "";
    img.decoding = "async";
    img.dataset.n = i;
    p.appendChild(img);
    imagens.push(img);
    var cap = capituloDa(i);
    var rotulo = nomePagina(i) + (cap && i !== TOTAL ? " — Capítulo " + String(cap.numero).padStart(2, "0") + ", " + cap.autora : "");
    p.setAttribute("aria-label", rotulo);
    if (DADOS.textos[i - 1]) {
      var t = document.createElement("div");
      t.className = "so-leitor";
      t.textContent = DADOS.textos[i - 1];
      p.appendChild(t);
    }
    livroEl.appendChild(p);
  }

  function carregar(n) {
    if (n < 1 || n > TOTAL) return;
    var img = imagens[n - 1];
    var src = caminho(n, tamanho);
    if (img.dataset.src === src) return;
    if (img.dataset.src && img.dataset.t === "lg" && tamanho === "sm") return; // nunca piora a qualidade
    img.dataset.src = src;
    img.dataset.t = tamanho;
    img.src = src;
  }

  function carregarVizinhas(idx) {
    var n = idx + 1;
    for (var k = n - 3; k <= n + 6; k++) carregar(k);
  }

  /* ---------- tamanho do livro na tela */
  function medir() {
    var W = mesa.clientWidth;
    var H = mesa.clientHeight;
    paisagem = W / H > 1.05 && W >= 560;
    var largura = paisagem ? Math.min(W, 2 * H * RAZAO) : Math.min(W, H * RAZAO);
    largura = Math.max(200, Math.floor(largura));
    livroEl.style.width = largura + "px";
    livroEl.style.maxWidth = "none";
    livroEl.style.minWidth = "0";
    livroEl.style.minHeight = "0";
    var larguraPagina = paisagem ? largura / 2 : largura;
    var novoTamanho = larguraPagina * (window.devicePixelRatio || 1) > 820 ? "lg" : "sm";
    if (novoTamanho !== tamanho) {
      tamanho = novoTamanho;
      if (pageFlip) carregarVizinhas(pageFlip.getCurrentPageIndex());
    }
    return largura;
  }

  function ajustar() {
    var largura = medir();
    if (pageFlip) {
      var s = pageFlip.getSettings();
      s.minWidth = paisagem ? 50 : largura; // força uma página só quando a tela é "em pé"
    }
  }
  // registrado antes do PageFlip para rodar antes do redimensionamento interno dele
  window.addEventListener("resize", ajustar);

  /* ---------- página inicial: link (#pagina=12) ou última lida */
  function paginaDoLink() {
    var m = /pagina=(\d+)/.exec(location.hash);
    return m ? Math.min(TOTAL, Math.max(1, parseInt(m[1], 10))) : null;
  }
  var inicial = paginaDoLink();
  if (!inicial) {
    try { inicial = parseInt(localStorage.getItem(CHAVE), 10) || 1; } catch (e) { inicial = 1; }
  }

  var largura = medir();
  carregarVizinhas(inicial - 1);
  carregar(1);

  pageFlip = new St.PageFlip(livroEl, {
    width: 595,
    height: 842,
    size: "stretch",
    minWidth: paisagem ? 50 : largura,
    maxWidth: 3000,
    minHeight: 50,
    maxHeight: 5000,
    autoSize: true,
    showCover: true,
    usePortrait: true,
    startPage: inicial - 1,
    drawShadow: true,
    maxShadowOpacity: 0.45,
    flippingTime: 750,
    mobileScrollSupport: false,
    swipeDistance: 25,
    showPageCorners: true,
    disableFlipByClick: false
  });
  pageFlip.loadFromHTML(document.querySelectorAll("#livro .pagina"));
  medir(); // o PageFlip define largura 100% ao montar a interface; reaplica a medida calculada
  pageFlip.update();

  /* ---------- interface */
  function paginasVisiveis() {
    var idx = pageFlip.getCurrentPageIndex();
    var n = idx + 1;
    if (pageFlip.getOrientation() !== "landscape" || n === 1 || n === TOTAL) return [n];
    if (n % 2 === 1) n -= 1; // pares à esquerda: (2,3), (4,5)…
    return n + 1 <= TOTAL - 1 ? [n, n + 1] : [n];
  }

  function textoIndicador(vis) {
    var base;
    if (vis.length === 2) base = "Páginas <b>" + vis[0] + "–" + vis[1] + "</b> de " + TOTAL;
    else if (vis[0] === 1) base = "<b>Capa</b>";
    else if (vis[0] === TOTAL) base = "<b>Contracapa</b>";
    else base = "Página <b>" + vis[0] + "</b> de " + TOTAL;
    return base;
  }

  function atualizar() {
    var idx = pageFlip.getCurrentPageIndex();
    var n = idx + 1;
    var vis = paginasVisiveis();
    indicador.innerHTML = textoIndicador(vis);
    barra.value = vis[0];
    barra.style.setProperty("--progresso", ((vis[0] - 1) / (TOTAL - 1)) * 100 + "%");
    $("#anterior").disabled = n <= 1;
    $("#proxima").disabled = vis[vis.length - 1] >= TOTAL;
    carregarVizinhas(idx);
    try { localStorage.setItem(CHAVE, String(n)); } catch (e) {}
    if (history.replaceState) history.replaceState(null, "", n > 1 ? "#pagina=" + n : location.pathname + location.search);
    var cap = capituloDa(vis[vis.length - 1]);
    document.querySelectorAll(".lista-capitulos button").forEach(function (b) {
      b.setAttribute("aria-current", cap && +b.dataset.pagina === cap.pagina ? "true" : "false");
    });
  }

  pageFlip.on("init", function () {
    atualizar();
    var primeira = imagens[pageFlip.getCurrentPageIndex()];
    var revelar = function () {
      livroEl.classList.add("pronto");
      $("#carregando").classList.add("some");
    };
    if (primeira.complete) revelar(); else { primeira.addEventListener("load", revelar); setTimeout(revelar, 2500); }
  });
  pageFlip.on("flip", atualizar);
  pageFlip.on("changeOrientation", function () { ajustar(); atualizar(); });

  function ir(n) {
    n = Math.min(TOTAL, Math.max(1, n));
    carregarVizinhas(n - 1);
    var atual = pageFlip.getCurrentPageIndex() + 1;
    if (Math.abs(n - atual) <= 2) pageFlip.flip(n - 1);
    else { pageFlip.turnToPage(n - 1); atualizar(); }
  }

  $("#anterior").addEventListener("click", function () { pageFlip.flipPrev(); });
  $("#proxima").addEventListener("click", function () { pageFlip.flipNext(); });
  $("#anterior2").addEventListener("click", function () { pageFlip.flipPrev(); });
  $("#proxima2").addEventListener("click", function () { pageFlip.flipNext(); });
  $("#inicio").addEventListener("click", function () { ir(1); });

  barra.max = TOTAL;
  barra.addEventListener("input", function () {
    var v = +barra.value;
    indicador.innerHTML = nomePagina(v).replace(/(\d+)/, "<b>$1</b>") + (v > 1 && v < TOTAL ? " de " + TOTAL : "");
    barra.style.setProperty("--progresso", ((v - 1) / (TOTAL - 1)) * 100 + "%");
  });
  barra.addEventListener("change", function () { ir(+barra.value); });

  window.addEventListener("hashchange", function () {
    var n = paginaDoLink();
    if (n && n !== pageFlip.getCurrentPageIndex() + 1) ir(n);
  });

  /* ---------- sumário */
  var lista = $("#lista-capitulos");
  var entradas = [{ numero: null, autora: "Apresentação Editorial", pagina: 3 }].concat(DADOS.capitulos);
  entradas.forEach(function (c) {
    var li = document.createElement("li");
    var b = document.createElement("button");
    b.type = "button";
    b.dataset.pagina = c.pagina;
    b.innerHTML =
      '<span class="num">' + (c.numero ? String(c.numero).padStart(2, "0") : "·") + "</span>" +
      '<span class="nome">' + (c.numero ? '<span class="rotulo">Capítulo ' + String(c.numero).padStart(2, "0") + "</span>" : '<span class="rotulo">Abertura</span>') +
      c.autora + "</span>" +
      '<span class="pag">p. ' + c.pagina + "</span>";
    b.addEventListener("click", function () { fecharTudo(); ir(c.pagina); });
    li.appendChild(b);
    lista.appendChild(li);
  });

  /* ---------- gaveta, janelas e lupa */
  var veu = document.createElement("div");
  veu.className = "veu";
  document.body.appendChild(veu);
  var ultimoFoco = null;

  function abrir(id) {
    fecharTudo(true);
    var el = document.getElementById(id);
    ultimoFoco = document.activeElement;
    el.hidden = false;
    if (el.classList.contains("gaveta")) {
      veu.classList.add("ativo");
      requestAnimationFrame(function () { el.classList.add("aberta"); });
    }
    var foco = el.querySelector("[aria-current='true']") || el.querySelector("button, a");
    if (foco) setTimeout(function () { foco.focus(); }, 60);
  }

  function fecharTudo(semFoco) {
    var algum = false;
    document.querySelectorAll(".janela, .lupa").forEach(function (j) { if (!j.hidden) { j.hidden = true; algum = true; } });
    var g = $("#sumario");
    if (!g.hidden) {
      algum = true;
      g.classList.remove("aberta");
      setTimeout(function () { if (!g.classList.contains("aberta")) g.hidden = true; }, 330);
    }
    veu.classList.remove("ativo");
    $("#lupa").classList.remove("ampliada");
    if (algum && !semFoco && ultimoFoco) ultimoFoco.focus();
    return algum;
  }

  document.querySelectorAll("[data-abre]").forEach(function (b) {
    b.addEventListener("click", function () { abrir(b.dataset.abre); });
  });
  document.querySelectorAll("[data-fecha]").forEach(function (b) {
    b.addEventListener("click", function () { fecharTudo(); });
  });
  veu.addEventListener("click", function () { fecharTudo(); });
  document.querySelectorAll(".janela").forEach(function (j) {
    j.addEventListener("click", function (e) { if (e.target === j) fecharTudo(); });
  });

  function abrirLupa() {
    var vis = paginasVisiveis();
    var area = $("#lupa-paginas");
    area.innerHTML = "";
    area.classList.toggle("dupla", vis.length === 2);
    vis.forEach(function (n) {
      var im = document.createElement("img");
      im.src = caminho(n, "lg");
      im.alt = nomePagina(n) + " ampliada";
      area.appendChild(im);
    });
    $("#lupa-titulo").textContent = vis.length === 2 ? "Páginas " + vis[0] + "–" + vis[1] : nomePagina(vis[0]);
    abrir("lupa");
    $("#lupa-area").scrollTo(0, 0);
  }
  $("#zoom").addEventListener("click", abrirLupa);
  $("#lupa-paginas").addEventListener("click", function (e) {
    if (e.target.tagName !== "IMG") return;
    var lupa = $("#lupa");
    var areaEl = $("#lupa-area");
    var r = e.target.getBoundingClientRect();
    var fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
    var alvo = e.target;
    lupa.classList.toggle("ampliada");
    if (lupa.classList.contains("ampliada")) {
      var r2 = alvo.getBoundingClientRect(), a = areaEl.getBoundingClientRect();
      areaEl.scrollLeft += r2.left - a.left + fx * r2.width - a.width / 2;
      areaEl.scrollTop += r2.top - a.top + fy * r2.height - a.height / 2;
    }
  });

  /* ---------- tela cheia */
  var btnTela = $("#telacheia");
  if (!document.documentElement.requestFullscreen) btnTela.style.display = "none";
  btnTela.addEventListener("click", function () {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen().catch(function () {});
  });

  /* ---------- teclado */
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { if (fecharTudo()) e.preventDefault(); return; }
    var aberto = document.querySelector(".janela:not([hidden]), .lupa:not([hidden])") || !$("#sumario").hidden;
    if (aberto || e.target === barra || e.altKey || e.ctrlKey || e.metaKey) return;
    switch (e.key) {
      case "ArrowRight": case "PageDown": pageFlip.flipNext(); break;
      case "ArrowLeft": case "PageUp": pageFlip.flipPrev(); break;
      case "Home": ir(1); break;
      case "End": ir(TOTAL); break;
      default: return;
    }
    e.preventDefault();
  });
})();
