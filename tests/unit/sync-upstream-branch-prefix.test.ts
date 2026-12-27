import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

describe("prefixo da branch de sincronização upstream", () => {
  const raiz = process.cwd();
  const sincronizacao = readFileSync(join(raiz, ".github/workflows/sync-upstream.yml"), "utf8");
  const release = readFileSync(join(raiz, ".github/workflows/release.yml"), "utf8");

  it("usa o prefixo reservado que a guarda de release reconhece", () => {
    expect(sincronizacao).toContain('startswith("clientix/upstream-sync-")');
    expect(sincronizacao).toContain(
      'branch="clientix/upstream-sync-${upstream_curta}-${base_curta}-${NUMERO_EXECUCAO}"',
    );
    expect(release).toContain("clientix/upstream-sync-*)");
  });
});
