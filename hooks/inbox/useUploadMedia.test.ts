import { afterEach, expect, it, vi } from "vitest";
import { uploadComProgresso } from "./useUploadMedia";

vi.mock("@/components/feedback/ApiErrorToast", () => ({ showApiError: vi.fn() }));

afterEach(() => {
  vi.unstubAllGlobals();
});

function simularUpload() {
  const xhr = {
    upload: {} as XMLHttpRequestUpload,
    open: vi.fn(),
    send: vi.fn(),
    status: 200,
    responseText: '{"data":{"kind":"document"}}',
  } as unknown as XMLHttpRequest;
  vi.stubGlobal(
    "XMLHttpRequest",
    class {
      constructor() {
        return xhr;
      }
    },
  );
  const report = vi.fn();
  const form = new FormData();
  form.append("file", new File(["%PDF-"], "teste.pdf"));
  const result = uploadComProgresso("/media", form, report);
  expect(xhr.send).toHaveBeenCalledWith(form);
  return { xhr, report, result };
}

it("mede os bytes enviados e aguarda a resposta do CRM", async () => {
  const { xhr, report, result } = simularUpload();
  xhr.upload.onprogress?.call(
    xhr,
    new ProgressEvent("progress", {
      lengthComputable: true,
      loaded: 1,
      total: 3,
    }) as ProgressEvent<XMLHttpRequest>,
  );
  expect(report).toHaveBeenCalledWith(33);
  xhr.upload.onload?.call(xhr, new ProgressEvent("load") as ProgressEvent<XMLHttpRequest>);
  expect(report).toHaveBeenLastCalledWith(100);
  xhr.onload?.(new ProgressEvent("load") as ProgressEvent<XMLHttpRequest>);
  expect(await (await result).json()).toEqual({ data: { kind: "document" } });
});

it("propaga a falha de rede para o aviso na prévia", async () => {
  const { xhr, result } = simularUpload();
  xhr.onerror?.(new ProgressEvent("error") as ProgressEvent<XMLHttpRequest>);
  await expect(result).rejects.toThrow("Failed to fetch");
});
