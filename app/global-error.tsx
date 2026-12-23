"use client";

import * as Sentry from "@sentry/nextjs";
import { useEffect, useState } from "react";

import { copyToClipboard } from "@/lib/clipboard";
import { carregarCatalogo } from "@/lib/i18n/catalogos";
import { traduzir } from "@/lib/i18n/dicionario";
import { IDIOMA_PADRAO, idiomaDelNavegador, type Idioma } from "@/lib/i18n/idiomas";
import { IDIOMAS_VISIVEIS } from "@/lib/i18n/registro";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const [eventId, setEventId] = useState<string | undefined>(undefined);
  const [copied, setCopied] = useState(false);
  // Parte do padrão (igual ao do servidor) e ajusta depois de montar, para não
  // quebrar a hidratação do único componente que não pode falhar.
  const [idioma, setIdioma] = useState<Idioma>(IDIOMA_PADRAO);

  useEffect(() => {
    const doNavegador = idiomaDelNavegador(navigator.languages ?? [navigator.language]);
    // Sem `IdiomaProvider` aqui: a própria tela traz o catálogo (nunca rejeita).
    void carregarCatalogo(doNavegador).then(() =>
      // Quem já clicou num idioma enquanto o catálogo vinha fica com o que escolheu.
      setIdioma((atual) => (atual === IDIOMA_PADRAO ? doNavegador : atual)),
    );
  }, []);

  useEffect(() => {
    const id = Sentry.captureException(error);
    setEventId(id);
  }, [error]);

  const displayId = eventId ?? error.digest ?? "—";

  return (
    <html lang={idioma}>
      <body
        style={{
          margin: 0,
          fontFamily:
            "ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
          background: "#f4f5f0",
          color: "#242a26",
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "2rem",
        }}
      >
        <div
          style={{
            maxWidth: 480,
            width: "100%",
            background: "#f7f8f4",
            border: "1px solid #d8dbd1",
            borderRadius: 12,
            padding: "2rem",
            textAlign: "center",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "flex-end",
              gap: "0.25rem",
              marginBottom: "0.75rem",
            }}
          >
            {IDIOMAS_VISIVEIS.map(({ codigo, rotuloCurto }) => {
              const ativo = idioma === codigo;
              return (
                <button
                  key={codigo}
                  type="button"
                  onClick={() => void carregarCatalogo(codigo).then(() => setIdioma(codigo))}
                  aria-pressed={ativo}
                  style={{
                    padding: "0.2rem 0.5rem",
                    fontSize: "0.75rem",
                    borderRadius: 4,
                    border: "1px solid",
                    borderColor: ativo ? "#3c7955" : "#d8dbd1",
                    background: ativo ? "#3c7955" : "#f7f8f4",
                    color: ativo ? "white" : "#5d655f",
                    cursor: "pointer",
                    fontWeight: ativo ? 600 : 400,
                  }}
                >
                  {rotuloCurto}
                </button>
              );
            })}
          </div>
          <h1 style={{ fontSize: "1.5rem", margin: "0 0 0.5rem", fontWeight: 600 }}>
            {traduzir("Algo deu errado", idioma)}
          </h1>
          <p style={{ color: "#5d655f", margin: "0 0 1.5rem" }}>
            {traduzir(
              "Tente novamente em instantes. Se persistir, contate o suporte com o ID abaixo.",
              idioma,
            )}
          </p>
          <div
            style={{
              fontFamily: "ui-monospace, monospace",
              fontSize: "0.75rem",
              background: "#eaece4",
              padding: "0.5rem",
              borderRadius: 6,
              marginBottom: "1rem",
              wordBreak: "break-all",
            }}
          >
            ID: {displayId}
          </div>
          <div style={{ display: "flex", gap: "0.5rem", justifyContent: "center" }}>
            <button
              type="button"
              onClick={() => {
                void copyToClipboard(displayId).then((ok) => {
                  if (ok) {
                    setCopied(true);
                    setTimeout(() => setCopied(false), 2000);
                  }
                });
              }}
              style={{
                padding: "0.5rem 1rem",
                border: "1px solid #c4c8c1",
                background: "#f7f8f4",
                color: "#242a26",
                borderRadius: 6,
                cursor: "pointer",
              }}
            >
              {copied ? traduzir("Copiado!", idioma) : traduzir("Copiar ID", idioma)}
            </button>
            <button
              type="button"
              onClick={() => reset()}
              style={{
                padding: "0.5rem 1rem",
                border: "1px solid #326045",
                background: "#3c7955",
                color: "white",
                borderRadius: 6,
                cursor: "pointer",
              }}
            >
              {traduzir("Tentar de novo", idioma)}
            </button>
          </div>
        </div>
      </body>
    </html>
  );
}
