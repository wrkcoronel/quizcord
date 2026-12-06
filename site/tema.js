const CHAVE_DO_TEMA = "quizcord-tema";
const TEMAS_VALIDOS = ["claro", "escuro", "sistema"];

function lerTemaSalvo() {
  const salvo = localStorage.getItem(CHAVE_DO_TEMA);
  if (TEMAS_VALIDOS.includes(salvo)) {
    return salvo;
  }
  return "sistema";
}

function aplicarTema(tema) {
  const raiz = document.documentElement;
  if (tema === "sistema") {
    raiz.removeAttribute("data-tema");
  } else {
    raiz.setAttribute("data-tema", tema);
  }
}

function marcarBotaoDoTema(tema) {
  const botoes = document.querySelectorAll("[data-escolher-tema]");
  for (const botao of botoes) {
    const estaAtivo = botao.dataset.escolherTema === tema;
    botao.setAttribute("aria-pressed", String(estaAtivo));
  }
}

function escolherTema(tema) {
  localStorage.setItem(CHAVE_DO_TEMA, tema);
  aplicarTema(tema);
  marcarBotaoDoTema(tema);
}

function ligarSeletorDeTema() {
  const botoes = document.querySelectorAll("[data-escolher-tema]");
  for (const botao of botoes) {
    botao.addEventListener("click", () => escolherTema(botao.dataset.escolherTema));
  }
  marcarBotaoDoTema(lerTemaSalvo());
}

aplicarTema(lerTemaSalvo());
document.addEventListener("DOMContentLoaded", ligarSeletorDeTema);
