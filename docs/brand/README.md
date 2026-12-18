# Marca do Clientix Agência

## Logos oficiais

| Arquivo | Uso |
|---|---|
| `clientix-icon.png` | Símbolo isolado, PNG RGBA transparente, 2000×2000. |
| `clientix-logo.png` | Logotipo oficial para fundo claro, PNG RGBA transparente, 312×91. |
| `clientix-logo-dark.png` | Logotipo oficial para fundo escuro, PNG RGBA transparente, 312×91. |

Os três PNGs foram fornecidos pelo responsável do projeto e são os arquivos oficiais
para apresentações, documentação e materiais estáticos. Use a versão clara em fundo
claro e a versão `-dark` em fundo escuro. O ícone contém apenas o símbolo.

O app ainda desenha a marca padrão em SVG inline a partir de
`lib/branding/desenho.ts` e `components/branding/MarcaDoProduto.tsx`, para adaptar
as cores ao tema. O nome, as cores e o logo configurados por cada instalação continuam
sob controle dela; não copie estes PNGs para `public/` como marca fixa do produto.

Não coloque o logo fixo em `public/`: instalações que usam uma marca própria
precisam continuar exibindo a identidade configurada em Administração → Marca.
Ao revisar cores, mantenha `CORES_DA_MARCA` e `CLASSES_DE_COR` sincronizados.

## Social preview

`og-card.html` é a fonte do cartão de compartilhamento 1280×640 e usa o logo oficial.
Para gerar o PNG:

```bash
node -e '
import("@playwright/test").then(async ({ chromium }) => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 640 }, deviceScaleFactor: 2 });
  await p.goto("file://" + process.cwd() + "/docs/brand/og-card.html", { waitUntil: "networkidle" });
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: "docs/brand/og-social-preview.png" });
  await b.close();
});'
```

A imagem configurada no GitHub fica em Settings → General → Social preview e deve
ser atualizada depois que o novo arquivo for gerado.

## Evidências herdadas

As capturas abaixo são registros históricos dos testes da marca original do
upstream. Elas documentam os cenários existentes, não a aparência atual do
Clientix.

| Arquivo | Registro |
|---|---|
| `evidence/marca/crm-login-claro.png` | Login no tema claro |
| `evidence/marca/crm-login-escuro.png` | Login no tema escuro |
| `evidence/marca/crm-login-revendedor.png` | Marca configurada para revendedor |
| `evidence/marca/crm-sidebar-aberta.png` | Barra lateral aberta |
| `evidence/marca/crm-sidebar-aberta-escura.png` | Barra lateral aberta no tema escuro |
| `evidence/marca/crm-sidebar-recolhida.png` | Barra lateral recolhida |
| `evidence/marca/crm-sidebar-recolhida-escura.png` | Barra lateral recolhida no tema escuro |
| `evidence/marca/favicon-produto.png` | Favicon padrão do produto |
| `evidence/marca/favicon-revendedor.png` | Favicon com marca de revendedor |
| `evidence/marca/lp-cabecalho.png` | Cabeçalho da página de apresentação |
| `evidence/marca/lp-rodape.png` | Rodapé da página de apresentação |
