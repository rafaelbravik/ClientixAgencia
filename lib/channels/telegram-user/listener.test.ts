import { describe, expect, it } from "vitest";
import { mediaInfo } from "./listener";

describe("mídia de mensagens privadas", () => {
  it("reconhece PDF sem legenda recebido por sincronização", () => {
    expect(
      mediaInfo({
        className: "MessageMediaDocument",
        document: { className: "Document", mimeType: "application/pdf", attributes: [] },
      } as never),
    ).toEqual({ type: "document", mime: "application/pdf" });
  });

  it("preserva fotos e mensagens sem mídia", () => {
    expect(mediaInfo({ className: "MessageMediaPhoto" } as never)).toEqual({
      type: "image",
      mime: "image/jpeg",
    });
    expect(mediaInfo(undefined)).toEqual({ type: null, mime: null });
  });
});
