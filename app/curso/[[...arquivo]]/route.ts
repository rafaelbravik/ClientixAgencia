import { notFound } from "next/navigation";
import { readFile } from "node:fs/promises";
import { join } from "node:path";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const DIRETORIO_DO_CURSO = join(process.cwd(), "curso", "site-publico", "curso");
const CABECALHOS_PUBLICOS = {
  "X-Content-Type-Options": "nosniff",
  "Cache-Control": "public, max-age=300, stale-while-revalidate=600",
};

type ContextoDaRota = {
  params: Promise<{ arquivo?: string[] }>;
};

function erroDeArquivoAusente(erro: unknown): boolean {
  return (
    typeof erro === "object" &&
    erro !== null &&
    "code" in erro &&
    erro.code === "ENOENT"
  );
}

export async function GET(_request: Request, { params }: ContextoDaRota): Promise<Response> {
  const { arquivo } = await params;
  const segmentos = arquivo ?? [];

  const ehPagina =
    segmentos.length === 0 || (segmentos.length === 1 && segmentos[0] === "index.html");
  const nomeDaCaptura =
    segmentos.length === 2 &&
    segmentos[0] === "course-capturas" &&
    typeof segmentos[1] === "string" &&
    /^[A-Za-z0-9_-]+\.jpg$/.test(segmentos[1])
      ? segmentos[1]
      : null;
  const ehIconeDaMarca = segmentos.length === 1 && segmentos[0] === "clientix-icon.png";

  let caminho = join(DIRETORIO_DO_CURSO, "index.html");
  if (ehIconeDaMarca) {
    caminho = join(DIRETORIO_DO_CURSO, "clientix-icon.png");
  } else if (!ehPagina) {
    if (!nomeDaCaptura) notFound();
    caminho = join(DIRETORIO_DO_CURSO, "course-capturas", nomeDaCaptura);
  }

  try {
    if (ehPagina) {
      const html = await readFile(caminho, "utf8");
      const htmlDaVps = html.replace(
        /(<meta charset=["']utf-8["'][^>]*>)/i,
        '$1\n<base href="/curso/">',
      );

      if (htmlDaVps === html) {
        throw new Error("A página publicada do curso precisa declarar o charset UTF-8.");
      }

      return new Response(htmlDaVps, {
        headers: {
          ...CABECALHOS_PUBLICOS,
          "Content-Type": "text/html; charset=utf-8",
        },
      });
    }

    const imagem = new Uint8Array(await readFile(caminho));
    return new Response(imagem, {
      headers: {
        ...CABECALHOS_PUBLICOS,
        "Content-Type": ehIconeDaMarca ? "image/png" : "image/jpeg",
      },
    });
  } catch (erro) {
    if (erroDeArquivoAusente(erro)) notFound();
    throw erro;
  }
}
