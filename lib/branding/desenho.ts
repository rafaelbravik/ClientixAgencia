/**
 * Desenho vetorial da marca do Clientix.
 *
 * O símbolo é uma letra C geométrica com um módulo quadrado destacado. A arte
 * vive em código para que a tela e os ícones usem a mesma forma e as cores do
 * tema, sem servir um logo fixo para instalações com marca própria.
 */
export const SIMBOLO = {
  viewBox: "0 0 216 216",
  transform: "translate(0 0)",
  d: "M177 43H98a65 65 0 1 0 0 130h79v-32H98a33 33 0 1 1 0-66h79z",
  modulo: { x: 145, y: 115, width: 34, height: 34, rx: 4 },
} as const;

/** Logotipo responsivo para Clientix Agência. */
export const LOGOTIPO = {
  viewBox: "0 0 600 216",
  proporcao: 600 / 216,
  simbolo: {
    transform: "translate(8 7) scale(0.92)",
    d: SIMBOLO.d,
    modulo: SIMBOLO.modulo,
  },
} as const;

/** Cores da marca por tema. */
export const CORES_DA_MARCA = {
  claro: { simbolo: "#506d48", nome: "#1c1a16", sufixo: "#5d594f" },
  escuro: { simbolo: "#82a077", nome: "#f5f4ef", sufixo: "#8e8b7f" },
} as const;
