#!/usr/bin/env bash
set -euo pipefail

# Confere se a integração da base alterou superfícies personalizadas do Clientix.
# Protege a identidade, o curso publicado e as integrações específicas do Telegram.
# Recebe a ponta da main do Clientix usada como base da proposta de sincronização.

if [[ $# -ne 1 ]]; then
  echo "Uso: $0 <ref-da-main-clientix>" >&2
  exit 2
fi

base_ref="$1"
if ! git rev-parse --verify "${base_ref}^{commit}" >/dev/null 2>&1; then
  echo "Não encontrei a revisão-base do Clientix: ${base_ref}" >&2
  exit 2
fi

protegidos=(
  'app/(public)/login/page.tsx'
  components/branding/CampoDeLogo.tsx
  components/branding/CampoDoIconeDaAba.tsx
  components/branding/MarcaDoProduto.tsx
  components/branding/TiraDeTons.tsx
  public/branding/clientix-logo.png
  public/branding/clientix-logo-dark.png
  curso/site-publico/
  curso/site/
  curso/licoes/
  curso/marca.ts
  curso/marca-da-bancada.ts
  curso/publicacao.json
  app/api/v1/channels/conta-pessoal/
  components/connections/ContaPessoal.tsx
  lib/channels/adapters/telegram.ts
  lib/channels/adapters/telegram-user.ts
  lib/channels/telegram-user/
  docs/telegram-local.md
)

mapfile -t alterados < <(git diff --name-only "$base_ref" -- "${protegidos[@]}")
mapfile -t telegram_alterados < <(
  git diff --name-only "$base_ref" -- | grep -Ei 'telegram|conta-pessoal' || true
)

capturar_tokens_de_tema() {
  awk '
    /^:root[[:space:]]*\{$/ ||
    /^\[data-theme="light"\][[:space:]]*\{$/ ||
    /^\[data-theme="dark"\][[:space:]]*\{$/ ||
    /^@theme inline[[:space:]]*\{$/ {
      dentro = 1
      print "BLOCO " $0
      next
    }
    dentro && /^}/ {
      dentro = 0
      next
    }
    dentro && /^[[:space:]]*--[A-Za-z0-9_-]+:/ {
      sub(/[[:space:]]*\/\*.*$/, "")
      print
    }
  '
}

if ! diff -u \
  <(git show "${base_ref}:app/globals.css" | capturar_tokens_de_tema) \
  <(capturar_tokens_de_tema < app/globals.css) >/dev/null; then
  echo "Os tokens de cor do Clientix mudaram na integração; a revisão manual é necessária." >&2
  exit 1
fi

if ((${#alterados[@]} > 0 || ${#telegram_alterados[@]} > 0)); then
  echo "A integração alterou arquivos que precisam de revisão manual:" >&2
  printf '  %s\n' "${alterados[@]}" "${telegram_alterados[@]}" | awk 'NF && !seen[$0]++' >&2
  exit 1
fi

essenciais=(
  app/globals.css
  components/branding/MarcaDoProduto.tsx
  public/branding/clientix-logo.png
  public/branding/clientix-logo-dark.png
  'app/(public)/login/page.tsx'
  curso/site-publico/curso/index.html
  curso/licoes/
  app/api/v1/channels/conta-pessoal/route.ts
  components/connections/ContaPessoal.tsx
  lib/channels/telegram-user/account.ts
  lib/channels/adapters/telegram-user.ts
)

faltando=()
for caminho in "${essenciais[@]}"; do
  [[ -e "$caminho" ]] || faltando+=("$caminho")
done

if ((${#faltando[@]} > 0)); then
  echo "A integração removeu arquivos essenciais do Clientix:" >&2
  printf '  %s\n' "${faltando[@]}" >&2
  exit 1
fi

if ! grep -Fq 'https://github.com/rafaelbravik/ClientixAgencia' lib/branding.ts; then
  echo "O link de identidade do produto não aponta para o repositório ClientixAgencia." >&2
  exit 1
fi

echo "Verificado: cores, logos, conteúdo publicado do curso e integração Telegram continuam presentes e sem alterações."
